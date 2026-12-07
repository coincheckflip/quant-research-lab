# -*- coding: utf-8 -*-
"""Isolated, read-only-market-data replay of ML002's frozen support-touch grid."""
from datetime import date
from pathlib import Path
import csv
import sys

RUN = Path(__file__).resolve().parent
sys.path.insert(0, str(RUN.parents[2]))  # research/
sys.path.insert(0, str(RUN.parents[2] / "eye"))
import harness as H
import eye_lib as E

COST = 0.0008
TOLERANCES = (0.002, 0.004, 0.006)
GAP, BOUNCE, LOOKBACK = 3, 0.005, 36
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


def triple_bottom(ctx, i, tol):
    bars = ctx.b5[max(0, i - LOOKBACK):i + 1]
    support = min(b["l"] for b in bars)
    raw = [j for j, b in enumerate(bars) if b["l"] <= support * (1 + tol)]
    touches = []
    for j in raw:
        if not touches or j - touches[-1] >= GAP:
            touches.append(j)
    last = len(bars) - 1
    if len(touches) < 3 or last not in raw:
        return None
    if any(max(b["h"] for b in bars[a:b + 1]) / support - 1 < BOUNCE
           for a, b in zip(touches[:-1], touches[1:])):
        return None
    return support


def run_one(by_day, days_all, days, tol):
    out = []
    for d in days:
        ctx = E.DayCtx(by_day, days_all, d)
        busy_until = None
        count = 0
        for i in range(1, len(ctx.b5) - 1):
            b = ctx.b5[i]
            if not T0 <= b["m"] <= T1:
                continue
            support = triple_bottom(ctx, i, tol)
            if support is None:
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
            net_pct = (trade["x"] / trade["e"] - 1) - COST
            out.append({"date": d.isoformat(), "signal_min_et": b["m"], "tol": tol,
                        "side": "long", "entry": trade["e"], "exit": trade["x"],
                        "stop_risk": trade["sd"], "net_pct": net_pct, "R": trade["R"],
                        "exit_reason": trade["why"]})
            busy_until, count = trade["t_exit"], count + 1
    return out


def metrics(trades):
    if not trades:
        return {"n": 0, "win_pct": float("nan"), "mean_pct": float("nan"),
                "sum_pct": 0.0, "mean_R": float("nan"), "sum_R": 0.0, "maxdd_R": 0.0}
    rs = [t["R"] for t in trades]
    eq, peak, dd = 0.0, 0.0, 0.0
    for r in rs:
        eq += r
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    return {"n": len(trades),
            "win_pct": sum(t["net_pct"] > 0 for t in trades) / len(trades),
            "mean_pct": sum(t["net_pct"] for t in trades) / len(trades),
            "sum_pct": sum(t["net_pct"] for t in trades),
            "mean_R": sum(rs) / len(rs), "sum_R": sum(rs), "maxdd_R": dd}


def main():
    by_day, days_all = H.all_days("SOXL")
    all_trades = []
    all_dates = days_all
    for tol in TOLERANCES:
        tr = run_one(by_day, days_all, all_dates, tol)
        all_trades.extend(tr)
    metrics_rows = []
    for tol in TOLERANCES:
        tt = [t for t in all_trades if t["tol"] == tol]
        for period, (start, end) in PERIODS.items():
            m = metrics([t for t in tt if start <= date.fromisoformat(t["date"]) <= end])
            metrics_rows.append({"tolerance": tol, "period": period, **m})
    with (RUN / "touch_grid_metrics.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(metrics_rows[0]))
        w.writeheader(); w.writerows(metrics_rows)
    with (RUN / "touch_grid_trades.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(all_trades[0]))
        w.writeheader(); w.writerows(sorted(all_trades, key=lambda t: (t["date"], t["signal_min_et"], t["tol"])))
    for r in metrics_rows:
        print(f"tol={r['tolerance']:.3f} {r['period']:>4}: n={r['n']:4d} win={r['win_pct']:.1%} "
              f"mean={r['mean_pct']:.3%} sum={r['sum_pct']:.2%} meanR={r['mean_R']:.3f} "
              f"sumR={r['sum_R']:.1f} DD={r['maxdd_R']:.1f}R")
    print(f"latest source day: {max(days_all)}")


if __name__ == "__main__":
    main()
