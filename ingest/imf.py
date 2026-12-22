"""IMF monthly consumer prices and exchange rates (IMF Data SDMX API)."""
from io import StringIO
from pathlib import Path

import polars as pl

from ingest.http import SESSION, get
from ingest.worldbank import COUNTRIES

API = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,{flow}/{key}"
CSV = {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
CPI_GROUPS = {"_T": "All items", "CP01": "Food", "CP04": "Housing and energy", "CP07": "Transport"}


def _fetch(flow, key, start):
    SESSION.headers.update(CSV)
    r = get(API.format(flow=flow, key=key), {"startPeriod": start})
    if not r.text.strip():
        return pl.DataFrame()
    df = pl.read_csv(StringIO(r.text), infer_schema_length=0)
    return df.with_columns(pl.col("TIME_PERIOD").str.replace("-M", "-").add("-01").str.to_date().alias("month"),
                           pl.col("OBS_VALUE").cast(pl.Float64).alias("value"))


def cpi(start="2018-01"):
    out = []
    for iso in COUNTRIES:
        df = _fetch("CPI", f"{iso}.CPI.{'+'.join(CPI_GROUPS)}.IX+YOY_PCH_PA_PT+WGT_PT.M", start)
        if df.height:
            out.append(df.select(pl.lit(iso).alias("iso3"), "month",
                                 pl.col("COICOP_1999").replace_strict(CPI_GROUPS).alias("cpi_group"),
                                 pl.col("TYPE_OF_TRANSFORMATION").alias("measure"), "value"))
    return pl.concat(out).drop_nulls("value").sort(["iso3", "cpi_group", "measure", "month"])


def fx(start="2018-01"):
    out = []
    for iso in COUNTRIES:
        if iso == "USA":
            continue
        df = _fetch("ER", f"{iso}.XDC_USD.PA_RT.M", start)
        if df.height:
            out.append(df.select(pl.lit(iso).alias("iso3"), "month",
                                 pl.col("value").alias("lcu_per_usd")))
    return pl.concat(out).drop_nulls().sort(["iso3", "month"])


def run(out=Path("data/raw")):
    out.mkdir(parents=True, exist_ok=True)
    c, f = cpi(), fx()
    c.write_parquet(out / "imf_cpi_monthly.parquet")
    f.write_parquet(out / "imf_fx_monthly.parquet")
    return c, f


if __name__ == "__main__":
    c, f = run()
    print(c.filter(pl.col("measure") == "YOY_PCH_PA_PT").group_by("iso3", "cpi_group")
           .agg(pl.col("month").max().alias("last"), pl.col("value").last().round(1).alias("latest_yoy"))
           .sort("iso3", "cpi_group"))
    print(f.group_by("iso3").agg(pl.len().alias("n"), pl.col("month").max().alias("last"),
                                 pl.col("lcu_per_usd").last()).sort("iso3"))
