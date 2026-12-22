"""Build the Parquet marts the Power BI report reads.

Run after `python -m ingest.run`:  python -m analysis.marts
"""
import os
from datetime import date
from pathlib import Path

import polars as pl

from analysis import ais_gap, chokepoints, event_study, exposure, pakistan
from analysis.checks import validate
from ingest.worldbank import COUNTRIES

RAW = Path("data/raw")
EVENTS = Path("events")
OUT = Path(os.environ.get("MARTS_DIR", "data/marts"))
SHOCK_BASE = date(2026, 2, 1)        # last full month before the Hormuz closure
FREIGHT_SHARE_DEFAULT = 9.0          # UNCTAD RMT 2015: transport costs ~9% of import value


def _r(df, digits=4):
    return df.with_columns(pl.col(pl.Float64).round(digits))


def load():
    rd = lambda n: pl.read_parquet(RAW / f"{n}.parquet")
    return dict(daily=rd("portwatch_daily"), meta=rd("portwatch_chokepoints"), fred=rd("fred_daily"),
                pink=rd("pinksheet_monthly"), wdi=rd("wdi_annual"), cpi=rd("imf_cpi_monthly"),
                fx=rd("imf_fx_monthly"), trade=rd("comtrade_imports"), pakm=rd("comtrade_pak_monthly"),
                events=pl.read_csv(EVENTS / "events.csv", try_parse_dates=True),
                external=pl.read_csv(EVENTS / "hormuz_external_counts.csv", try_parse_dates=True))


def dim_events(ev):
    ev = ev.sort("date")
    prev = ev["date"].shift(1)
    return ev.with_columns(
        pl.col("date").dt.year().alias("year"),
        ((pl.col("date") - prev).dt.total_days() <= 28).fill_null(False).alias("overlaps_previous"),
        pl.when(pl.col("chokepoint") == "").then(None).otherwise(pl.col("chokepoint")).alias("chokepoint"),
        (pl.col("event_id").str.slice(1).cast(pl.Int32)).alias("event_order"))


def dim_chokepoint(meta):
    keep = meta.select(pl.col("portid").alias("chokepoint_id"), pl.col("portname").alias("chokepoint"),
                       "lat", "lon", pl.col("industry_top1").alias("top_cargo"))
    order = {c: i for i, c in enumerate(chokepoints.FOCUS, 1)}
    return keep.with_columns(pl.col("chokepoint").is_in(chokepoints.FOCUS).alias("is_focus"),
                             pl.col("chokepoint").replace_strict(order, default=99).alias("focus_order"))


def country_month(cpi, fx, fred):
    infl = (cpi.filter((pl.col("cpi_group") == "All items") & (pl.col("measure") == "YOY_PCH_PA_PT"))
               .select("iso3", "month", pl.col("value").alias("cpi_yoy_pct")))
    groups = (cpi.filter((pl.col("measure") == "YOY_PCH_PA_PT") & (pl.col("cpi_group") != "All items"))
                 .pivot(on="cpi_group", index=["iso3", "month"], values="value")
                 .rename({"Food": "food_cpi_yoy_pct", "Housing and energy": "housing_energy_cpi_yoy_pct",
                          "Transport": "transport_cpi_yoy_pct"}))
    eur = (fred.filter(pl.col("series_id") == "DEXUSEU")
               .with_columns(pl.col("date").dt.truncate("1mo").alias("month"))
               .group_by("month").agg((1 / pl.col("value")).mean().alias("lcu_per_usd"))
               .with_columns(pl.lit("DEU").alias("iso3")))
    usd = (fred.filter(pl.col("series_id") == "DTWEXBGS")
               .with_columns(pl.col("date").dt.truncate("1mo").alias("month"))
               .group_by("month").agg(pl.col("value").mean().alias("lcu_per_usd"))
               .with_columns(pl.lit("USA").alias("iso3")))
    allfx = pl.concat([fx.select("iso3", "month", "lcu_per_usd"),
                       eur.select("iso3", "month", "lcu_per_usd"),
                       usd.select("iso3", "month", "lcu_per_usd")])
    base = allfx.filter(pl.col("month") == SHOCK_BASE).select("iso3", pl.col("lcu_per_usd").alias("fx_base"))
    df = (infl.join(groups, on=["iso3", "month"], how="full", coalesce=True)
              .join(allfx, on=["iso3", "month"], how="full", coalesce=True)
              .join(base, on="iso3", how="left")
              .filter(pl.col("month") >= date(2019, 1, 1)))
    return df.with_columns(
        (pl.col("lcu_per_usd") / pl.col("fx_base") * 100).alias("fx_index_feb26"),
        pl.col("iso3").replace_strict(COUNTRIES).alias("country"),
        pl.when(pl.col("iso3") == "USA").then(pl.lit("Broad dollar index (USD)"))
          .otherwise(pl.lit("Local currency per USD")).alias("fx_basis")).drop("fx_base").sort(["iso3", "month"])


