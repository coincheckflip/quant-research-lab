"""Example strategy (deliberately WRONG): peeks at the close 5 minutes ahead = look-ahead bias.
The most common bug behind '90% win rate' screenshots on social media."""
import numpy as np, pandas as pd
def signals(df, p):
    fut = df["close"].shift(-5) / df["close"] - 1
    hm = df["ts"].dt.strftime("%H:%M")
    ok = (hm >= "10:00") & (hm <= "15:00")
    return pd.Series(np.where(ok & (fut > 0.003), 1, np.where(ok & (fut < -0.003), -1, 0)), index=df.index)
