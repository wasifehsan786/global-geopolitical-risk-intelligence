"""Data-quality rules applied to every mart before it is written. A failed
rule stops the build, so the report never reads data that broke a rule."""
import pandera.polars as pa
import polars as pl

pct = pa.Check.in_range(-100, 10_000)

SCHEMAS = {
    "dim_events": pa.DataFrameSchema({
        "event_id": pa.Column(str, pa.Check.str_matches(r"^E\d{2}$"), unique=True),
        "date": pa.Column(pl.Date),
        "event": pa.Column(str, pa.Check.str_length(5, 120)),
        "source_url": pa.Column(str, pa.Check.str_startswith("https://")),
    }),
    "fact_chokepoint_daily": pa.DataFrameSchema({
        "n_total": pa.Column(int, pa.Check.ge(0)),
        "n_tanker": pa.Column(int, pa.Check.ge(0)),
        "normal_daily": pa.Column(float, pa.Check.gt(0)),
    }, unique=["chokepoint_id", "date"]),
    "fact_event_price_daily": pa.DataFrameSchema({
        "pct_change": pa.Column(float, pa.Check.in_range(-90, 500)),  # Henry Hub hit +319% in the Jan 2024 freeze
        "z": pa.Column(float, nullable=True),
    }, unique=["event_id", "series_id", "horizon"]),
    "fact_commodity_monthly": pa.DataFrameSchema({
        "price": pa.Column(float, pa.Check.gt(0)),
    }, unique=["commodity", "month"]),
    "fact_country_year": pa.DataFrameSchema({
        "gulf_share_of_fuel_imports_pct": pa.Column(float, pa.Check.in_range(0, 100), nullable=True),
        "fuel_imports_usd": pa.Column(float, pa.Check.ge(0), nullable=True),
    }, unique=["iso3", "year"]),
    "fact_country_month": pa.DataFrameSchema({
        "lcu_per_usd": pa.Column(float, pa.Check.gt(0), nullable=True),
        "cpi_yoy_pct": pa.Column(float, pa.Check.in_range(-30, 100), nullable=True),
    }, unique=["iso3", "month"]),
    "pak_estimates": pa.DataFrameSchema({
        "low": pa.Column(float), "high": pa.Column(float),
    }, checks=pa.Check(lambda data: data.lazyframe.select(
        (pl.col("low") <= pl.col("estimate")) & (pl.col("estimate") <= pl.col("high"))))),
}


def validate(name, df):
    schema = SCHEMAS.get(name)
    if schema is not None:
        schema.validate(df, lazy=True)
    if df.height == 0:
        raise ValueError(f"{name} is empty")
