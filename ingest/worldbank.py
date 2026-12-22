"""World Bank WDI annual indicators for the nine exposure countries."""
from pathlib import Path

import polars as pl

from ingest.http import get

COUNTRIES = {"PAK": "Pakistan", "CHN": "China", "IND": "India", "USA": "United States",
             "GBR": "United Kingdom", "DEU": "Germany", "JPN": "Japan",
             "SAU": "Saudi Arabia", "ARE": "United Arab Emirates"}

INDICATORS = {
    "EG.IMP.CONS.ZS": "Energy imports, net (% of energy use)",
    "TM.VAL.FUEL.ZS.UN": "Fuel imports (% of merchandise imports)",
    "TM.VAL.FOOD.ZS.UN": "Food imports (% of merchandise imports)",
    "TX.VAL.FUEL.ZS.UN": "Fuel exports (% of merchandise exports)",
    "NE.IMP.GNFS.ZS": "Imports of goods and services (% of GDP)",
    "BN.CAB.XOKA.GD.ZS": "Current account balance (% of GDP)",
    "FI.RES.TOTL.MO": "Total reserves in months of imports",
    "FP.CPI.TOTL.ZG": "Inflation, consumer prices (annual %)",
    "NY.GDP.MKTP.CD": "GDP (current US$)",
    "TM.VAL.MRCH.CD.WT": "Merchandise imports (current US$)",
}
URL = "https://api.worldbank.org/v2/country/{c}/indicator/{i}"


def indicator(code, start=2010):
    # The API returns 5xx pages for multi-country or date-filtered requests,
    # so ask one country at a time for its full history and filter here.
    rows = []
    for iso in COUNTRIES:
        try:
            data = get(URL.format(c=iso, i=code), {"format": "json", "per_page": 100}, retries=7).json()
        except RuntimeError:
            print(f"  unavailable: {code} {iso}")
            continue
        if len(data) < 2 or not data[1]:
            continue
        rows += [{"iso3": iso, "year": int(r["date"]), "indicator_id": code,
                  "value": float(r["value"])}
                 for r in data[1] if r["value"] is not None and int(r["date"]) >= start]
    return pl.DataFrame(rows)


def run(out=Path("data/raw")):
    out.mkdir(parents=True, exist_ok=True)
    df = pl.concat([d for d in (indicator(c) for c in INDICATORS) if d.height])
    df = df.with_columns(pl.col("indicator_id").replace_strict(INDICATORS).alias("indicator"),
                         pl.col("iso3").replace_strict(COUNTRIES).alias("country"))
    df.sort(["indicator_id", "iso3", "year"]).write_parquet(out / "wdi_annual.parquet")
    return df


if __name__ == "__main__":
    d = run()
    print(d.group_by("indicator_id").agg(pl.len().alias("n"), pl.col("year").max().alias("latest"),
                                          pl.col("iso3").n_unique().alias("countries")).sort("indicator_id"))
