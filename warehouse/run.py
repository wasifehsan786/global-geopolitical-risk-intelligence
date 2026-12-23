"""Run the warehouse end to end.

    python -m warehouse.run                       # DuckDB, check only
    python -m warehouse.run --publish             # DuckDB, then write data/marts
    python -m warehouse.run --target bigquery     # BigQuery sandbox (needs GCP_PROJECT)

Steps: build the Python reference marts -> (BigQuery: load raw tables) ->
dbt build (models and tests) -> export the dbt marts -> reconcile them with the
reference -> optionally publish. The three Pakistan regression marts come from
Python (statsmodels); the other thirteen come from the warehouse.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from warehouse.export import MARTS, export
from warehouse.reconcile import reconcile

PYTHON_ONLY = ["pak_estimates", "pak_backtest", "pak_baseline"]


def sh(cmd, env):
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, env=env)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target", choices=["duckdb", "bigquery"], default="duckdb")
    p.add_argument("--publish", action="store_true", help="write the marts to MARTS_DIR (default data/marts)")
    args = p.parse_args()

    work = Path(tempfile.mkdtemp(prefix="geo_"))
    ref, wh = work / "reference", work / "warehouse"
    env = {**os.environ, "GEO_TARGET": args.target}

    sh([sys.executable, "-m", "analysis.marts"], {**env, "MARTS_DIR": str(ref)})
    if args.target == "bigquery":
        sh([sys.executable, "-m", "warehouse.load_bigquery"], env)
    sh(["dbt", "build", "--project-dir", "warehouse", "--profiles-dir", "warehouse", "--target", args.target], env)
    export(args.target, wh, ref)
    reconcile(wh, ref)

    if args.publish:
        out = Path(os.environ.get("MARTS_DIR", "data/marts"))
        out.mkdir(parents=True, exist_ok=True)
        for name in MARTS:
            shutil.copy(wh / f"{name}.parquet", out / f"{name}.parquet")
        for name in PYTHON_ONLY:
            shutil.copy(ref / f"{name}.parquet", out / f"{name}.parquet")
        print(f"Published {len(MARTS)} warehouse marts and {len(PYTHON_ONLY)} Python marts to {out}")


if __name__ == "__main__":
    main()
