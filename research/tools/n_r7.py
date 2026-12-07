# -*- coding: utf-8 -*-
"""n_r7.py — m044 PM2 계좌 환산 + 변형 PM3·PM4 (이름 새로, 숫자는 결과 보기 전에 여기 고정). 2026-10-13.
PM2(기본) = 프리마켓 T 직전 종가가 전일 정규장 종가 대비 ≥3% 움직였으면 T 시가에 반대 방향 · X2(익절3%·손절3%·15:55), T=06:00(PM2a)·07:30(PM2b) ET.
PM3 = PM2 에서 문턱만 ≥2% (T 같음).   PM4 = PM2 에서 T 만 05:00(300)·08:00(480) ET (문턱 3%).
비용 0.08% (슬리피지 +0.1%/편도 가정 행도 같이). 4배 레버리지 복리: 거래마다 계좌 ×(1 + 4·수익률), 시작 1,500만·2,200만, 손절 3%×4 = −12%/회.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import n_r5 as R5, n_r2 as R2

S = R5.load_full("SOXL")


def tr(T, th, extra=0.0):
    out = []
    for d, D in S.items():
        day, pc = D["day"], D["pc"]
        p = day[day.t == T - 1]
        if p.empty:
            continue
        x = float(p.close.iloc[0]) / pc - 1
        if abs(x) < th:
            continue
        r = R5.sim(day, T, -int(np.sign(x)), .03, .03, 955)
        if r is not None:
            out.append((d, -int(np.sign(x)), r - extra, x))
    return out


def acct(v, start):
    eq = pk = start; dd = 0.0
    for d, s, r, x in v:
        eq *= max(0.0, 1 + 4 * r); pk = max(pk, eq); dd = min(dd, eq / pk - 1)
    return eq, dd


for nm, T, th in (("PM2a 06:00 3%", 360, .03), ("PM2b 07:30 3%", 450, .03), ("PM3a 06:00 2%", 360, .02), ("PM3b 07:30 2%", 450, .02), ("PM4a 05:00 3%", 300, .03), ("PM4b 08:00 3%", 480, .03)):
    for ex in (0.0, 0.002):
        v = tr(T, th, ex)
        cells = [f"{p} {R2.fmt([r for d, s, r, x in v if R2.per(d) == p])}" for p in ("앞", "뒤", "새")]
        nweeks = len(S) / 5
        v2 = [t for t in v if t[0] <= date(2026, 9, 22)]
        e1, d1 = acct(v2, 15e6); e2, d2 = acct(v2, 22e6)
        print(f"{nm}{' 슬립+0.2%' if ex else ''} | " + " | ".join(cells) + f" | 주당 {len(v) / nweeks:.1f} 롱{sum(1 for t in v if t[1] > 0)}/숏{sum(1 for t in v if t[1] < 0)} | 4배 1500만→{e1 / 1e4:,.0f}만(낙폭{d1:+.0%}) 2200만→{e2 / 1e4:,.0f}만")
v = tr(360, .03)
print("새 날짜 06:00 PM2a 매매:", [(str(d), s, round(r * 100, 2), round(x * 100, 1)) for d, s, r, x in v if d > date(2026, 9, 22)])
v = tr(450, .03)
print("새 날짜 07:30 PM2b 매매:", [(str(d), s, round(r * 100, 2), round(x * 100, 1)) for d, s, r, x in v if d > date(2026, 9, 22)])
