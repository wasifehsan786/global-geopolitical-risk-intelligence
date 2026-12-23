"""Compare a fresh build (first argument, or MARTS_DIR) with the committed marts.

Default (monthly refresh): same tables, columns and types, and no table
shrinking; prints a short drift report.
--exact (every push): the committed marts must equal the fresh build cell for
cell (numbers to the 4th decimal), so what Power BI reads is exactly what the warehouse produces."""
import os
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from warehouse.reconcile import compare  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
exact = "--exact" in sys.argv
committed, fresh = Path("data/marts"), Path(args[0] if args else os.environ["MARTS_DIR"])
problems = []
for f in sorted(committed.glob("*.parquet")):
    g = fresh / f.name
    if not g.exists():
        problems.append(f"{f.stem}: missing from rebuild")
        continue
    a, b = pl.read_parquet(f), pl.read_parquet(g)
    if a.schema != b.schema:
        problems.append(f"{f.stem}: columns changed")
    elif exact and compare(a, b):
        problems.append(f"{f.stem}: differs from the fresh build: {'; '.join(compare(a, b))}")
    if b.height < a.height:
        problems.append(f"{f.stem}: rows fell from {a.height} to {b.height}")
    print(f"{f.stem:32s} committed {a.height:>7,}  rebuilt {b.height:>7,}")
print("\n".join(problems) if problems else ("Committed marts equal the fresh build." if exact else "No drift problems."))
sys.stdout.flush()
os._exit(1 if problems else 0)
