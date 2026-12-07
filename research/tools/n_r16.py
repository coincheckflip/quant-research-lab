# -*- coding: utf-8 -*-
"""n_r16.py — m062~m065 (결과 보기 전 숫자 고정, 2026-10-13). 청산·비용·규칙은 n_r15 와 같음(E1/E2/E3).
m062 오전 범위 돌파 따라(BRF): 오전 범위(09:30~11:59 고−저)/시가 ≥3%, 12:00~14:25 5분봉이 처음 종가로 오전 고가 위(롱)/저가 아래(숏)로 닫히면 다음 분 시가 진입. 하루 첫 신호. (m054 BR 의 반대 방향 = 따라)
m063 무조건 기준선: 12:00·13:00·14:00 시가 롱 / 숏 (E1~E3).
m064 전일종가 대비 12:00 위치: x = 11:59 종가/전일종가−1, |x|≥4% → 12:00 시가 F 따라 / R 반대.
m065 오전 방향 연속: 최근 3거래일 연속 같은 방향(시가→11:59 종가 ±0.5% 이상) 이고 오늘도 같은 방향이면 12:00 R 반대 / F 따라.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r15 as N
import n_r2 as R2
from n_r15 import add, report
days = R2.load_days()
def am(D):
    r = D["rth"]; p = r[r.t == 719]
    return None if p.empty else float(p.close.iloc[0]) / float(r.open.iloc[0]) - 1
# m062
R = []
for D in days:
    rth = D["rth"]; m = rth[rth.t < 720]
    if m.empty: continue
    hh, ll = m.high.max(), m.low.min(); o = float(m.open.iloc[0])
    if (hh - ll) / o < .03: continue
    for k in range(720, 870, 5):
        g = rth[(rth.t >= k) & (rth.t < k + 5)]
        if len(g) < 5: continue
        c = float(g.close.iloc[-1]); s = 1 if c > hh else (-1 if c < ll else 0)
        if s: add(R, D, s, k + 5); break
report("m062 BRF", R)
# m063
for T in (720, 780, 840):
    for s in (1, -1):
        R = []
        for D in days: add(R, D, s, T)
        report(f"m063 {T//60}:00 {'롱' if s>0 else '숏'}", R)
# m064
RR = {"F": [], "R": []}
for D in days:
    p = D["rth"][D["rth"].t == 719]
    if p.empty: continue
    x = float(p.close.iloc[0]) / D["pc"] - 1
    if abs(x) < .04: continue
    sg = int(np.sign(x)); add(RR["F"], D, sg, 720); add(RR["R"], D, -sg, 720)
for m in RR: report(f"m064 {m}", RR[m])
# m065
RR = {"F": [], "R": []}; hist = []
for D in days:
    a = am(D)
    if a is None: continue
    sg = int(np.sign(a)) if abs(a) >= .005 else 0
    if sg and len(hist) >= 3 and all(h == sg for h in hist[-3:]):
        add(RR["F"], D, sg, 720); add(RR["R"], D, -sg, 720)
    hist.append(sg)
for m in RR: report(f"m065 {m}", RR[m])
