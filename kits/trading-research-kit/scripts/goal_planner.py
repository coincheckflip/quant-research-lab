#!/usr/bin/env python3
"""goal_planner.py — work backwards from a money goal: what per-trade return do you need, and what breaks when you add leverage?

Example:
    python goal_planner.py --start 10000 --goal 30000 --days 120 --trades-per-day 1
    (any currency unit, just be consistent)

Each trade wins with probability p for +a%, otherwise loses the stop (-stop%); tail_p of losses are tail_k x larger (gaps, slippage).
a is solved so that the mean net return per trade equals `edge`. Account multiple (leverage) L scales every trade.
Output: probability of reaching the goal before the deadline, probability of a -50% drawdown along the way,
median and 10th-percentile ending balance.
"""
import argparse, itertools
import numpy as np


def simulate(start, goal, T, edge, p, stop, L, tail_p=0.02, tail_k=3.0, sims=10000, seed=7):
    rng = np.random.default_rng(seed)
    lossmean = stop * (1 - tail_p + tail_p * tail_k)
    a = (edge + (1 - p) * lossmean) / p
    u, t = rng.random((sims, T)), rng.random((sims, T))
    r = np.where(u < p, a, -stop * np.where(t < tail_p, tail_k, 1.0)) / 100 * L
    r = np.maximum(r, -0.95)
    eq = start * np.cumprod(1 + r, axis=1)
    peak = np.maximum.accumulate(np.concatenate([np.full((sims, 1), start), eq], 1), 1)[:, 1:]
    dd = (eq / peak - 1).min(1)
    hit = (eq >= goal).any(1)
    return dict(win_size=a, p_hit=hit.mean() * 100, p_half=(dd <= -0.5).mean() * 100,
                end_med=np.median(eq[:, -1]), end_p10=np.quantile(eq[:, -1], 0.1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--goal", type=float, required=True)
    ap.add_argument("--days", type=int, required=True, help="trading days until the deadline")
    ap.add_argument("--trades-per-day", type=float, default=1)
    ap.add_argument("--win-rate", type=float, default=0.55)
    ap.add_argument("--stop", type=float, default=1.0, help="net loss of one stopped trade, %% (incl. costs)")
    ap.add_argument("--edges", default="0.05,0.10,0.15,0.20,0.30", help="candidate net mean per trade, %%")
    ap.add_argument("--levs", default="1,2,3,4,5")
    ap.add_argument("--sims", type=int, default=10000)
    a = ap.parse_args()
    T = max(1, int(round(a.days * a.trades_per_day)))
    need = (a.goal / a.start) ** (1 / T) - 1
    print(f"# Goal back-calculation: {a.start:,.0f} -> {a.goal:,.0f} ({a.goal/a.start:.2f}x) · {a.days} trading days · "
          f"{a.trades_per_day:g} trades/day · win rate {a.win_rate:.0%} · stop {a.stop}%\n")
    print(f"Plain compounding needs account growth of {need*100:+.3f}% per trade (= net per trade x leverage)\n")
    print("| Net per trade | Leverage | Size of a win | Reach goal | -50% drawdown | Median end | 10th pct end |")
    print("|---|---|---|---|---|---|---|")
    for e, L in itertools.product([float(x) for x in a.edges.split(",")], [float(x) for x in a.levs.split(",")]):
        R = simulate(a.start, a.goal, T, e, a.win_rate, a.stop, L, sims=a.sims)
        flag = " ⚠" if R["p_half"] > R["p_hit"] else ""
        print(f"| {e:+.2f}% | {L:g}x | {R['win_size']:+.2f}% | {R['p_hit']:.0f}% | {R['p_half']:.0f}%{flag} | {R['end_med']:,.0f} | {R['end_p10']:,.0f} |")
    print("\n⚠ = the chance of halving the account is higher than the chance of reaching the goal -> do not use that leverage.")
    print("How to read: 'reach goal' assumes that per-trade edge is REAL. Without a validated rule, this table is a wish.")
    print("Assumes independent trades; ignores clustered losing streaks and size-dependent slippage -> real drawdowns can be larger. Not investment advice.")


if __name__ == "__main__":
    main()
