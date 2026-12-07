# -*- coding: utf-8 -*-
"""n_r24.py — m077 변동 국면별 무조건 기준선 (정보). tr = 직전 5거래일(오늘 제외) 일중 범위(고−저)/시가 평균. 구간 <6% / 6~9% / ≥9% (고정). 12:00 시가 롱·숏, E2(익절1.5%·손절2%)·E1·E3, 앞·뒤·새."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import add, report
days = R2.load_days(); rg = []; R = {}
for D in days:
    r = D["rth"]; h = rg[-5:]
    if len(h) == 5 and (r.t == 720).any():
        tr = np.mean(h); b = "<6" if tr < .06 else ("6-9" if tr < .09 else ">=9")
        for s in (1, -1): add(R.setdefault((b, s), []), D, s, 720)
    rg.append((r.high.max() - r.low.min()) / float(r.open.iloc[0]))
for (b, s), v in sorted(R.items()): report(f"m077 tr{b} {'롱' if s>0 else '숏'}", v)
