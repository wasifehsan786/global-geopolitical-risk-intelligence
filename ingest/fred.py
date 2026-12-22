"""FRED daily energy prices (no API key needed for the CSV download)."""
from io import StringIO
from pathlib import Path

import polars as pl

from ingest.http import get

SERIES = {
    "DCOILBRENTEU": ("Brent crude", "USD/bbl"),
    "DCOILWTICO": ("WTI crude", "USD/bbl"),
    "DHHNGSP": ("Henry Hub gas", "USD/MMBtu"),
    "DEXCHUS": ("CNY per USD", "CNY"),
    "DEXINUS": ("INR per USD", "INR"),
    "DEXJPUS": ("JPY per USD", "JPY"),
    "DEXUSUK": ("USD per GBP", "USD"),
    "DEXUSEU": ("USD per EUR", "USD"),
    "DTWEXBGS": ("Broad US dollar index", "index"),
}
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"


def series(code, start="2018-01-01"):
    text = get(URL, {"id": code, "cosd": start}).text
    df = pl.read_csv(StringIO(text), null_values=["."], infer_schema_length=0)
    df = df.rename({df.columns[0]: "date", df.columns[1]: "value"})
    return (df.with_columns(pl.col("date").str.to_date(),
                            pl.col("value").cast(pl.Float64))
              .drop_nulls("value")
              .with_columns(pl.lit(code).alias("series_id")))


def run(out=Path("data/raw")):
    out.mkdir(parents=True, exist_ok=True)
    df = pl.concat([series(c) for c in SERIES])
    names = pl.DataFrame({"series_id": list(SERIES),
                          "series": [v[0] for v in SERIES.values()],
                          "unit": [v[1] for v in SERIES.values()]})
    df = df.join(names, on="series_id").sort(["series_id", "date"])
    df.write_parquet(out / "fred_daily.parquet")
    return df


if __name__ == "__main__":
    d = run()
    print(d.group_by("series_id").agg(pl.len().alias("n"), pl.col("date").min().alias("first"), pl.col("date").max().alias("last")).sort("series_id"))
