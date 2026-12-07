# -*- coding: utf-8 -*-
"""n_forward2.py — 2026-10-13 고정한 전진 시험 대상 X1~X4 를 새 날짜(2026-09-23~)에서만 채점. 규칙 숫자는 각 n_r15/n_r16/n_r21 머리말 그대로, 청산 E2(익절1.5%·손절2%·15:55). 앞·뒤는 참고.
X1=m072 PD-R(전일 고저 돌파 반대) · X2=m064 R(전일종가 대비 12시 ±4% 반대) · X3=m059 G(갭 메움) · X4=m058 pr F(전일 ±3% 따라).
15거래일 이상 새 날짜가 쌓이고 각 20회 이상일 때만 판정(지금은 표본 부족이라 '판정 불가').
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import trade
EX = "E2"; days = R2.load_days(); out = {k: [] for k in ("X1", "X2", "X3", "X4")}
close = {D["d"]: float(D["rth"].close.iloc[-1]) for D in days}; order = [D["d"] for D in days]
def put(k, D, s, te):
    r = trade(D["rth"], te, s, EX)
    if r is not None: out[k].append((D["d"], s, r))
prev = None
for i, D in enumerate(days):
    r = D["rth"]
    if prev is not None:                                    # X1
        for k in range(720, 870, 5):
            g = r[(r.t >= k) & (r.t < k + 5)]
            if len(g) < 5: continue
            c = float(g.close.iloc[-1]); s = 1 if c > prev[0] else (-1 if c < prev[1] else 0)
            if s: put("X1", D, -s, k + 5); break
    prev = (float(r.high.max()), float(r.low.min()))
    p = r[r.t == 719]
    if not p.empty:
        x = float(p.close.iloc[0]) / D["pc"] - 1
        if abs(x) >= .04: put("X2", D, -int(np.sign(x)), 720)       # X2
        gap = float(r.open.iloc[0]) / D["pc"] - 1
        if abs(gap) >= .015 and np.sign(x) == np.sign(gap) and abs(x) >= .01: put("X3", D, -int(np.sign(gap)), 720)   # X3
    if i >= 2:                                              # X4
        pr = close[order[i-1]] / close[order[i-2]] - 1
        if abs(pr) >= .03: put("X4", D, int(np.sign(pr)), 720)
for k, v in out.items():
    new = [t for t in v if t[0] >= R2.date(2026, 9, 23)] if hasattr(R2, "date") else [t for t in v if str(t[0]) >= "2026-09-23"]
    old = [t[2] for t in v if str(t[0]) < "2026-09-23"]
    rs = [t[2] for t in new]
    print(f"{k}: 새 {len(rs)}회 평균 {np.mean(rs)*100 if rs else 0:+.2f}% · (참고) 이전 {len(old)}회 평균 {np.mean(old)*100:+.2f}%")
    for d, s, r in new: print(f"    {d} {'롱' if s>0 else '숏'} {r*100:+.2f}%")
