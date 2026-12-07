"""Example strategy (honest): 1-min EMA9 crosses above EMA21 -> long, below -> short. Only between 10:00 and 15:00."""
import numpy as np, pandas as pd
def signals(df, p):
    e1 = df["close"].ewm(span=p["fast"], adjust=False).mean()
    e2 = df["close"].ewm(span=p["slow"], adjust=False).mean()
    up = (e1 > e2) & (e1.shift(1) <= e2.shift(1))
    dn = (e1 < e2) & (e1.shift(1) >= e2.shift(1))
    hm = df["ts"].dt.strftime("%H:%M")
    ok = (hm >= p["start"]) & (hm <= p["end"])
    return pd.Series(np.where(up & ok, 1, np.where(dn & ok, -1, 0)), index=df.index)
