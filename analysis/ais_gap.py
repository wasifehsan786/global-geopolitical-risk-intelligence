"""How far AIS-based PortWatch counts fall short of independently reported
Hormuz transit counts in the same windows (dark transits, spoofing, coverage)."""
import polars as pl


def hormuz_gap(daily, external):
    h = daily.filter(pl.col("chokepoint") == "Strait of Hormuz").select("date", "n_total")
    out = []
    for r in external.iter_rows(named=True):
        w = h.filter(pl.col("date").is_between(r["window_start"], r["window_end"]))
        days = (r["window_end"] - r["window_start"]).days + 1
        pw = w["n_total"].sum() if w.height == days else None
        out.append({**r, "days": days, "portwatch_transits": pw,
                    "reported_per_day": r["reported_transits"] / days,
                    "portwatch_per_day": None if pw is None else pw / days,
                    "portwatch_share_pct": None if pw is None else pw / r["reported_transits"] * 100})
    return pl.DataFrame(out)
