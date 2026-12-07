# -*- coding: utf-8 -*-
"""Isolated ML001 entry-fill comparison. Reads repository CSV/code; writes only here."""
import csv
import math
import statistics
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research" / "_stub"))
import soxl_monitor as M

COST = 0.0008
TP = 0.03
HOLD_MIN = 120
STOP_MIN = 0.015
STOP_MAX = 0.025
SIGNAL_START, SIGNAL_END = date(2024, 10, 3), date(2026, 10, 15)
PERIODS = {
    "pre": (date(2024, 10, 3), date(2025, 9, 30)),
    "full": (date(2025, 10, 1), date(2026, 9, 22)),
    "new_diag": (date(2026, 9, 23), date(2026, 10, 15)),
}


def load(symbol):
    return M.load_days(ROOT / "toss_data" / "soxl_lab" / f"{symbol}_1m.csv", None, None)


def entry_events(by_signal, by_exec, days):
    """Every qualifying completed SOXX ② signal, paired with SOXL execution levels."""
    events = []
    for d in days:
        if d not in by_signal or d not in by_exec:
            continue
        sx1, ex1 = by_signal[d], by_exec[d]
        sx5, ex5 = M.rth_5m(sx1, d), M.rth_5m(ex1, d)
        if len(sx5) != len(ex5) or any(a["m"] != b["m"] for a, b in zip(sx5, ex5)):
            continue
        vw_sig, vw_ex = M.vwap_series(sx5), M.vwap_series(ex5)
        for i in range(len(sx5) - 1):
            for side in (1, -1):
                ref = M.pull_at(sx5, vw_sig, i, side)
                if ref is None:
                    continue
                b = ex5[i]
                events.append({
                    "date": d, "m_order": sx5[i]["m"] + 5, "side": side,
                    "signal_i": i, "stop_ref": b["l"] if side > 0 else b["h"],
                    "signal_close": b["c"], "signal_vwap": vw_ex[i],
                })
    return sorted(events, key=lambda e: (e["date"], e["m_order"], -e["side"]))


def minute_of_day(bar):
    _, mm = M.et_min(bar[0])
    return mm - M.OPEN_M


def time_at(d, m):
    return (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + m)).astimezone(M.UTC)


def find_bar_at_or_after(b1, t):
    for i, b in enumerate(b1):
        if b[0] >= t:
            return i
    return None


def make_order(e, style):
    if style["kind"] == "market":
        return {"kind": "market"}
    level = e[style["ref"]]
    offset = style["offset"]
    # Positive offset improves price in the trade direction (lower long limit, higher short limit).
    limit = level * (1 - e["side"] * offset)
    return {"kind": "limit", "limit": limit, "valid": style["valid"]}


def fill_event(e, b1, style):
    """Return fill (bar index, price, timestamp) or expiry time if unfilled."""
    t0 = time_at(e["date"], e["m_order"])
    i0 = find_bar_at_or_after(b1, t0)
    if i0 is None or (b1[i0][0] - t0).total_seconds() >= 120:
        return None, t0 + timedelta(minutes=style.get("valid", 0))
    if style["kind"] == "market":
        return (i0, b1[i0][1], b1[i0][0]), b1[i0][0]
    end = t0 + timedelta(minutes=style["valid"])
    limit = style["limit"]
    for i in range(i0, len(b1)):
        t, o, h, l, c, v = b1[i]
        if t >= end or minute_of_day(b1[i]) >= 360:
            break
        if e["side"] > 0 and l <= limit:
            price = min(o, limit)
            return (i, price, t), t
        if e["side"] < 0 and h >= limit:
            price = max(o, limit)
            return (i, price, t), t
    return None, end


def simulate_trade(e, b1, fill, cost):
    i0, entry, t0 = fill
    raw_sd = e["side"] * (entry - e["stop_ref"]) / entry
    if not math.isfinite(raw_sd) or raw_sd <= 0 or raw_sd > STOP_MAX:
        return None
    sd = max(raw_sd, STOP_MIN)
    stop = entry * (1 - e["side"] * sd)
    target = entry * (1 + e["side"] * TP)
    deadline = min(t0 + timedelta(minutes=HOLD_MIN), time_at(e["date"], 385))
    last = None
    why = None
    for k in range(i0, len(b1)):
        t, o, h, l, c, v = b1[k]
        if t >= deadline:
            break
        last = b1[k]
        # Stop has priority when both thresholds are touched in one 1-minute bar.
        if (l <= stop) if e["side"] > 0 else (h >= stop):
            px = min(o, stop) if e["side"] > 0 else max(o, stop)
            why = "stop"
            tx = t
            break
        if (h >= target) if e["side"] > 0 else (l <= target):
            px, why, tx = target, "target", t
            break
    if why is None:
        if last is None:
            return None
        px, tx, why = last[4], last[0], "time"
    net_ret = e["side"] * (px / entry - 1) - cost
    return {"date": e["date"], "side": e["side"], "signal_m": e["m_order"],
            "t_in": t0, "t_out": tx, "entry": entry, "exit": px,
            "sd": sd, "R": net_ret / sd, "net_pct": net_ret * 100, "why": why}


