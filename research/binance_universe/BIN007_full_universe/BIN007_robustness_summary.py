"""Daily-bootstrap and drawdown summary for predeclared BIN007 candidates."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
trades = pd.read_csv(ROOT / "BIN007_trades.csv")
focus = {("SNDKUSDT", "open_trail"), ("SNDKUSDT", "fixed_2r"),
         ("MUUSDT", "fixed_2r"), ("MUUSDT", "open_trail")}
rng = np.random.default_rng(8026)
rows = []
for (symbol, period, mode), g in trades.groupby(["symbol", "period", "mode"], sort=True):
    if (symbol, mode) not in focus:
        continue
    g = g.sort_values("date_et")
    x = g.net_cost020_pct.to_numpy(float)
    boot = np.mean(x[rng.integers(0, len(x), size=(20000, len(x)))], axis=1)
    eq = np.r_[0.0, np.cumsum(x)]
    dd = eq[1:] - np.maximum.accumulate(eq)[1:]
    streak = best = 0
    for value in x:
        streak = streak + 1 if value < 0 else 0
        best = max(best, streak)
    rows.append({"symbol": symbol, "period": period, "mode": mode, "n": len(x),
                 "mean_net020_pct": float(x.mean()),
                 "daily_bootstrap_95_low": float(np.quantile(boot, .025)),
                 "daily_bootstrap_95_high": float(np.quantile(boot, .975)),
                 "max_peak_to_trough_sum_pct": float(dd.min()),
                 "max_consecutive_losses": best})
out = pd.DataFrame(rows)
out.to_csv(ROOT / "BIN007_candidate_robustness.csv", index=False, float_format="%.6f")
print(out.to_string(index=False))
