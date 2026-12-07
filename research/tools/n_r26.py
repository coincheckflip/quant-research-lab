# -*- coding: utf-8 -*-
"""n_r26.py — m080 반대(R) 규칙의 '최근 성적 켜기' 필터 (결과 보기 전 숫자 고정 2026-10-13). 대상: PD-R(m072 전일 고저 돌파 반대) · X2(m064 전일종가 12시 ±4% 반대), 청산 E2.
오늘 신호일의 거래는 '직전 30개 신호일 결과(오늘 이전 날짜)의 평균 > 0' 일 때만 한다(30개 미만이면 쉼). 반대로 '≤0 일 때만' 도 대조(OFF)로 같이 본다."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import trade
days = R2.load_days(); EX = "E2"
def gen(kind):
    out = []; prev = None
    for D in days:
        r = D["rth"]; s = te = 0
        if kind == "PD":
            if prev is not None:
                for k in range(720, 870, 5):
                    g = r[(r.t >= k) & (r.t < k + 5)]
                    if len(g) < 5: continue
                    c = float(g.close.iloc[-1]); z = 1 if c > prev[0] else (-1 if c < prev[1] else 0)
                    if z: s, te = -z, k + 5; break
            prev = (float(r.high.max()), float(r.low.min()))
        else:
            p = r[r.t == 719]
            if not p.empty:
                x = float(p.close.iloc[0]) / D["pc"] - 1
                if abs(x) >= .04: s, te = -int(np.sign(x)), 720
        if s:
            v = trade(r, te, s, EX)
            if v is not None: out.append((D["d"], v))
    return out
for kind in ("PD", "X2"):
    tr = gen(kind); on, off = [], []
    for i, (d, v) in enumerate(tr):
        if i < 30: continue
        (on if np.mean([x for _, x in tr[i-30:i]]) > 0 else off).append((d, v))
    for nm, L in (("ON", on), ("OFF", off)):
        f = lambda a, b: [v for d, v in L if a <= str(d) <= b]
        for lab, (a, b) in (("앞", ("0", "2025-09-30")), ("뒤", ("2025-10-01", "2026-09-22")), ("새", ("2026-09-23", "9"))):
            x = f(a, b); print(f"{kind} {nm} {lab}: {len(x)}회 평균 {np.mean(x)*100 if x else 0:+.2f}%", end=" | ")
        print()
