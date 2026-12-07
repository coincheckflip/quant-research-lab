# -*- coding: utf-8 -*-
"""Frozen local support-window grid for the user's triple-low confirmation setup."""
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
TOL, GAP, BOUNCE = 0.004, 1, 0.005
WINDOWS = (12, 18, 24)  # 60, 90, 120 minutes of completed 5m bars
CONFIRM_RISE, MAX_BARS_AFTER_TOUCH = 0.010, 6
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


def setup(ctx, i, window):
    bars = ctx.b5[max(0, i - window):i]  # support/touches are known before current confirmation bar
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
    age = len(bars) - 1 - touches[-1]
    if age > MAX_BARS_AFTER_TOUCH:
        return None
    if any(max(b["h"] for b in bars[a:b + 1]) / support - 1 < BOUNCE
           for a, b in zip(touches[:-1], touches[1:])):
        return None
    return support, len(touches), age


def run_one(by_day, days_all, days, window):
    out = []
    for d in days:
        ctx = E.DayCtx(by_day, days_all, d)
        busy_until, count = None, 0
        for i in range(1, len(ctx.b5) - 1):
            b = ctx.b5[i]
            if not T0 <= b["m"] <= T1:
                continue
            s = setup(ctx, i, window)
            if s is None:
                continue
            support, touch_count, age = s
            if b["c"] <= b["o"] or b["c"] < support * (1 + CONFIRM_RISE):
                continue
            if count >= DAILY_LIMIT or (busy_until is not None and ctx.t_entry(i) <= busy_until):
                continue
            stop = support * (1 - STOP_BUFFER)
            est = (b["c"] - stop) / b["c"]
            if est <= 0 or est > RISK_MAX:
                continue
            if est < RISK_MIN:
                stop = b["c"] * (1 - RISK_MIN)
            tr = E.track_eye(ctx, i, 1, stop, tp=TARGET, hold=MAX_HOLD,
                             cost=COST, close_m=CLOSE_M)
            if tr is None or tr["sd"] > RISK_MAX:
                continue
            out.append({"date": d.isoformat(), "signal_min_et": b["m"], "window_bars": window,
                        "touches": touch_count, "bars_after_touch": age, "support": support,
                        "entry": tr["e"], "exit": tr["x"], "stop_risk": tr["sd"],
                        "net_pct": tr["R"] * tr["sd"], "R": tr["R"], "exit_reason": tr["why"]})
            busy_until, count = tr["t_exit"], count + 1
    return out


def metrics(trades):
    if not trades:
        return {"n": 0, "win_pct": float("nan"), "mean_pct": float("nan"),
                "sum_pct": 0.0, "mean_R": float("nan"), "sum_R": 0.0, "maxdd_R": 0.0}
    rs = [t["R"] for t in trades]
    eq = peak = 0.0; dd = 0.0
    for r in rs:
        eq += r; peak = max(peak, eq); dd = min(dd, eq - peak)
    return {"n": len(trades), "win_pct": sum(t["net_pct"] > 0 for t in trades) / len(trades),
            "mean_pct": sum(t["net_pct"] for t in trades) / len(trades),
            "sum_pct": sum(t["net_pct"] for t in trades), "mean_R": sum(rs) / len(rs),
            "sum_R": sum(rs), "maxdd_R": dd}


def main():
    by_day, days_all = H.all_days("SOXL")
    trades = []
    for window in WINDOWS:
        trades.extend(run_one(by_day, days_all, days_all, window))
    rows = []
    for window in WINDOWS:
        tt = [t for t in trades if t["window_bars"] == window]
        for period, (start, end) in PERIODS.items():
            rows.append({"window_bars": window, "period": period,
                         **metrics([t for t in tt if start <= date.fromisoformat(t["date"]) <= end])})
    with (RUN / "support_window_metrics.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with (RUN / "support_window_trades.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0])); w.writeheader()
        w.writerows(sorted(trades, key=lambda t: (t["date"], t["signal_min_et"], t["window_bars"])))
    for r in rows:
        print(f"window={r['window_bars']} bars {r['period']:>4}: n={r['n']:4d} win={r['win_pct']:.1%} "
              f"mean={r['mean_pct']:.3%} sum={r['sum_pct']:.2%} meanR={r['mean_R']:.3f} "
              f"sumR={r['sum_R']:.1f} DD={r['maxdd_R']:.1f}R")
    print("latest source day:", max(days_all))


if __name__ == "__main__":
    main()
