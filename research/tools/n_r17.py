# -*- coding: utf-8 -*-
"""n_r17.py — m066 동종 종목 선행(LL) / m067 SOXX 3배 괴리 따라잡기(CU). 결과 보기 전 숫자 고정, 2026-10-13. 청산 E1~E3·비용·하루 첫 신호 = n_r15.
신호 시각: 5분 경계 k=12:00~14:25 (k−1 분 종가까지 완성). 30분 수익률 q(sym) = close(k−1)/open(k−30)−1.
LL: peers=NVDA·AMD·AVGO·MU·TSM 평균 q_p. |q_p|≥1.0% 이고 SOXL q 가 같은 방향으로 q_p×3×0.4 보다 덜 갔을 때(= SOXL 이 SOXX 3배 환산의 40% 미만) → k 시가에 q_p 방향(LL). 대조 LLR = 반대.
CU: g = q(SOXL) − 3·q(SOXX). |g|≥0.8% → g<0(SOXL 이 덜 감)이면 롱·g>0 이면 숏 (따라잡기 CU), 대조 CUR = 반대.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2, n_r5 as R5
from n_r15 import add, report
days = R2.load_days()
S = {s: R5.load_full(s) for s in ("NVDA", "AMD", "AVGO", "MU", "TSM", "SOXX")}
def q(sym, d, k):
    D = S[sym].get(d)
    if D is None: return None
    r = D["rth"]; a = r[r.t == k - 30]; b = r[r.t == k - 1]
    if a.empty or b.empty: return None
    return float(b.close.iloc[0]) / float(a.open.iloc[0]) - 1
RR = {n: [] for n in ("LL", "LLR", "CU", "CUR")}; seen = {n: set() for n in RR}
for D in days:
    d = D["d"]; rth = D["rth"]
    for k in range(720, 870, 5):
        qs = q_ = None
        a = rth[rth.t == k - 30]; b = rth[rth.t == k - 1]
        if a.empty or b.empty: continue
        qs = float(b.close.iloc[0]) / float(a.open.iloc[0]) - 1
        ps = [q(s, d, k) for s in ("NVDA", "AMD", "AVGO", "MU", "TSM")]
        if all(p is not None for p in ps):
            qp = float(np.mean(ps)); sg = int(np.sign(qp))
            if abs(qp) >= .01 and qs * sg < qp * sg * 3 * .4 and d not in seen["LL"]:
                add(RR["LL"], D, sg, k); add(RR["LLR"], D, -sg, k); seen["LL"].add(d)
        x = q("SOXX", d, k)
        if x is not None:
            g = qs - 3 * x
            if abs(g) >= .008 and d not in seen["CU"]:
                sg = -int(np.sign(g)); add(RR["CU"], D, sg, k); add(RR["CUR"], D, -sg, k); seen["CU"].add(d)
for m in RR: report(f"m066/7 {m}", RR[m])
