# -*- coding: utf-8 -*-
"""n_r23.py — m075 오전 큰 하락/상승 뒤 12:00 (m074 목록에서 착안한 사후 규칙 → '사후 착시 위험: 높음'). 숫자 고정: am = 09:30 시가→11:59 종가. DN: am≤−4% → 12:00 롱. UP: am≥+4% → 12:00 숏(UPR) / 롱(UPF). 청산 E1~E3·비용 = n_r15."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import add, report
R = {"DN-롱": [], "UP-숏": [], "UP-롱": []}
for D in R2.load_days():
    r = D["rth"]; m = r[r.t < 720]
    if m.empty or not (r.t == 720).any(): continue
    am = float(m.close.iloc[-1]) / float(m.open.iloc[0]) - 1
    if am <= -.04: add(R["DN-롱"], D, 1, 720)
    if am >= .04: add(R["UP-숏"], D, -1, 720); add(R["UP-롱"], D, 1, 720)
for k in R: report(k, R[k])
