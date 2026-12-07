# -*- coding: utf-8 -*-
"""n_r20.py — m071 오전 거래량 비율 × 오전 방향 (결과 보기 전 숫자 고정 2026-10-13). 청산·비용 = n_r15, 12:00 시가 진입.
vr = 오늘 09:30~11:59 거래량 합 / 직전 20거래일 같은 구간 평균(오늘 제외, 10일 미만이면 쉼). am = 09:30 시가→11:59 종가 수익률.
VH: vr≥1.5 & |am|≥1.0% → F 따라 / R 반대.  VL: vr≤0.7 & |am|≥1.0% → F / R.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
from n_r15 import add, report
days = R2.load_days(); vol = []; res = {k: [] for k in ("VH-F", "VH-R", "VL-F", "VL-R")}
for i, D in enumerate(days):
    r = D["rth"]; m = r[r.t < 720]; v = float(m.volume.sum()); vol.append(v)
    h = vol[max(0, i - 20):i]
    if len(h) < 10 or (r.t == 720).sum() == 0: continue
    vr = v / np.mean(h); am = float(m.close.iloc[-1]) / float(m.open.iloc[0]) - 1
    if abs(am) < .01: continue
    sg = int(np.sign(am))
    if vr >= 1.5: add(res["VH-F"], D, sg, 720); add(res["VH-R"], D, -sg, 720)
    if vr <= .7: add(res["VL-F"], D, sg, 720); add(res["VL-R"], D, -sg, 720)
for k in res: report(k, res[k])
