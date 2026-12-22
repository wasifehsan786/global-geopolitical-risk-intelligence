"""Compare a fresh rebuild (MARTS_DIR) with the committed marts: same tables,
same columns and types, and no table shrinking. Prints a short drift report."""
import os
import sys
from pathlib import Path

import polars as pl

committed, fresh = Path("data/marts"), Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["MARTS_DIR"])
problems = []
for f in sorted(committed.glob("*.parquet")):
    g = fresh / f.name
    if not g.exists():
        problems.append(f"{f.stem}: missing from rebuild")
        continue
    a, b = pl.read_parquet(f), pl.read_parquet(g)
    if a.schema != b.schema:
        problems.append(f"{f.stem}: columns changed")
    if b.height < a.height:
        problems.append(f"{f.stem}: rows fell from {a.height} to {b.height}")
    print(f"{f.stem:32s} committed {a.height:>7,}  rebuilt {b.height:>7,}")
print("\n".join(problems) if problems else "No drift problems.")
sys.stdout.flush()
os._exit(1 if problems else 0)
