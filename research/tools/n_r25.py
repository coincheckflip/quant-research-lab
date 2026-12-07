# -*- coding: utf-8 -*-
"""n_r25.py — m078 1분봉 급등락 반대 / m079 5분봉 RSI 극단 반대. 결과 보기 전 숫자 고정 2026-10-13. 청산·비용 = n_r15, 12:00~14:25, 하루 첫 신호.
m078: 1분봉 |종가/시가−1| ≥ 1.0% 인 봉 완성 뒤 다음 분 시가에 RV 반대 / FW 같은 방향.
m079: 5분봉(09:30~ 부터 이어진 종가열) RSI(14, Wilder) ≤20 → 롱 / ≥80 → 숏 (RS), 반대 방향 대조(RSF). 봉 완성 뒤 다음 분 시가.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import add, report
days = R2.load_days(); A = {"RV": [], "FW": []}; B = {"RS": [], "RSF": []}
for D in days:
    r = D["rth"]; done = False
    big = r[(r.t >= 720) & (r.t <= 864) & (abs(r.close / r.open - 1) >= .01)]
    if not big.empty:
        b = big.iloc[0]; s = 1 if b.close > b.open else -1
        add(A["RV"], D, -s, int(b.t) + 1); add(A["FW"], D, s, int(b.t) + 1)
    c5 = []; ts = []
    for k in range(570, 960, 5):
        g = r[(r.t >= k) & (r.t < k + 5)]
        if len(g) < 5: continue
        c5.append(float(g.close.iloc[-1])); ts.append(k + 5)
    c = np.array(c5)
    if len(c) < 20: continue
    d = np.diff(c); up = np.where(d > 0, d, 0.); dn = np.where(d < 0, -d, 0.)
    au = up[:14].mean(); ad = dn[:14].mean(); rsi = {}
    for i in range(14, len(d)):
        au = (au * 13 + up[i]) / 14; ad = (ad * 13 + dn[i]) / 14
        rsi[ts[i + 1]] = 100 - 100 / (1 + au / ad) if ad > 0 else 100
    for te, v in sorted(rsi.items()):
        if 720 <= te <= 870 and (v <= 20 or v >= 80):
            s = 1 if v <= 20 else -1
            add(B["RS"], D, s, te); add(B["RSF"], D, -s, te); break
for d_ in (A, B):
    for k in d_: report(k, d_[k])
