"""Unit tests for the analysis methods on small, hand-checkable inputs."""
import math
from datetime import date, timedelta

import polars as pl
import pytest

from analysis import ais_gap, chokepoints, event_study


def _prices(n=400, start=date(2020, 1, 1), step=0.0):
    days = [start + timedelta(days=i) for i in range(n)]
    vals = [100 * math.exp(step * i + 0.01 * ((-1) ** i)) for i in range(n)]
    return pl.DataFrame({"date": days, "value": vals})


def test_event_study_uses_last_close_before_event():
    px = _prices()
    ev_day = px["date"][300]
    rows = event_study._daily_one(px, ev_day)
    one = next(r for r in rows if r["horizon_n"] == 1)
    assert one["base_value"] == pytest.approx(px["value"][299])
    assert one["end_value"] == pytest.approx(px["value"][300])


def test_event_study_z_scales_with_volatility():
    px = _prices()
    jump = px.with_columns(pl.when(pl.arange(0, pl.len()) >= 300).then(pl.col("value") * 1.10)
                           .otherwise(pl.col("value")).alias("value"))
    one = next(r for r in event_study._daily_one(jump, px["date"][300]) if r["horizon_n"] == 1)
    assert one["pct_change"] > 9
    assert abs(one["z"]) > 1.96


def test_event_study_skips_when_history_too_short():
    px = _prices(n=100)
    assert event_study._daily_one(px, px["date"][50]) == []


def _daily_transits():
    days = [date(2023, 1, 1) + timedelta(days=i) for i in range(1300)]
    rows = []
    for d in days:
        n = 100 if d < date(2026, 3, 1) else 4
        rows.append({"date": d, "chokepoint_id": "chokepoint6", "chokepoint": "Strait of Hormuz",
                     "n_total": n, "n_tanker": n // 2, "n_container": 10, "n_dry_bulk": 10,
                     "n_general_cargo": 5, "n_roro": 1, "capacity": n * 1000})
    return pl.DataFrame(rows)


def test_disruption_against_2023_normal():
    d = chokepoints.daily_disruption(_daily_transits())
    last = d.filter(pl.col("date") == pl.col("date").max()).row(0, named=True)
    assert last["normal_daily"] == pytest.approx(100)
    assert last["pct_vs_normal"] == pytest.approx(-96)


def test_ais_gap_share():
    ext = pl.DataFrame({"window_start": [date(2026, 3, 2)], "window_end": [date(2026, 3, 8)],
                        "reported_transits": [56]})
    g = ais_gap.hormuz_gap(_daily_transits(), ext).row(0, named=True)
    assert g["portwatch_transits"] == 28
    assert g["portwatch_share_pct"] == pytest.approx(50)