def prices_daily(fred):
    return fred.filter(pl.col("date") >= date(2019, 1, 1)).select("date", "series_id", "series", "unit", "value")


def pak_baseline(trade, wdi):
    y = 2025
    bill = trade.filter((pl.col("iso3") == "PAK") & (pl.col("year") == y) & (pl.col("flow") == "M")
                        & (pl.col("hs") == "27") & (pl.col("partner") == "World"))["value_usd"][0]
    gdp = wdi.filter((pl.col("iso3") == "PAK") & (pl.col("year") == y)
                     & (pl.col("indicator_id") == "NY.GDP.MKTP.CD"))["value"][0]
    return pl.DataFrame({"base_year": [y], "fuel_import_bill_usd": [bill], "gdp_usd": [gdp],
                         "freight_share_default_pct": [FREIGHT_SHARE_DEFAULT]})


def build():
    d = load()
    ev = dim_events(d["events"])
    pak_frame = pakistan.monthly_frame(d["fred"], d["pakm"], d["fx"], d["cpi"])
    est, cpi_model = pakistan.estimates(pak_frame)
    marts = {
        "dim_events": ev,
        "dim_chokepoint": dim_chokepoint(d["meta"]),
        "fact_chokepoint_daily": chokepoints.daily_disruption(d["daily"]).drop("is_focus"),
        "fact_chokepoint_monthly": chokepoints.monthly(d["daily"]),
        "fact_route_diversion": chokepoints.diversion(d["daily"]),
        "fact_hormuz_ais_gap": ais_gap.hormuz_gap(d["daily"], d["external"]),
        "fact_event_price_daily": event_study.daily(d["fred"], ev),
        "fact_event_commodity_monthly": event_study.monthly(d["pink"], ev),
        "fact_prices_daily": prices_daily(d["fred"]),
        "fact_commodity_monthly": d["pink"],
        "fact_country_year": exposure.annual(d["trade"], d["wdi"]),
        "fact_country_month": country_month(d["cpi"], d["fx"], d["fred"]),
        "fact_pak_monthly": pak_frame.select("month", "brent_usd", "pkr_per_usd", "brent_pkr",
                                             "fuel_imports_usd", "cpi_index",
                                             (pl.col("inflation") * 100).alias("inflation_pct")),
        "pak_estimates": est,
        "pak_backtest": pakistan.backtest(pak_frame, cpi_model),
        "pak_baseline": pak_baseline(d["trade"], d["wdi"]),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for name, df in marts.items():
        validate(name, df)
        sort_cols = [c for c in df.columns if c in ("chokepoint_id", "iso3", "event_id", "series_id",
                                                     "commodity", "date", "month", "year")]
        _r(df.sort(sort_cols) if sort_cols else df).write_parquet(OUT / f"{name}.parquet", statistics=False)
        print(f"{name:32s} {df.height:>7,} rows")
    return marts


if __name__ == "__main__":
    build()
