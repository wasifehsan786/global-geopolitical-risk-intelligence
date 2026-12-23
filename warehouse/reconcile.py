"""Every mart built in SQL by dbt must match the independent Polars build.

Same rows, same columns, same types; text, dates and flags identical; numbers
equal to the 4th decimal (both sides are rounded to 4 places, so a value on a
rounding boundary may differ by one unit in the last place).

    python -m warehouse.reconcile <warehouse_dir> <reference_dir>
"""
import sys
from pathlib import Path

import polars as pl

from warehouse.export import MARTS, SORT_KEYS, TIE_BREAK

TOL = 1.5e-4


def compare(a, b):
    problems = []
    if a.columns != b.columns:
        return [f"columns differ: {set(a.columns) ^ set(b.columns) or 'order'}"]
    if a.schema != b.schema:
        problems.append(f"types differ: {[c for c in a.columns if a.schema[c] != b.schema[c]]}")
    if a.height != b.height:
        return problems + [f"rows {a.height:,} vs {b.height:,}"]
    keys = [c for c in a.columns if c in SORT_KEYS or c in TIE_BREAK]
    a, b = a.sort(keys), b.sort(keys)
    for c in a.columns:
        x, y = a[c], b[c]
        if (x.is_null() != y.is_null()).any():
            problems.append(f"{c}: blanks differ in {(x.is_null() != y.is_null()).sum()} rows")
        elif x.dtype.is_float():
            if x.is_nan().any() or y.is_nan().any():
                problems.append(f"{c}: NaN present")
            diff = (x - y).abs().max()
            if diff is not None and diff > TOL:
                problems.append(f"{c}: max difference {diff:.6f}")
        elif not (x.cast(pl.String).fill_null("") == y.cast(pl.String).fill_null("")).all():
            problems.append(f"{c}: values differ")
    return problems


def reconcile(warehouse_dir, reference_dir):
    failed = 0
    for name in MARTS:
        a = pl.read_parquet(Path(warehouse_dir) / f"{name}.parquet")
        b = pl.read_parquet(Path(reference_dir) / f"{name}.parquet")
        problems = compare(a, b)
        failed += bool(problems)
        print(f"{'OK ' if not problems else 'BAD'} {name:32s} {a.height:>7,} rows  {'; '.join(problems)}")
    if failed:
        raise SystemExit(f"{failed} mart(s) differ between the warehouse and the Python build")
    print(f"All {len(MARTS)} warehouse marts match the Python build.")


if __name__ == "__main__":
    reconcile(sys.argv[1], sys.argv[2])
