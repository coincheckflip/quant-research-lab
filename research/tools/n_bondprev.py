# -*- coding: utf-8 -*-
"""n_bondprev.py (m027) — 채권 신호의 '전일' 판(새 이름 N-B4, 숫자 결과 보기 전 고정 2026-10-12).
BondZ_prev = (전일 IEF 정규장 시가→종가 /0.10% + 전일 TLT /0.15%)/2 (둘 다 있는 날), |Z|≥1 이면 부호 반대로 SOXL(채권 오르면 숏, 내리면 롱 = N-B1 과 같은 부호 관례).
진입 12:00·13:30 ET 다음 분 시가. 청산 (TP,SL)=(1,1.5)(2,2)(2,3) 15:55, 비용 0.08%. 무작위 기준선 5회. 판정 = 앞·뒤 둘 다>0 · 각 20회+ · 기준선 최고 위.
비교용: 같은 날 당일 오전 BondZ(N-B1 식, 09:30→진입)도 함께 찍어 겹침 확인."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import own_lab as L0, n_late as NL
ROOT = L0.ROOT; days = L0.load()
def dayret(n):
    u = pd.read_csv(ROOT / f"toss_data/soxl_lab/{n}_1m.csv", usecols=["ts_utc", "open", "close"])
    st = pd.to_datetime(u.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    u["d"] = st.dt.date; u["m"] = st.dt.hour * 60 + st.dt.minute - 570; u = u[(u.m >= 0) & (u.m < 390)]
    full = {}; am = {}
    for d, g in u.groupby("d"):
        if len(g) < 300: continue
        full[d] = g.close.iloc[-1] / g.open.iloc[0] - 1
    return full, u
fI, uI = dayret("IEF"); fT, uT = dayret("TLT")
dts = [x["d"] for x in days]
def prevZ(i):
    for q in range(i - 1, max(i - 5, -1), -1):
        d = dts[q]
        if d in fI and d in fT: return (fI[d] / .001 + fT[d] / .0015) / 2
    return np.nan
def amZ(d, T):
    z = []
    for u, th in ((uI, .001), (uT, .0015)):
        g = u[u.d == d]
        a = g[g.m <= 5]; b = g[g.m <= T - 1]
        if len(a) == 0 or len(b) == 0: return np.nan
        z.append((b.close.iloc[-1] / a.open.iloc[0] - 1) / th)
    return np.mean(z)
PZ = np.array([prevZ(i) for i in range(len(days))])
EX = [(.01, .015), (.02, .02), (.02, .03)]
def ev(T, mode, tp, sl, g=None, both=False):
    rs, ds = [], []
    for i, x in enumerate(days):
        z = PZ[i]
        if not np.isfinite(z) or abs(z) < 1: continue
        j = int(np.searchsorted(x["m"], T))
        if j >= len(x["m"]) or x["m"][j] > T + 3: continue
        s = -1 if z > 0 else 1                # 채권 오르면 숏
        if g is not None: s = int(g.choice([-1, 1]))
        elif mode == "R": s = -s
        rs.append(NL.sim(x, j, s, tp, sl)); ds.append(x["d"])
    return NL.seg(rs, ds) if len(rs) >= 40 else None
tot = []
for T in (150, 210):
    for mode in ("F", "R"):
        for tp, sl in EX:
            (a, b) = ev(T, mode, tp, sl); tot.append((T, mode, tp, sl, a, b))
            print(f"T={T} {'N-B1부호' if mode=='F' else '반대'} TP{tp*100:g}/SL{sl*100:g}: 앞 {a[0]}회 {100*a[1]:+.2f}% · 뒤 {b[0]}회 {100*b[1]:+.2f}%")
bm = []
for seed in range(5):
    g = np.random.default_rng(seed); m = -9
    for T in (150, 210):
        for tp, sl in EX:
            r = ev(T, "F", tp, sl, g)
            if r and r[0][0] >= 20 and r[1][0] >= 20: m = max(m, min(r[0][1], r[1][1]))
    bm.append(m)
print("무작위 기준선 최고:", " ".join(f"{100*b:+.2f}%" for b in bm))
