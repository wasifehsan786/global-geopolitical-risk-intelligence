"""Event study: how much did a price move after each event, measured against
how much it normally moves?

Daily series (FRED): cumulative log return from the last close before the event
to 1, 5 and 20 trading days after it. The yardstick is the standard deviation of
daily log returns over trading days -260 to -21 before the event, scaled by
sqrt(horizon). |z| >= 1.96 is flagged as an unusual move.

Monthly series (Pink Sheet): change from the month before the event to 1 and 3
months after it, against the spread of all same-length changes in the previous
60 months.

A z is left blank when the volatility window contains an undefined return
(a negative price), rather than guessing a yardstick.

A large z says the move was unusual for that market at that time. It does not
prove the event caused it: other news lands in the same window.
"""
import math

import polars as pl

DAILY_SERIES = ["DCOILBRENTEU", "DCOILWTICO", "DHHNGSP", "DTWEXBGS",
                "DEXINUS", "DEXCHUS", "DEXJPUS", "DEXUSUK", "DEXUSEU"]
DAILY_H = [1, 5, 20]
MONTHLY_H = [1, 3]
Z_FLAG = 1.96


def _daily_one(px, event_date):
    """px: one series sorted by date with columns date, value."""
    after = px.filter(pl.col("date") >= event_date)
    before = px.filter(pl.col("date") < event_date)
    if before.height < 261 or after.height == 0:
        return []
    base = before["value"][-1]
    lr = before.select(pl.col("value").log().diff()).to_series().drop_nulls()
    window = lr[-260:-20]
    # A return is undefined across a non-positive price (WTI closed at -37.63 on
    # 20 April 2020). If the window holds one, there is no yardstick: z is blank.
    sd = None if window.is_nan().any() or window.is_infinite().any() else window.std()
    out = []
    for h in DAILY_H:
        if after.height < h:
            continue
        ret = math.log(after["value"][h - 1] / base)
        out.append({"horizon": f"+{h}d", "horizon_n": h, "pct_change": (math.exp(ret) - 1) * 100,
                    "z": ret / (sd * math.sqrt(h)) if sd else None,
                    "base_value": base, "end_value": after["value"][h - 1],
                    "end_date": after["date"][h - 1]})
    return out


def daily(fred, events):
    rows = []
    for sid in DAILY_SERIES:
        px = fred.filter(pl.col("series_id") == sid).sort("date")
        name = px["series"][0]
        for e in events.iter_rows(named=True):
            for r in _daily_one(px, e["date"]):
                rows.append({"event_id": e["event_id"], "series_id": sid, "series": name, **r})
    return pl.DataFrame(rows).with_columns((pl.col("z").abs() >= Z_FLAG).alias("unusual"))


def monthly(pink, events):
    rows = []
    for name in pink["commodity"].unique().sort():
        px = pink.filter(pl.col("commodity") == name).sort("month")
        months, vals = px["month"].to_list(), px["price"].to_list()
        for e in events.iter_rows(named=True):
            ev_m = e["date"].replace(day=1)
            if ev_m not in months:
                continue
            i = months.index(ev_m)
            if i < 61:
                continue
            base = vals[i - 1]
            for h in MONTHLY_H:
                if i + h - 1 >= len(vals):
                    continue
                ret = math.log(vals[i + h - 1] / base)
                hist = [math.log(vals[j + h] / vals[j]) for j in range(i - 61, i - 1 - h + 1)]
                m = sum(hist) / len(hist)
                sd = math.sqrt(sum((x - m) ** 2 for x in hist) / (len(hist) - 1))
                rows.append({"event_id": e["event_id"], "commodity": name,
                             "group": px["group"][0], "horizon": f"+{h}m", "horizon_n": h,
                             "pct_change": (math.exp(ret) - 1) * 100,
                             "z": ret / sd if sd else None,
                             "base_value": base, "end_value": vals[i + h - 1]})
    return pl.DataFrame(rows).with_columns((pl.col("z").abs() >= Z_FLAG).alias("unusual"))
