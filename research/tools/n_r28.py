# -*- coding: utf-8 -*-
"""n_r28.py — m090 전일 오후(12:00→종가) 방향 따라(F)/반대(R) 12:00 진입 (숫자 결과 보기 전 고정 2026-10-13).
전일 오후 수익률 q = 전일 15:59 종가 / 전일 11:59 종가 − 1. |q| ≥ 2.0% (A) 또는 ≥ 3.0% (B) 이면 오늘 12:00 시가에 q 방향 따라(F)/반대(R). 청산 E1~E3(n_r15 그대로). 하루 1번.
m051(전일 15:30~ ±1.5%) 과 다른 점: 전일 12:00~종가 전체. 새 이름 계열 1번(A·B 는 같은 계열 안 문턱 2개).
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
import n_r15 as R15
days = R2.load_days()
pm = {}
for D in days:
    r = D["rth"]; a = r[r.t == 719]; b = r[r.t == 959]
    pm[D["d"]] = float(b.close.iloc[0]) / float(a.close.iloc[0]) - 1 if (not a.empty and not b.empty) else None
order = [D["d"] for D in days]
for nm, th in (("A", .02), ("B", .03)):
    for kind, sg in (("F", 1), ("R", -1)):
        res = []
        for i, D in enumerate(days):
            if i == 0: continue
            q = pm[order[i-1]]
            if q is None or abs(q) < th: continue
            R15.add(res, D, sg * int(np.sign(q)), 720)
        R15.report(f"{nm}-{kind}", res)
