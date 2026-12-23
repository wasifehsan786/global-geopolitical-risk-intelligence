"""Load the raw files into BigQuery (dataset geo_raw), unchanged.

Uses load jobs, which the free BigQuery sandbox allows. Credentials come from
Application Default Credentials: `gcloud auth application-default login` on a
laptop, or keyless Workload Identity Federation in GitHub Actions.

    GCP_PROJECT=<project id> python -m warehouse.load_bigquery
"""
import os
from pathlib import Path

from google.cloud import bigquery

RAW = Path(os.environ.get("GEO_RAW_DIR", "data/raw"))
EVENTS = Path(os.environ.get("GEO_EVENTS_DIR", "events"))
DATASET = "geo_raw"

CSV_SCHEMAS = {
    "events": [("event_id", "STRING"), ("date", "DATE"), ("event", "STRING"), ("category", "STRING"),
               ("region", "STRING"), ("channel", "STRING"), ("chokepoint", "STRING"),
               ("source_name", "STRING"), ("source_url", "STRING")],
    "hormuz_external_counts": [("window_start", "DATE"), ("window_end", "DATE"), ("reported_transits", "INT64"),
                               ("counter", "STRING"), ("what_is_counted", "STRING"),
                               ("source_name", "STRING"), ("source_url", "STRING")],
}


def load(project=None, location=None):
    project = project or os.environ["GCP_PROJECT"]
    location = location or os.environ.get("BQ_LOCATION", "US")
    client = bigquery.Client(project=project, location=location)
    ds = bigquery.Dataset(f"{project}.{DATASET}")
    ds.location = location
    client.create_dataset(ds, exists_ok=True)

    jobs = []
    for path in sorted(RAW.glob("*.parquet")):
        cfg = bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.PARQUET,
                                     write_disposition="WRITE_TRUNCATE")
        with open(path, "rb") as fh:
            jobs.append((path.stem, client.load_table_from_file(fh, f"{project}.{DATASET}.{path.stem}", job_config=cfg)))
    for name, cols in CSV_SCHEMAS.items():
        cfg = bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.CSV, skip_leading_rows=1,
                                     allow_quoted_newlines=True, write_disposition="WRITE_TRUNCATE",
                                     schema=[bigquery.SchemaField(c, t) for c, t in cols])
        with open(EVENTS / f"{name}.csv", "rb") as fh:
            jobs.append((name, client.load_table_from_file(fh, f"{project}.{DATASET}.{name}", job_config=cfg)))

    for name, job in jobs:
        job.result()
        table = client.get_table(job.destination)
        print(f"{DATASET}.{name:28s} {table.num_rows:>7,} rows")


if __name__ == "__main__":
    load()
