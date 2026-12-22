"""Pakistan oil-shock pass-through, estimated only from public data.

1. Fuel import bill elasticity
   12-month log change of Pakistan's monthly HS27 import value (UN Comtrade) on
   the 12-month log change of Brent averaged over the two prior months.
   Twelve-month differences remove seasonality and the slow drift in volumes.

2. Consumer price pass-through
   12-month CPI inflation (IMF) on the 12-month change in Brent priced in rupees
   six months earlier, plus inflation a year earlier for persistence.

Both use HAC (Newey-West, 12 lags) standard errors because overlapping
12-month changes are autocorrelated. Coefficients and 95% ranges feed the
scenario simulator; the simulator never reports a single "forecast".

3. Back-test
   The inflation equation is fitted on data up to February 2026 only. Oil
   explains only part of Pakistan's inflation (food, administered prices and
   monetary policy matter more), so the equation is NOT used to forecast the
   inflation level. The test asks a narrower question: how much of the change
   in inflation since February 2026 does the oil channel account for?
   oil-attributable change(t) = coefficient x [oil term(t) - oil term(Feb 2026)]
"""
from datetime import date

import numpy as np
import polars as pl
import statsmodels.api as sm

CPI_LAG = 6
FIT_END = date(2026, 3, 1)


def monthly_frame(fred, pak_monthly, fx, cpi):
    brent = (fred.filter(pl.col("series_id") == "DCOILBRENTEU")
                 .with_columns(pl.col("date").dt.truncate("1mo").alias("month"))
                 .group_by("month").agg(pl.col("value").mean().alias("brent_usd")))
    bill = pak_monthly.filter(pl.col("hs") == "27").select("month", pl.col("value_usd").alias("fuel_imports_usd"))
    pkr = fx.filter(pl.col("iso3") == "PAK").select("month", pl.col("lcu_per_usd").alias("pkr_per_usd"))
    idx = (cpi.filter((pl.col("iso3") == "PAK") & (pl.col("cpi_group") == "All items") & (pl.col("measure") == "IX"))
              .select("month", pl.col("value").alias("cpi_index")))
    d = (brent.join(bill, on="month", how="left").join(pkr, on="month", how="left")
              .join(idx, on="month", how="left").sort("month"))
    return d.with_columns(
        (pl.col("brent_usd") * pl.col("pkr_per_usd")).alias("brent_pkr"),
        ((pl.col("brent_usd").shift(1) + pl.col("brent_usd").shift(2)) / 2).alias("brent_lag12avg"),
    ).with_columns(
        (pl.col("fuel_imports_usd").log() - pl.col("fuel_imports_usd").log().shift(12)).alias("d12_bill"),
        (pl.col("brent_lag12avg").log() - pl.col("brent_lag12avg").log().shift(12)).alias("d12_brent"),
        (pl.col("cpi_index").log() - pl.col("cpi_index").log().shift(12)).alias("inflation"),
        (pl.col("brent_pkr").log() - pl.col("brent_pkr").log().shift(12)).alias("d12_brent_pkr"),
    ).with_columns(
        pl.col("d12_brent_pkr").shift(CPI_LAG).alias("d12_brent_pkr_lag"),
        pl.col("inflation").shift(12).alias("inflation_lag12"),
    )


def _fit(y, X):
    return sm.OLS(y, sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 12})


def estimates(frame):
    b = frame.drop_nulls(["d12_bill", "d12_brent"])
    m1 = _fit(b["d12_bill"].to_numpy(), b["d12_brent"].to_numpy())
    c = frame.drop_nulls(["inflation", "d12_brent_pkr_lag", "inflation_lag12"]).filter(pl.col("month") < FIT_END)
    m2 = _fit(c["inflation"].to_numpy(), np.column_stack([c["d12_brent_pkr_lag"], c["inflation_lag12"]]))
    ci1, ci2 = m1.conf_int(), m2.conf_int()
    rows = [
        {"parameter": "Fuel import bill elasticity to Brent", "estimate": m1.params[1], "low": ci1[1][0],
         "high": ci1[1][1], "n_months": int(m1.nobs), "r_squared": m1.rsquared,
         "first_month": b["month"].min(), "last_month": b["month"].max()},
        {"parameter": "CPI inflation points per 1% rise in Brent in PKR (6-month lag)",
         "estimate": m2.params[1], "low": ci2[1][0], "high": ci2[1][1], "n_months": int(m2.nobs),
         "r_squared": m2.rsquared, "first_month": c["month"].min(), "last_month": c["month"].max()},
    ]
    return pl.DataFrame(rows), m2


BASE_MONTH = date(2026, 2, 1)


def backtest(frame, model):
    b, (lo, hi) = model.params[1], model.conf_int()[1]
    base = frame.filter(pl.col("month") == BASE_MONTH).row(0, named=True)
    t = frame.filter(pl.col("month") >= BASE_MONTH).drop_nulls("d12_brent_pkr_lag")
    shift = pl.col("d12_brent_pkr_lag") - base["d12_brent_pkr_lag"]
    return t.select(
        "month",
        (pl.col("inflation") * 100).alias("actual_inflation_pct"),
        ((pl.col("inflation") - base["inflation"]) * 100).alias("actual_change_pts"),
        (shift * b * 100).alias("oil_attributable_pts"),
        (shift * lo * 100).alias("oil_attributable_low_pts"),
        (shift * hi * 100).alias("oil_attributable_high_pts"),
        (pl.col("month") >= FIT_END).alias("out_of_sample"))
