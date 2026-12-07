# -*- coding: utf-8 -*-
"""d_d3var.py — D3 변형 3개(새 이름, 숫자는 결과 보기 전 이 줄에 고정, 2026-10-13): D3b = 200일선 조건 없음(하락장 포함) / D3c = RSI(2) < 5 / D3d = 청산 종가>10일선. 나머지는 D3 와 같음(비용 0.2%, 종가 체결). 구간·3배 합성은 d_full.py 와 같음."""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
with contextlib.redirect_stdout(io.StringIO()):
    import d_full as F
def d3(name, k, th=10, use200=True, ex=5):
    df = F.load(name); c = df.Close; dr = F.lev_daily(df, k); idx = df.index
    sma200 = c.rolling(200).mean(); smax = c.rolling(ex).mean()
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=.5, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    rows = []; t = 201
    while t < len(idx) - 1:
        if rsi.iloc[t] < th and (not use200 or c.iloc[t] > sma200.iloc[t]):
            j = t + 1
            while j < len(idx) - 1 and not (c.iloc[j] > smax.iloc[j]): j += 1
            rows.append((idx[t], idx[j], float(np.prod(1 + dr.iloc[t + 1:j + 1].values) - 1) - F.COST)); t = j + 1
        else: t += 1
    return pd.DataFrame(rows, columns=["entry", "exit", "ret"])
for name, k, lab in (("QQQ", 1, "QQQ 1배"), ("SPY", 1, "SPY 1배"), ("SOXX", 3, "SOXX×3"), ("SPY", 3, "SPY×3")):
    for vn, kw in (("D3 원본", {}), ("D3b 200일선 없음", dict(use200=False)), ("D3c RSI2<5", dict(th=5)), ("D3d 청산 10일선", dict(ex=10))):
        x = d3(name, k, **kw); r = x.ret.values; eq = np.cumprod(1 + np.maximum(-1, r)); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
        print(f"{lab} {vn}: {F.pstat(x)} || 전체 {len(r)}회 평균 {r.mean()*100:+.2f}% 최악 {r.min()*100:+.1f}% 낙폭 {((eq/pk-1).min())*100:.0f}%")
