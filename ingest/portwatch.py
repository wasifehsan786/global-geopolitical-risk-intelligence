"""IMF PortWatch: daily vessel transits through maritime chokepoints.

Source: IMF PortWatch (portwatch.imf.org). Transit counts are estimated from
AIS vessel positions, so they are estimates, not canal-authority records.

The bulk CSV export on ArcGIS Hub is used instead of the query service: the
query service has a per-minute quota shared by every PortWatch user.
"""
from io import BytesIO
from pathlib import Path

import polars as pl

from ingest.http import get

HUB = "https://hub.arcgis.com/api/v3/datasets/{item}_0/downloads/data"
DAILY_ITEM = "3da2b9ca97684916b75c4013f95d18ab"      # Daily_Chokepoints_Data
META_ITEM = "fa9a5800b0ee4855af8b2944ab1e07af"       # PortWatch_chokepoints_database


def _csv(item):
    r = get(HUB.format(item=item), {"format": "csv", "spatialRefId": 4326, "where": "1=1"},
            timeout=300)
    return pl.read_csv(BytesIO(r.content), infer_schema_length=None)


def daily_transits():
    df = _csv(DAILY_ITEM)
    keep = ["date", "portid", "portname", "n_container", "n_dry_bulk", "n_general_cargo",
            "n_roro", "n_tanker", "n_total", "capacity", "capacity_tanker",
            "capacity_container", "capacity_dry_bulk"]
    return (df.select(keep)
              .with_columns(pl.col("date").str.slice(0, 10).str.replace_all("/", "-").str.to_date())
              .rename({"portid": "chokepoint_id", "portname": "chokepoint"})
              .unique(["chokepoint_id", "date"], keep="last")
              .sort(["chokepoint_id", "date"]))


def chokepoints():
    return _csv(META_ITEM)


def run(out=Path("data/raw")):
    out.mkdir(parents=True, exist_ok=True)
    d = daily_transits()
    d.write_parquet(out / "portwatch_daily.parquet")
    m = chokepoints()
    m.write_parquet(out / "portwatch_chokepoints.parquet")
    return d, m


if __name__ == "__main__":
    d, m = run()
    print(d.shape, d["date"].min(), d["date"].max())
    print(d.group_by("chokepoint").agg(pl.len().alias("days"), pl.col("n_total").mean().round(1).alias("avg_daily")).sort("avg_daily", descending=True))
    print(m.columns)