def run_portfolio(events, by_exec, style_def, cost):
    out = []
    unavailable_until = None
    stats = {"signals": len(events), "busy_skips": 0, "invalid_stops": 0, "unfilled": 0}
    for e in events:
        if unavailable_until is not None and e["date"] == unavailable_until[0] and time_at(e["date"], e["m_order"]) < unavailable_until[1]:
            stats["busy_skips"] += 1
            continue
        b1 = by_exec.get(e["date"])
        if not b1:
            continue
        style = make_order(e, style_def)
        fill, release_time = fill_event(e, b1, style)
        if fill is None:
            stats["unfilled"] += 1
            unavailable_until = (e["date"], release_time)
            continue
        t = simulate_trade(e, b1, fill, cost)
        if t is None:
            stats["invalid_stops"] += 1
            # A touched limit has consumed the opportunity; an invalid risk distance is rejected.
            unavailable_until = (e["date"], fill[2])
            continue
        out.append(t)
        unavailable_until = (e["date"], t["t_out"] + timedelta(minutes=1))
    return out, stats


def summarize(trades, stats, cost):
    rs = [x["R"] for x in trades]
    net = [x["net_pct"] for x in trades]
    return {"cost": cost, "trades": len(trades), "signals": stats["signals"],
            "accepted_trade_pct_of_signals": len(trades) / stats["signals"] if stats["signals"] else 0,
            "mean_R": statistics.mean(rs) if rs else 0.0, "sum_R": sum(rs),
            "win_pct": sum(x > 0 for x in rs) / len(rs) if rs else 0.0,
            "mean_net_pct": statistics.mean(net) if net else 0.0,
            "sum_net_pct": sum(net), "busy_skips": stats["busy_skips"],
            "unfilled": stats["unfilled"], "invalid_stops": stats["invalid_stops"]}


def main():
    by_s, ds_s = load("SOXX")
    by_x, ds_x = load("SOXL")
    common = sorted(set(ds_s) & set(ds_x))
    common = [d for d in common if SIGNAL_START <= d <= SIGNAL_END]
    events = entry_events(by_s, by_x, common)
    styles = [{"kind": "market", "name": "market_next_open"}]
    for ref_name, key in (("signal_close", "signal_close"), ("session_vwap", "signal_vwap")):
        for valid in (5, 15, 30):
            styles.append({"kind": "limit", "name": f"limit_{ref_name}_{valid}m", "ref": key,
                           "offset": 0.0, "valid": valid})
    rows = []
    detail = []
    for lo_name, (lo, hi) in PERIODS.items():
        ds = [d for d in common if lo <= d <= hi]
        ev = [e for e in events if lo <= e["date"] <= hi]
        for s in styles:
            fees = [("equal_008", COST), ("equal_016_stress", 0.0016),
                    ("order_type_fee", 0.0012 if s["kind"] == "market" else COST)]
            for fee_case, cost in fees:
                trades, stats = run_portfolio(ev, by_x, s, cost)
                row = {"period": lo_name, "start": str(ds[0]) if ds else "", "end": str(ds[-1]) if ds else "",
                       "style": s["name"], "fee_case": fee_case, **summarize(trades, stats, cost)}
                rows.append(row)
                if fee_case in ("equal_008", "order_type_fee"):
                    for t in trades:
                        detail.append({"period": lo_name, "style": s["name"], "fee_case": fee_case, **t})
    with (OUT / "metrics.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    with (OUT / "trades_008.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(detail[0]) if detail else [])
        if detail:
            w.writeheader(); w.writerows(detail)
    print(f"shared complete sessions={len(common)}; SOXX signals={len(events)}; styles={len(styles)}")
    for p in PERIODS:
        print(f"\n[{p}]")
        for r in sorted((x for x in rows if x["period"] == p and x["fee_case"] == "equal_008"), key=lambda x: x["sum_R"], reverse=True):
            print(f"{r['style']:27} n={r['trades']:4d} accepted={r['accepted_trade_pct_of_signals']:.1%} mean={r['mean_R']:+.3f}R sum={r['sum_R']:+.2f}R net={r['sum_net_pct']:+.2f}% busy={r['busy_skips']} unfilled={r['unfilled']}")


if __name__ == "__main__":
    main()
