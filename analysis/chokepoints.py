"""Chokepoint disruption: how far daily transits sit from their own normal level.

Normal = the chokepoint's average daily transits from 1 Jan to 31 Oct 2023,
the last stretch before the Red Sea attacks (Nov 2023) and the Hormuz closure
(Mar 2026). Using one fixed, named window keeps every percentage comparable and
easy to check. A rolling 7-day mean removes day-of-week noise.
"""
from datetime import date

import polars as pl

FOCUS = ["Strait of Hormuz", "Bab el-Mandeb Strait", "Suez Canal", "Bosporus Strait",
         "Cape of Good Hope", "Panama Canal", "Malacca Strait"]
BASE_START, BASE_END = date(2023, 1, 1), date(2023, 10, 31)
VESSEL_TYPES = {"n_tanker": "Tanker", "n_container": "Container", "n_dry_bulk": "Dry bulk",
                "n_general_cargo": "General cargo", "n_roro": "Ro-ro"}


def baseline(daily):
    return (daily.filter(pl.col("date").is_between(BASE_START, BASE_END))
                 .group_by("chokepoint_id", "chokepoint")
                 .agg(pl.col("n_total").mean().alias("normal_daily"),
                      pl.col("n_tanker").mean().alias("normal_tanker"),
                      pl.col("capacity").mean().alias("normal_capacity")))


def daily_disruption(daily):
    base = baseline(daily)
    return (daily.sort(["chokepoint_id", "date"])
                 .with_columns(pl.col("n_total").rolling_mean(7).over("chokepoint_id").alias("transits_7d"),
                               pl.col("n_tanker").rolling_mean(7).over("chokepoint_id").alias("tankers_7d"))
                 .join(base.drop("chokepoint"), on="chokepoint_id")
                 .with_columns(((pl.col("transits_7d") / pl.col("normal_daily") - 1) * 100)
                               .alias("pct_vs_normal"),
                               ((pl.col("tankers_7d") / pl.col("normal_tanker") - 1) * 100)
                               .alias("tanker_pct_vs_normal"),
                               pl.col("chokepoint").is_in(FOCUS).alias("is_focus")))


def monthly(daily):
    base = baseline(daily)
    long = daily.unpivot(index=["chokepoint_id", "chokepoint", "date"], on=list(VESSEL_TYPES),
                         variable_name="vtype", value_name="transits")
    return (long.with_columns(pl.col("date").dt.truncate("1mo").alias("month"),
                              pl.col("vtype").replace_strict(VESSEL_TYPES).alias("vessel_type"))
                .group_by("chokepoint_id", "chokepoint", "month", "vessel_type")
                .agg(pl.col("transits").mean().alias("avg_daily_transits"),
                     pl.col("date").n_unique().alias("days"))
                .join(base.select("chokepoint_id", "normal_daily"), on="chokepoint_id")
                .sort(["chokepoint_id", "month", "vessel_type"]))


def diversion(daily):
    """Red Sea route (Suez + Bab el-Mandeb) versus the Cape of Good Hope, monthly."""
    route = {"Suez Canal": "Red Sea route", "Bab el-Mandeb Strait": "Red Sea route",
             "Cape of Good Hope": "Cape route"}
    m = (daily.filter(pl.col("chokepoint").is_in(list(route)))
              .with_columns(pl.col("chokepoint").replace_strict(route).alias("route"),
                            pl.col("date").dt.truncate("1mo").alias("month"))
              .group_by("route", "chokepoint", "month").agg(pl.col("n_total").mean().alias("avg_daily")))
    # Suez and Bab el-Mandeb count largely the same ships, so the route uses Bab el-Mandeb
    # for the Red Sea and Cape of Good Hope for the alternative, not a sum.
    keep = m.filter(pl.col("chokepoint").is_in(["Bab el-Mandeb Strait", "Cape of Good Hope"]))
    base = (keep.filter(pl.col("month").is_between(BASE_START, BASE_END))
                .group_by("route").agg(pl.col("avg_daily").mean().alias("normal")))
    return (keep.join(base, on="route")
                .with_columns(((pl.col("avg_daily") / pl.col("normal") - 1) * 100).alias("pct_vs_normal"))
                .sort(["route", "month"]))
