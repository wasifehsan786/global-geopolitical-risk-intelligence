"""UN Comtrade annual trade: imports by partner and total exports. How much of each country's fuel, cereal and
fertiliser imports come from Gulf states whose exports pass the Strait of Hormuz.

Uses the public preview endpoint (no key; 500 rows per call).
"""
import time
from pathlib import Path

import polars as pl

from ingest.http import get

URL = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
REPORTERS = {"PAK": 586, "CHN": 156, "IND": 699, "USA": 842, "GBR": 826,
             "DEU": 276, "JPN": 392, "SAU": 682, "ARE": 784}
# Gulf suppliers inside or bordering the Strait of Hormuz
GULF = {682: "Saudi Arabia", 784: "United Arab Emirates", 634: "Qatar", 414: "Kuwait",
        368: "Iraq", 364: "Iran", 512: "Oman", 48: "Bahrain"}
PARTNERS = {0: "World", **GULF}
COMMODITIES = {"27": "Fuels", "10": "Cereals", "31": "Fertilisers", "TOTAL": "All goods"}


def imports(years=range(2019, 2026)):
    rows = []
    for iso, code in REPORTERS.items():
        for year in years:  # the preview endpoint takes one period per call
            data = get(URL, {"reporterCode": code, "period": year,
                             "cmdCode": ",".join(COMMODITIES), "flowCode": "M,X",
                             "partnerCode": ",".join(map(str, PARTNERS))}).json()
            for r in data.get("data") or []:
                if r.get("partner2Code") not in (0, None) or r.get("motCode") not in (0, None):
                    continue
                rows.append({"iso3": iso, "year": int(r["period"]), "flow": r["flowCode"],
                             "hs": r["cmdCode"], "partner_code": r["partnerCode"],
                             "value_usd": float(r["primaryValue"] or 0)})
            time.sleep(1.2)  # public endpoint allows about one call a second
    df = pl.DataFrame(rows).unique(["iso3", "year", "flow", "hs", "partner_code"])
    return df.with_columns(pl.col("hs").replace_strict(COMMODITIES).alias("commodity"),
                           pl.col("partner_code").replace_strict(PARTNERS).alias("partner"),
                           pl.col("partner_code").is_in(list(GULF)).alias("is_gulf"))


def run(out=Path("data/raw")):
    out.mkdir(parents=True, exist_ok=True)
    df = imports().sort(["iso3", "year", "flow", "hs", "partner_code"])
    df.write_parquet(out / "comtrade_imports.parquet")
    return df


if __name__ == "__main__":
    d = run()
    share = (d.filter(pl.col("flow") == "M").group_by("iso3", "year", "commodity")
              .agg((pl.col("value_usd").filter(pl.col("is_gulf")).sum()
                    / pl.col("value_usd").filter(pl.col("partner") == "World").sum() * 100)
                   .round(1).alias("gulf_share_pct")))
    pl.Config.set_tbl_rows(80)
    print(d.group_by("iso3").agg(pl.col("year").max().alias("latest"), pl.len().alias("rows")).sort("iso3"))
    print(share.filter(pl.col("commodity") == "Fuels").pivot(on="year", index="iso3",
          values="gulf_share_pct", sort_columns=True).sort("iso3"))


MONTHLY_HS = {"27": "Fuels", "2709": "Crude oil", "2710": "Refined products", "2711": "Gas (LNG/LPG)"}


def pakistan_monthly(start=(2019, 1), end=(2026, 6)):
    """Pakistan's monthly fuel imports (value and net weight) from all partners."""
    rows, (y, m) = [], start
    while (y, m) <= end:
        data = get(URL.replace("/C/A/", "/C/M/"),
                   {"reporterCode": 586, "period": f"{y}{m:02d}", "cmdCode": ",".join(MONTHLY_HS),
                    "flowCode": "M", "partnerCode": 0}).json()
        for r in data.get("data") or []:
            if r.get("partner2Code") not in (0, None) or r.get("motCode") not in (0, None):
                continue
            rows.append({"month": f"{y}-{m:02d}-01", "hs": r["cmdCode"],
                         "value_usd": float(r["primaryValue"] or 0),
                         "net_kg": float(r["netWgt"] or 0) or None})
        time.sleep(1.2)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    df = pl.DataFrame(rows).unique(["month", "hs"])
    return (df.with_columns(pl.col("month").str.to_date(),
                            pl.col("hs").replace_strict(MONTHLY_HS).alias("product"))
              .sort(["hs", "month"]))


def run_monthly(out=Path("data/raw")):
    df = pakistan_monthly()
    df.write_parquet(out / "comtrade_pak_monthly.parquet")
    return df
