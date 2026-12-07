# -*- coding: utf-8 -*-
"""n_r11.py — m048 프리마켓 과열 되돌림 '시간 청산' 판 (오염 구간 회피). 2026-10-13.
[고정] x = T 직전 종가/전일 정규장 종가−1, |x|≥3% → T 시가에 x 반대(PM2 와 같은 신호). 청산 = 09:25 ET 봉(t=564)의 종가에 시간 청산(익절·손절 없음 → 고가·저가 안 씀).
T=06:00 (07:55~08:10 오염 구간 거쳐서 감) / T=08:15(495, 오염 구간 뒤) 두 가지, 08:15 는 x 도 08:14 종가 기준. 비용 0.08%.
참고로 같은 신호를 RTH 안에서 청산(09:25→15:55 종가)도 본다. 롱/숏 분해.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r5 as R5, n_r2 as R2

S = R5.load_full("SOXL")
for T in (360, 495):
    v, w = [], []
    for d, D in S.items():
        day, pc = D["day"], D["pc"]
        p = day[day.t == T - 1]; a = day[day.t == T]; b = day[day.t == 564]; e2 = day[day.t == 955]
        if p.empty or a.empty or b.empty:
            continue
        x = float(p.close.iloc[0]) / pc - 1
        if abs(x) < .03:
            continue
        s = -int(np.sign(x))
        r = s * (float(b.close.iloc[0]) / float(a.open.iloc[0]) - 1) - R2.COST
        v.append((d, s, r))
        if len(e2):
            w.append((d, s, s * (float(e2.close.iloc[0]) / float(b.close.iloc[0]) - 1) - R2.COST))
    print(f"T={T} 09:25 청산:", " | ".join(f"{p} {R2.fmt([r for d, s, r in v if R2.per(d) == p])}" for p in ("앞", "뒤", "새")))
    print(f"   롱:", " | ".join(f"{p} {R2.fmt([r for d, s, r in v if R2.per(d) == p and s > 0])}" for p in ("앞", "뒤")), "숏:", " | ".join(f"{p} {R2.fmt([r for d, s, r in v if R2.per(d) == p and s < 0])}" for p in ("앞", "뒤")))
    print(f"   09:25→15:55 (같은 방향 유지):", " | ".join(f"{p} {R2.fmt([r for d, s, r in w if R2.per(d) == p])}" for p in ("앞", "뒤", "새")))
