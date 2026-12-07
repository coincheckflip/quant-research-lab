"""Random-walk 1-minute bars (a fake market with NO edge). Use it to check that the engine reports 'no edge' when there is none.
Writes fake_1m.csv in the current folder."""
import numpy as np, pandas as pd
rng = np.random.default_rng(7)
days = pd.bdate_range("2021-01-04", "2022-06-30")
rows = []
for sym, p0, vol in [("AAA", 50, 0.0012), ("BBB", 120, 0.0009), ("CCC", 20, 0.0018)]:
    p = p0
    for d in days:
        p *= np.exp(rng.normal(0, vol * 6))          # overnight gap
        ts = pd.date_range(f"{d.date()} 09:30", periods=390, freq="1min")
        r = rng.normal(0, vol, 390)
        c = p * np.exp(np.cumsum(r)); o = np.r_[p, c[:-1]]
        w = np.abs(rng.normal(0, vol / 2, 390)) * c
        rows.append(pd.DataFrame(dict(ts=ts, symbol=sym, open=o, high=np.maximum(o, c) + w,
                                      low=np.minimum(o, c) - w, close=c, volume=rng.integers(1e3, 1e4, 390))))
        p = c[-1]
pd.concat(rows).to_csv("fake_1m.csv", index=False)
print("ok")
