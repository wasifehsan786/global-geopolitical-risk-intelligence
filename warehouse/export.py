"""Read the dbt marts back out of the warehouse and write them as Parquet in
the exact layout the Power BI report reads (same columns, types, rounding and
row order as the Python build)."""
import os
from pathlib import Path

import polars as pl

MARTS = ["dim_events", "dim_chokepoint", "fact_chokepoint_daily", "fact_chokepoint_monthly",
         "fact_route_diversion", "fact_hormuz_ais_gap", "fact_event_price_daily",
         "fact_event_commodity_monthly", "fact_prices_daily", "fact_commodity_monthly",
         "fact_country_year", "fact_country_month", "fact_pak_monthly"]
SORT_KEYS = ("chokepoint_id", "iso3", "event_id", "series_id", "commodity", "date", "month", "year")
TIE_BREAK = ("route", "vessel_type", "horizon_n", "window_start")


def read_mart(name, target):
    if target == "bigquery":
        from google.cloud import bigquery
        project = os.environ["GCP_PROJECT"]
        client = bigquery.Client(project=project, location=os.environ.get("BQ_LOCATION", "US"))
        return pl.from_arrow(client.query(f"select * from `{project}.geo_marts.{name}`").to_arrow())
    import duckdb
    with duckdb.connect(os.environ.get("GEO_DUCKDB_PATH", "warehouse/geo.duckdb"), read_only=True) as con:
        return pl.from_arrow(con.sql(f"select * from geo_marts.{name}").arrow())


def shape_like(df, schema):
    """Same columns, order and types as the reference build."""
    df = df.select([pl.col(c).cast(t) for c, t in schema.items()])
    keys = [c for c in df.columns if c in SORT_KEYS] + [c for c in TIE_BREAK if c in df.columns]
    df = df.sort(keys) if keys else df
    return df.with_columns(pl.col(pl.Float64).round(4))


def export(target, out_dir, schema_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in MARTS:
        schema = pl.read_parquet_schema(Path(schema_dir) / f"{name}.parquet")
        df = shape_like(read_mart(name, target), schema)
        df.write_parquet(out_dir / f"{name}.parquet", statistics=False)
        print(f"exported {name:32s} {df.height:>7,} rows")
