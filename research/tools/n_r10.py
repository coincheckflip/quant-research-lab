# -*- coding: utf-8 -*-
"""n_r10.py — m046 atr_hi 필터 앞·뒤 / m047 큰 갭·큰 이동 날의 10:00 이후 표류(서술). 2026-10-13.
[고정] m046: 아룬 A0·칼만 KF_X_F·② PB2 를 atr_hi=True 날만 (기존 거래표, n_r4 와 같은 정의) 앞·뒤 따로 — 규칙 새로 만들지 않고 분해만.
m047: pc=전일 정규장 종가, D2 날 = 09:59 봉 종가가 pc 대비 |x|≥5% (n_r2 정의). s = sign(x). 구간 수익률(종가→종가, 비용 없음) × s:
  A = 09:59→15:55, B = 09:59→12:00, C = 12:00→15:55.  양수 = 그 방향 이어짐, 음수 = 되돌림. 앞·뒤·새 평균·중앙값·n. 비교로 모든 날의 구간 수익률 평균(방향 무관 = 롱 편향) 도.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import n_r5 as R5, n_r2 as R2

S = R5.load_full("SOXL")
rows = []
for d, D in S.items():
    rth, pc = D["rth"], D["pc"]
    def cl(t):
        r = rth[rth.t == t]
        return float(r.close.iloc[0]) if len(r) else np.nan
    c0959, c1159, c1555 = cl(599), cl(719), cl(955)
    x = c0959 / pc - 1
    rows.append(dict(d=d, per=R2.per(d), x=x, A=c1555 / c0959 - 1, B=c1159 / c0959 - 1, C=c1555 / c1159 - 1))
df = pd.DataFrame(rows).dropna()
print("전체 날 평균 A/B/C %", (df[["A", "B", "C"]].mean() * 100).round(2).to_dict())
for th in (.05, .08):
    for sign in ("하락(x<0)", "상승(x>0)", "둘 다"):
        q = df[(df.x.abs() >= th)]
        q = q[q.x < 0] if sign.startswith("하락") else (q[q.x > 0] if sign.startswith("상승") else q)
        out = []
        for p in ("앞", "뒤", "새"):
            z = q[q.per == p]
            if not len(z):
                out.append(f"{p} 0일"); continue
            s = np.sign(z.x)
            a, b, c = (z.A * s).mean() * 100, (z.B * s).mean() * 100, (z.C * s).mean() * 100
            out.append(f"{p} {len(z)}일 이어짐 A {a:+.2f} B {b:+.2f} C {c:+.2f} (A 중앙 {(z.A * s).median() * 100:+.2f})")
        print(f"|x|≥{th:.0%} {sign}:", " | ".join(out))
