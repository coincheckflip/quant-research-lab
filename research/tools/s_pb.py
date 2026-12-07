# -*- coding: utf-8 -*-
"""s_pb.py — 트랙 S 할 일 3(a): S-PB-V = ② PB2(엔진 그대로, n_r3.m038 과 같은 틀: 시장가·BAR2 손절·TP3_120) + 거래량 급증 필터.
[결과 보기 전 고정 2026-10-13] 필터: 신호 봉 끝 직전 30분(1분봉 30개) 거래량 합 ≥ 직전 20거래일 같은 30분 구간 평균 × 2.0. 숫자 변형 없음.
own_lab_s.py 로 감싸 실행: soxx(가격 SOXX×3·거래량 SOXX) / soxxv(가격 SOXX×3·거래량 SOXL) / soxl(실제 SOXL). 필터 거래량은 그 모드의 거래량.
출력: 필터 없음(PB2) / 통과(PB2+V) / 걸러짐(PB2−V) 의 앞·뒤·새 매매 수·승률·평균·최대연패.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "engine")); sys.path.insert(0, str(Path(__file__).parent))
from engine import data as ED, parts as P  # noqa
import n_r2 as R2  # noqa
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
per = R2.per
days = ED.build(end=None, verbose=False)
vol30 = []
for D in days:
    vol30.append(D)
def v30(D, m_end):
    k = (D.m >= m_end - 30) & (D.m < m_end)
    return float(D.v[k].sum())
rows = []
for i, D in enumerate(days):
    sg = P.ENTRIES["PB2"](D)
    if not sg or i < 20:
        continue
    s = min(sg, key=lambda k: sg[k][0]); i5, ref = sg[s]
    f = P.fill(D, i5, s, "MKT")
    if f is None:
        continue
    j, e = f
    sd = P.stop_sd(D, i5, s, e, ref, "BAR2")
    if sd is None:
        continue
    res = P.sim(D, j, e, s, sd, i5)
    if not res:
        continue
    m_end = int(D.b5["m"][i5]) + 5
    base = np.mean([v30(days[q], m_end) for q in range(i - 20, i)])
    ratio = v30(D, m_end) / base if base > 0 else np.nan
    rows.append((D.d, s, res["TP3_120"][0] * sd, ratio))
print("PB2 신호 매매", len(rows), "거래량 비율 중앙값", f"{np.nanmedian([r[3] for r in rows]):.2f}", "≥2.0 비율", f"{np.mean([r[3] >= 2 for r in rows]):.0%}")
for nm, sel in (("PB2 필터없음", lambda r: True), ("PB2+V (비율≥2.0)", lambda r: r[3] >= 2.0), ("PB2−V (비율<2.0)", lambda r: r[3] < 2.0)):
    cells = []
    for p in ("앞", "뒤", "새"):
        x = [r for r in rows if per(r[0]) == p and sel(r)]
        cells.append(f"{p} {R2.fmt(np.array([r[2] for r in x]))}" if x else f"{p} 0회")
    print(nm, "|", " | ".join(cells))
