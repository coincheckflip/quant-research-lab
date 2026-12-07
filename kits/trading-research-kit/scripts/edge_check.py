#!/usr/bin/env python3
"""edge_check.py — is your trade log (or backtest) a real edge, in numbers?

Input CSV: date, ret_pct (net % return of one trade) [, side] [, symbol]
Example:
    python edge_check.py my_trades.csv --level normal
    python edge_check.py my_trades.csv --cost 0.10     # if ret_pct is BEFORE costs

Shows: mean per trade with a date-clustered 95% interval, win rate and payoff, longest losing streak
and the chance of that streak happening by luck, drawdown, first vs. second half, sample size.
Three bars: beginner / normal / strict.
"""
import argparse
import numpy as np
import pandas as pd

LEVELS = {
    "beginner": dict(n=30, mean=0.05, lcb=False, halves=False),
    "normal": dict(n=100, mean=0.10, lcb=True, halves=True),
    "strict": dict(n=300, mean=0.20, lcb=True, halves=True),
}


def streak(x):
    b = c = 0
    for v in x:
        c = c + 1 if v <= 0 else 0
        b = max(b, c)
    return b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--cost", type=float, default=0.0, help="round-trip cost %% to subtract if ret_pct is before costs")
    ap.add_argument("--level", choices=LEVELS, default="normal")
    a = ap.parse_args()
    t = pd.read_csv(a.csv)
    t["date"] = pd.to_datetime(t["date"]).dt.date
    t = t.sort_values("date").reset_index(drop=True)
    r = t["ret_pct"].to_numpy(float) - a.cost
    n = len(r)
    rng = np.random.default_rng(0)
    by = pd.DataFrame({"d": t["date"], "r": r}).groupby("d")["r"].agg(["sum", "count"])
    s, c = by["sum"].to_numpy(), by["count"].to_numpy()
    boots = [s[i].sum() / c[i].sum() for i in (rng.integers(0, len(by), len(by)) for _ in range(3000))]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    win, loss = r[r > 0], r[r <= 0]
    p = (r > 0).mean()
    sk = streak(r)
    sim = [streak(np.where(rng.random(n) < p, 1.0, -1.0)) for _ in range(2000)]
    p_sk = np.mean(np.array(sim) >= sk)
    eq = np.cumsum(r)
    dd = np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)
    h1, h2 = r[: n // 2].mean(), r[n // 2:].mean()
    L = LEVELS[a.level]
    checks = [("Trades", f"{n} (need ≥{L['n']})", n >= L["n"]),
              ("Net mean per trade", f"{r.mean():+.3f}% (need ≥{L['mean']:+.2f}%)", r.mean() >= L["mean"]),
              ("95% interval (date-clustered)", f"{lo:+.3f} to {hi:+.3f}%", lo > 0 or not L["lcb"]),
              ("First half / second half", f"{h1:+.3f}% / {h2:+.3f}%", (h1 > 0 and h2 > 0) or not L["halves"])]
    ok = all(c[2] for c in checks)
    print(f"# Edge check ({a.level}) — {'PASSES the bar' if ok else 'does NOT pass the bar'}\n")
    print("| Check | Value | Result |\n|---|---|---|")
    for k, v, g in checks:
        print(f"| {k} | {v} | {'✔' if g else '✘'} |")
    print("\n| Context | Value |\n|---|---|")
    pay = win.mean() / -loss.mean() if len(win) and len(loss) and loss.mean() < 0 else float("nan")
    print(f"| Win rate | {p:.1%} |\n| Avg win / avg loss | {win.mean() if len(win) else 0:+.3f}% / {loss.mean() if len(loss) else 0:+.3f}% (payoff {pay:.2f}) |")
    print(f"| Longest losing streak | {sk} (chance of a streak this long by luck at this win rate: {p_sk:.0%}) |")
    print(f"| Max drawdown (simple sum) | {dd:.2f} pct-pts |")
    print(f"| Frequency | {n} trades over {by.shape[0]} days |")
    if p >= 0.75:
        print("\n⚠ Win rate 75%+ — suspect logging errors, look-ahead, or a cherry-picked log first.")
    if n < 30:
        print("\n⚠ Fewer than 30 trades — you cannot yet tell skill from luck. Keep logging.")
    print("\nA review of past results. It does not guarantee future returns.")


if __name__ == "__main__":
    main()
