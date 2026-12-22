"""Country exposure to a Gulf energy shock, built from plain ratios rather than a
weighted score, so every number can be traced to its source.

Gulf fuel imports (% of GDP)   Comtrade HS27 imports from the eight Gulf suppliers / WDI GDP
Net fuel trade (% of GDP)      (HS27 exports - HS27 imports) / GDP; positive = net exporter
Food and fertiliser imports    HS10 cereals + HS31 fertilisers from the world / GDP
Reserves (months of imports)   WDI FI.RES.TOTL.MO
Current account (% of GDP)     WDI BN.CAB.XOKA.GD.ZS

Upper bound: some Saudi and UAE crude leaves through Yanbu (Red Sea) and
Fujairah (Gulf of Oman), so "from the Gulf" overstates what must cross Hormuz.
"""
import polars as pl

from ingest.worldbank import COUNTRIES


def annual(comtrade, wdi):
    gdp = (wdi.filter(pl.col("indicator_id") == "NY.GDP.MKTP.CD")
              .select("iso3", "year", pl.col("value").alias("gdp_usd")))
    m = comtrade.filter(pl.col("flow") == "M")
    gulf_fuel = (m.filter(pl.col("is_gulf") & (pl.col("hs") == "27"))
                  .group_by("iso3", "year").agg(pl.col("value_usd").sum().alias("gulf_fuel_imports_usd")))
    world = (comtrade.filter(pl.col("partner") == "World")
                     .with_columns((pl.col("flow") + "_" + pl.col("hs")).alias("k"))
                     .pivot(on="k", index=["iso3", "year"], values="value_usd"))
    wdi_w = (wdi.filter(pl.col("indicator_id").is_in(["FI.RES.TOTL.MO", "BN.CAB.XOKA.GD.ZS",
                                                       "TM.VAL.FUEL.ZS.UN", "EG.IMP.CONS.ZS"]))
                .pivot(on="indicator_id", index=["iso3", "year"], values="value"))
    df = (world.join(gulf_fuel, on=["iso3", "year"], how="left")
               .join(gdp, on=["iso3", "year"], how="left")
               .join(wdi_w, on=["iso3", "year"], how="left"))
    pct = lambda e: (e / pl.col("gdp_usd") * 100)
    return (df.with_columns(
                pct(pl.col("gulf_fuel_imports_usd")).alias("gulf_fuel_imports_pct_gdp"),
                pct(pl.col("X_27") - pl.col("M_27")).alias("net_fuel_trade_pct_gdp"),
                pct(pl.col("M_10").fill_null(0) + pl.col("M_31").fill_null(0)).alias("food_fert_imports_pct_gdp"),
                (pl.col("gulf_fuel_imports_usd") / pl.col("M_27") * 100).alias("gulf_share_of_fuel_imports_pct"),
                (pl.col("M_27") / pl.col("M_TOTAL") * 100).alias("fuel_share_of_imports_pct"),
                pl.col("iso3").replace_strict(COUNTRIES).alias("country"))
              .rename({"FI.RES.TOTL.MO": "reserves_months", "BN.CAB.XOKA.GD.ZS": "current_account_pct_gdp",
                       "EG.IMP.CONS.ZS": "energy_import_dependence_pct", "M_27": "fuel_imports_usd",
                       "X_27": "fuel_exports_usd", "M_TOTAL": "imports_usd", "X_TOTAL": "exports_usd",
                       "M_10": "cereal_imports_usd", "M_31": "fertiliser_imports_usd"})
              .drop([c for c in ["TM.VAL.FUEL.ZS.UN", "X_10", "X_31"] if c in df.columns])
              .with_columns(pl.col("gulf_fuel_imports_pct_gdp").rank("ordinal", descending=True)
                            .over("year").alias("exposure_rank"))
              .sort(["year", "exposure_rank"]))
