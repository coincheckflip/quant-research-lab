# -*- coding: utf-8 -*-
"""n_r27.py — m089 반대(R) 규칙 X1(PD-R)·X2·X3 를 '직전 5일 평균 일중 범위(고저/전일종가)' 국면별로 (숫자 결과 보기 전 고정 2026-10-13).
가설: 새 날짜(2026-09-23~)의 반대(R) 계열 양수는 변동 큰 국면 착시. 국면 = 직전 5거래일(오늘 제외) 평균 (고-저)/전일종가: 낮음 <6% / 중간 6~9% / 높음 ≥9% (m077 과 같은 문턱).
규칙 숫자·청산 E2 는 n_forward2.py 그대로. 기간: 앞 ~2025-09-30 / 뒤 2025-10-01~2026-09-22 / 새 2026-09-23~. 판정 아님(진단): 어느 국면에서도 앞·뒤 동시 양수·각 20회 이상이면 '국면 의존 후보'로 적는다.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import trade
EX = "E2"; days = R2.load_days()
rng = []
for D in days:
    r = D["rth"]; rng.append((float(r.high.max()) - float(r.low.min())) / D["pc"])
out = {k: [] for k in ("X1", "X2", "X3")}; prev = None
for i, D in enumerate(days):
    r = D["rth"]
    reg = np.mean(rng[i-5:i]) if i >= 5 else None
    def put(k, s, te):
        if reg is None: return
        v = trade(r, te, s, EX)
        if v is not None: out[k].append((str(D["d"]), reg, v))
    if prev is not None:
        for k in range(720, 870, 5):
            g = r[(r.t >= k) & (r.t < k + 5)]
            if len(g) < 5: continue
            c = float(g.close.iloc[-1]); s = 1 if c > prev[0] else (-1 if c < prev[1] else 0)
            if s: put("X1", -s, k + 5); break
    prev = (float(r.high.max()), float(r.low.min()))
    p = r[r.t == 719]
    if not p.empty:
        x = float(p.close.iloc[0]) / D["pc"] - 1
        if abs(x) >= .04: put("X2", -int(np.sign(x)), 720)
        gap = float(r.open.iloc[0]) / D["pc"] - 1
        if abs(gap) >= .015 and np.sign(x) == np.sign(gap) and abs(x) >= .01: put("X3", -int(np.sign(gap)), 720)
per = lambda d: "앞" if d <= "2025-09-30" else ("뒤" if d <= "2026-09-22" else "새")
for k, v in out.items():
    print("==", k, "전체", len(v), "회")
    for lo, hi, nm in ((0, .06, "낮음<6%"), (.06, .09, "중간6~9%"), (.09, 9, "높음≥9%")):
        row = []
        for p in ("앞", "뒤", "새"):
            x = [t[2] for t in v if lo <= t[1] < hi and per(t[0]) == p]
            row.append(f"{p} {len(x)}회 {np.mean(x)*100:+.2f}%" if x else f"{p} 0회")
        print(f"  {nm}: " + " | ".join(row))
