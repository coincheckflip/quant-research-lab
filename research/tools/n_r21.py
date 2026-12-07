# -*- coding: utf-8 -*-
"""n_r21.py — m072 전일 고저 돌파 / m073 범위 소진률 (결과 보기 전 숫자 고정 2026-10-13). 청산·비용 = n_r15.
m072: 12:00~14:25 5분봉 종가가 전일 고가 위(롱)/전일 저가 아래(숏)로 처음 닫히면 다음 분 시가. PD-F=그 방향 / PD-R=반대. 하루 첫 신호.
m073: used = 오늘 09:30~11:59 범위(고−저)/시가 ÷ 직전 20거래일 일중 범위(고−저)/시가 평균(오늘 제외, 10일 미만 쉼). used≥0.9 → '소진' 12:00 시가에서 오전 방향(09:30→11:59)의 U-R 반대 / U-F 따라. used≤0.4 → '여유' L-F 따라 / L-R 반대 (오전 |방향| ≥0.5% 인 날만).
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import add, report
days = R2.load_days(); R = {"PD-F": [], "PD-R": []}; U = {k: [] for k in ("U-F", "U-R", "L-F", "L-R")}; rngs = []
prev = None
for i, D in enumerate(days):
    r = D["rth"]
    if prev is not None:
        ph, pl = prev
        for k in range(720, 870, 5):
            g = r[(r.t >= k) & (r.t < k + 5)]
            if len(g) < 5: continue
            c = float(g.close.iloc[-1]); s = 1 if c > ph else (-1 if c < pl else 0)
            if s: add(R["PD-F"], D, s, k + 5); add(R["PD-R"], D, -s, k + 5); break
    rg = (r.high.max() - r.low.min()) / float(r.open.iloc[0]); h = rngs[-20:]
    m = r[r.t < 720]
    if len(h) >= 10 and (r.t == 720).any():
        used = ((m.high.max() - m.low.min()) / float(m.open.iloc[0])) / np.mean(h)
        am = float(m.close.iloc[-1]) / float(m.open.iloc[0]) - 1
        if abs(am) >= .005:
            sg = int(np.sign(am))
            if used >= .9: add(U["U-F"], D, sg, 720); add(U["U-R"], D, -sg, 720)
            if used <= .4: add(U["L-F"], D, sg, 720); add(U["L-R"], D, -sg, 720)
    rngs.append(rg); prev = (float(r.high.max()), float(r.low.min()))
for d_ in (R, U):
    for k in d_: report(k, d_[k])
