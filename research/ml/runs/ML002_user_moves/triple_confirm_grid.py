# -*- coding: utf-8 -*-
"""Frozen post-triple-support confirmation grid; reads existing data only."""
from datetime import date
from pathlib import Path
import csv
import sys

RUN = Path(__file__).resolve().parent
sys.path.insert(0, str(RUN.parents[2]))
sys.path.insert(0, str(RUN.parents[2] / "eye"))
import harness as H
import eye_lib as E

COST = 0.0008
TOL, GAP, BOUNCE, LOOKBACK = 0.004, 3, 0.005, 36
MAX_BARS_AFTER_TOUCH = 6
CONFIRM_RISES = (0.005, 0.010, 0.015)
T0, T1 = 30, 300
STOP_BUFFER, RISK_MIN, RISK_MAX = 0.002, 0.010, 0.025
TARGET, MAX_HOLD, DAILY_LIMIT, CLOSE_M = 0.03, 120, 2, 385
PERIODS = {
    "old": (date(2024, 10, 1), date(2025, 9, 19)),
    "dev": (date(2025, 10, 1), date(2026, 6, 30)),
    "hold": (date(2026, 7, 1), date(2026, 9, 22)),
    "full": (date(2025, 10, 1), date(2026, 9, 22)),
    "new": (date(2026, 9, 23), date(2099, 1, 1)),
}


def prior_support_setup(ctx, i):
    """Find >=3 spaced support touches strictly before current confirmation bar."""
    bars = ctx.b5[max(0, i - LOOKBACK - 1):i]
    if len(bars) < 3:
        return None
    support = min(b["l"] for b in bars)
    raw = [j for j, b in enumerate(bars) if b["l"] <= support * (1 + TOL)]
    touches = []
    for j in raw:
        if not touches or j - touches[-1] >= GAP:
            touches.append(j)
    if len(touches) < 3:
        return None
    last = touches[-1]
    bars_after = len(bars) - 1 - last
    if bars_after > MAX_BARS_AFTER_TOUCH:
        return None
    if any(max(b["h"] for b in bars[a:b + 1]) / support - 1 < BOUNCE
           for a, b in zip(touches[:-1], touches[1:])):
        return None
    return support, len(touches), bars_after


def run_one(by_day, days_all, days, rise):
    out = []
    for d in days:
        ctx = E.DayCtx(by_day, days_all, d)
        busy_until, count = None, 0
        for i in range(1, len(ctx.b5) - 1):
            b = ctx.b5[i]
            if not T0 <= b["m"] <= T1:
                continue
            setup = prior_support_setup(ctx, i)
            if setup is None:
                continue
            support, touch_count, age = setup
            if b["c"] <= b["o"] or b["c"] < support * (1 + rise):
                continue
            if count >= DAILY_LIMIT or (busy_until is not None and ctx.t_entry(i) <= busy_until):
                continue
            stop = support * (1 - STOP_BUFFER)
            estimated_risk = (b["c"] - stop) / b["c"]
            if estimated_risk <= 0 or estimated_risk > RISK_MAX:
                continue
            if estimated_risk < RISK_MIN:
                stop = b["c"] * (1 - RISK_MIN)
            trade = E.track_eye(ctx, i, 1, stop, tp=TARGET, hold=MAX_HOLD,
                                cost=COST, close_m=CLOSE_M)
            if trade is None or trade["sd"] > RISK_MAX:
                continue
            net_pct = trade["R"] * trade["sd"]
            out.append({"date": d.isoformat(), "signal_min_et": b["m"], "confirm_rise": rise,
                        "touches": touch_count, "bars_after_touch": age,
                        "support": support, "side": "long", "entry": trade["e"],
                        "exit": trade["x"], "stop_risk": trade["sd"], "net_pct": net_pct,
                        "R": trade["R"], "exit_reason": trade["why"]})
            busy_until, count = trade["t_exit"], count + 1
    return out


def metrics(trades):
    if not trades:
        return {"n": 0, "win_pct": float("nan"), "mean_pct": float("nan"),
                "sum_pct": 0.0, "mean_R": float("nan"), "sum_R": 0.0, "maxdd_R": 0.0}
    rs = [t["R"] for t in trades]
    eq = peak = 0.0
    dd = 0.0
    for r in rs:
        eq += r
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    return {"n": len(trades), "win_pct": sum(t["net_pct"] > 0 for t in trades) / len(trades),
            "mean_pct": sum(t["net_pct"] for t in trades) / len(trades),
            "sum_pct": sum(t["net_pct"] for t in trades),
            "mean_R": sum(rs) / len(rs), "sum_R": sum(rs), "maxdd_R": dd}


def main():
    by_day, days_all = H.all_days("SOXL")
    trades = []
    for rise in CONFIRM_RISES:
        trades.extend(run_one(by_day, days_all, days_all, rise))
    rows = []
    for rise in CONFIRM_RISES:
        tt = [t for t in trades if t["confirm_rise"] == rise]
        for period, (start, end) in PERIODS.items():
            rows.append({"confirm_rise": rise, "period": period,
                         **metrics([t for t in tt if start <= date.fromisoformat(t["date"]) <= end])})
    with (RUN / "triple_confirm_metrics.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with (RUN / "triple_confirm_trades.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0])); w.writeheader()
        w.writerows(sorted(trades, key=lambda t: (t["date"], t["signal_min_et"], t["confirm_rise"])))
    for r in rows:
        print(f"rise={r['confirm_rise']:.1%} {r['period']:>4}: n={r['n']:4d} win={r['win_pct']:.1%} "
              f"mean={r['mean_pct']:.3%} sum={r['sum_pct']:.2%} meanR={r['mean_R']:.3f} "
              f"sumR={r['sum_R']:.1f} DD={r['maxdd_R']:.1f}R")
    print("latest source day:", max(days_all))


if __name__ == "__main__":
    main()
