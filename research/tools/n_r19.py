# -*- coding: utf-8 -*-
"""n_r19.py — m069/m070 국면 전환 규칙 (m068 에서 아이디어, 결과 보기 전 숫자 고정 2026-10-13). 청산 E1~E3·비용 = n_r15.
pre = 11:00→11:59 수익률(시가→종가), post = 12:00 시가→15:55 종가. 오늘 |pre|≥0.7% 인 날만 거래.
m069(RG20): 직전 20거래일(오늘 제외) 중 |pre|≥0.7% 였던 날들의 mean(sign(pre)·post) > 0 이면 따라(pre 방향), ≤0 이면 반대. 그런 날 5개 미만이면 쉼.
m070(RG60): 같은 규칙, 직전 60거래일, 10개 미만이면 쉼. (두 가지 모두 이름만 다른 별개 시험 — 결과 보고 숫자 안 바꿈)
12:00 시가 진입.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import add, report
days = R2.load_days(); rec = []
for D in days:
    r = D["rth"]; a = r[r.t == 660]; b = r[r.t == 719]; c = r[r.t == 720]
    pre = post = None
    if not (a.empty or b.empty or c.empty):
        pre = float(b.close.iloc[0]) / float(a.open.iloc[0]) - 1; post = float(r.close.iloc[-1]) / float(c.open.iloc[0]) - 1
    rec.append((D, pre, post))
for nm, N, mn in (("RG20", 20, 5), ("RG60", 60, 10)):
    R = []
    for i, (D, pre, post) in enumerate(rec):
        if pre is None or abs(pre) < .007: continue
        h = [np.sign(p) * q for (_, p, q) in rec[max(0, i - N):i] if p is not None and abs(p) >= .007]
        if len(h) < mn: continue
        s = int(np.sign(pre)) * (1 if np.mean(h) > 0 else -1)
        add(R, D, s, 720)
    report(f"{nm}", R)
