from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DAILY = pd.read_csv(ROOT / 'hold_daily.csv')
RNG = np.random.default_rng(20261017)
N_BOOT = 20000
BLOCK = 5
rows = []
for (model, kind), g in DAILY.groupby(['model', 'kind']):
    x = g.sort_values('date')['sum_R'].to_numpy(dtype=float)
    n = len(x)
    if n == 0:
        continue
    # Circular moving-block bootstrap preserves short adjacent-session dependence.
    n_blocks = int(np.ceil(n / BLOCK))
    means = np.empty(N_BOOT)
    totals = np.empty(N_BOOT)
    for i in range(N_BOOT):
        starts = RNG.integers(0, n, size=n_blocks)
        idx = np.concatenate([(s + np.arange(BLOCK)) % n for s in starts])[:n]
        sample = x[idx]
        means[i] = sample.mean()
        totals[i] = sample.sum()
    rows.append({
        'model': model, 'kind': kind, 'sessions': n,
        'mean_R_per_session': x.mean(), 'median_R_per_session': np.median(x),
        'total_R': x.sum(), 'positive_sessions': int((x > 0).sum()),
        'positive_session_fraction': float((x > 0).mean()),
        'worst_session_R': float(x.min()), 'best_session_R': float(x.max()),
        'mean_R_95ci_low': float(np.quantile(means, .025)),
        'mean_R_95ci_high': float(np.quantile(means, .975)),
        'bootstrap_P_total_positive': float((totals > 0).mean()),
        'bootstrap_P_mean_positive': float((means > 0).mean()),
        'bootstrap_reps': N_BOOT, 'block_sessions': BLOCK,
    })
out = pd.DataFrame(rows)
out.to_csv(ROOT / 'hold_daily_block_bootstrap.csv', index=False)
print(out.to_string(index=False))
