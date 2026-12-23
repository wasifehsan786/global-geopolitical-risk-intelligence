"""Checks on the committed marts that the Power BI report reads."""
from pathlib import Path

import polars as pl
import pytest

MARTS = Path("data/marts")
EXPECTED = ["dim_events", "dim_chokepoint", "fact_chokepoint_daily", "fact_chokepoint_monthly",
            "fact_route_diversion", "fact_hormuz_ais_gap", "fact_event_price_daily",
            "fact_event_commodity_monthly", "fact_prices_daily", "fact_commodity_monthly",
            "fact_country_year", "fact_country_month", "fact_pak_monthly", "pak_estimates",
            "pak_backtest", "pak_baseline"]


@pytest.fixture(scope="module")
def m():
    return {n: pl.read_parquet(MARTS / f"{n}.parquet") for n in EXPECTED}


def test_all_marts_present(m):
    assert all(m[n].height > 0 for n in EXPECTED)


def test_every_event_has_a_source(m):
    ev = m["dim_events"]
    assert ev["source_url"].str.starts_with("https://").all()
    assert ev["event_id"].is_unique().all()


def test_event_keys_resolve(m):
    ids = set(m["dim_events"]["event_id"])
    assert set(m["fact_event_price_daily"]["event_id"]) <= ids
    assert set(m["fact_event_commodity_monthly"]["event_id"]) <= ids


def test_chokepoint_keys_resolve(m):
    ids = set(m["dim_chokepoint"]["chokepoint_id"])
    assert set(m["fact_chokepoint_daily"]["chokepoint_id"]) <= ids


def test_hormuz_closure_visible(m):
    h = m["fact_chokepoint_daily"].join(m["dim_chokepoint"].select("chokepoint_id", "chokepoint"),
                                        on="chokepoint_id")
    h = h.filter(pl.col("chokepoint") == "Strait of Hormuz")
    feb = h.filter(pl.col("date").dt.strftime("%Y-%m") == "2026-02")["n_total"].mean()
    apr = h.filter(pl.col("date").dt.strftime("%Y-%m") == "2026-04")["n_total"].mean()
    assert apr < feb * 0.2


def test_nine_countries(m):
    assert m["fact_country_month"]["iso3"].n_unique() == 9


def test_pakistan_estimates_are_ranges(m):
    e = m["pak_estimates"]
    assert ((e["low"] <= e["estimate"]) & (e["estimate"] <= e["high"])).all()


def test_pakistan_baseline(m):
    b = m["pak_baseline"].row(0, named=True)
    assert 5e9 < b["fuel_import_bill_usd"] < 40e9
    assert b["gdp_usd"] > 1e11


def test_no_nan_in_any_mart(m):
    # NaN is not a blank: it compares as larger than any number, so it can
    # silently pass a threshold such as |z| >= 1.96.
    for name, df in m.items():
        for c, t in df.schema.items():
            if t.is_float():
                assert not df[c].is_nan().any(), f"{name}.{c} has NaN"


def test_undefined_return_gives_blank_z(m):
    # WTI settled at -37.63 on 20 April 2020; the yardstick window for E07 holds
    # that day, so its z-scores must be blank and never flagged as unusual.
    e = m["fact_event_price_daily"].filter((pl.col("event_id") == "E07") & (pl.col("series_id") == "DCOILWTICO"))
    assert e.height == 3
    assert e["z"].is_null().all() and e["unusual"].is_null().all()
