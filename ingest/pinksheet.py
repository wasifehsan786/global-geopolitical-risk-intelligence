"""World Bank Commodity Price Data (the Pink Sheet), monthly, nominal USD."""
import re
from io import BytesIO
from pathlib import Path

import openpyxl
import polars as pl

from ingest.http import get

PAGE = "https://www.worldbank.org/en/research/commodity-markets"

# Pink Sheet column header -> (short name, group)
KEEP = {
    "Crude oil, Brent": ("Brent crude", "Energy"),
    "Crude oil, Dubai": ("Dubai crude", "Energy"),
    "Natural gas, Europe": ("Natural gas, Europe", "Energy"),
    "Liquefied natural gas, Japan": ("LNG, Japan", "Energy"),
    "Coal, Australian": ("Coal, Australia", "Energy"),
    "Wheat, US HRW": ("Wheat", "Food"),
    "Maize": ("Maize", "Food"),
    "Rice, Thai 5%": ("Rice", "Food"),
    "Palm oil": ("Palm oil", "Food"),
    "Soybean oil": ("Soybean oil", "Food"),
    "Sugar, world": ("Sugar", "Food"),
    "DAP": ("DAP", "Fertiliser"),
    "Urea": ("Urea", "Fertiliser"),
    "Potassium chloride": ("Potash", "Fertiliser"),
    "Gold": ("Gold", "Precious metal"),
}


def workbook_url():
    html = get(PAGE).text
    m = re.search(r'https://thedocs\.worldbank\.org[^"]*CMO-Historical-Data-Monthly\.xlsx', html)
    if not m:
        raise RuntimeError("Pink Sheet link not found on the commodity-markets page")
    return m.group(0)


def monthly(start_year=2018):
    url = workbook_url()
    wb = openpyxl.load_workbook(BytesIO(get(url, timeout=180).content), read_only=True)
    rows = list(wb["Monthly Prices"].iter_rows(values_only=True))
    header = [str(h).replace("*", "").strip() if h else None for h in rows[4]]
    units = rows[5]
    recs = []
    for r in rows[6:]:
        if not r[0] or not re.match(r"\d{4}M\d{2}", str(r[0])):
            continue
        year, month = int(r[0][:4]), int(r[0][5:])
        if year < start_year:
            continue
        for i, h in enumerate(header):
            if h in KEEP and isinstance(r[i], (int, float)):
                recs.append({"month": f"{year}-{month:02d}-01", "commodity": KEEP[h][0],
                             "group": KEEP[h][1], "unit": str(units[i]).strip("()"),
                             "price": float(r[i])})
    missing = set(KEEP) - set(header)
    if missing:
        raise RuntimeError(f"Pink Sheet columns not found: {missing}")
    return (pl.DataFrame(recs).with_columns(pl.col("month").str.to_date())
              .sort(["commodity", "month"]))


def run(out=Path("data/raw")):
    out.mkdir(parents=True, exist_ok=True)
    df = monthly()
    df.write_parquet(out / "pinksheet_monthly.parquet")
    return df


if __name__ == "__main__":
    d = run()
    print(d.group_by("commodity").agg(pl.len().alias("n"), pl.col("month").max().alias("last"),
                                       pl.col("price").last().alias("latest"), pl.col("unit").first()).sort("commodity"))
