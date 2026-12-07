# -*- coding: utf-8 -*-
"""n_r29.py — m091 n_r28 의 A-R E1·B-R E1 우연 기준선 (숫자 결과 보기 전 고정 2026-10-13).
같은 기간(앞/뒤)·같은 매매 수·같은 롱/숏 개수를 '아무 날 12:00' 에서 무작위로 뽑아 E1 평균을 구함, 2000회. 실제 평균이 그 분포의 몇 % 위인지(p). 규칙 아님(진단).
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
import n_r15 as R15
days = R2.load_days(); order = [D["d"] for D in days]
pm = {}
for D in days:
    r = D["rth"]; a = r[r.t == 719]; b = r[r.t == 959]
    pm[D["d"]] = float(b.close.iloc[0]) / float(a.close.iloc[0]) - 1 if (not a.empty and not b.empty) else None
per = lambda d: "앞" if str(d) <= "2025-09-30" else ("뒤" if str(d) <= "2026-09-22" else "새")
rs = {}
for i, D in enumerate(days):
    for s in (1, -1):
        v = R15.trade(D["rth"], 720, s, "E1")
        if v is not None: rs[(i, s)] = v
rng = np.random.default_rng(11)
for nm, th in (("A", .02), ("B", .03)):
    act = {"앞": [], "뒤": []}
    for i, D in enumerate(days):
        if i == 0: continue
        q = pm[order[i-1]]
        if q is None or abs(q) < th: continue
        s = -int(np.sign(q)); v = rs.get((i, s))
        if v is not None and per(D["d"]) in act: act[per(D["d"])].append((s, v))
    for p in ("앞", "뒤"):
        nL = sum(1 for s, v in act[p] if s > 0); nS = len(act[p]) - nL
        idx = [i for i, D in enumerate(days) if per(D["d"]) == p and (i, 1) in rs]
        m = np.mean([v for s, v in act[p]])
        sim = []
        for _ in range(2000):
            L = rng.choice(idx, nL); S = rng.choice(idx, nS)
            sim.append(np.mean([rs[(i, 1)] for i in L] + [rs[(i, -1)] for i in S]))
        sim = np.array(sim)
        print(f"{nm}-R E1 {p}: {len(act[p])}회 실제 {m*100:+.2f}% | 무작위 평균 {sim.mean()*100:+.2f}% 95선 {np.percentile(sim,95)*100:+.2f}% | 실제보다 높은 비율 {np.mean(sim>=m):.3f}")
