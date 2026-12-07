# -*- coding: utf-8 -*-
"""n_bondcorr.py (m028) — 채권 오전 신호가 SOXL 오전 움직임의 대리인지 점검. 기술 통계(규칙 아님).
BondZ_am(09:30→12:00, N-B1 식) vs SOXL 오전 수익률·SOXL 12:00→15:55 수익률 상관, 그리고 BondZ 구간별(≤−1, −1~1, ≥1) 오후 평균."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import own_lab as L0
import n_bondprev as B
days = B.days; rows = []
for i, x in enumerate(days):
    z = B.amZ(x["d"], 150)
    j = int(np.searchsorted(x["m"], 150)); k = int(np.searchsorted(x["m"], 385))
    if not np.isfinite(z) or k >= len(x["m"]): continue
    rows.append((x["d"], z, x["o"][j] / x["o"][0] - 1, x["o"][k] / x["o"][j] - 1))
d = np.array([r[0] for r in rows]); z, am, pm = (np.array([r[q] for r in rows]) for q in (1, 2, 3))
for nm, m in (("앞", d <= L0.A_END), ("뒤", (d > L0.A_END) & (d <= L0.B_END))):
    print(nm, f"{m.sum()}일 상관(BondZ,SOXL오전) {np.corrcoef(z[m], am[m])[0,1]:+.3f} · (BondZ,SOXL오후) {np.corrcoef(z[m], pm[m])[0,1]:+.3f} · (SOXL오전,오후) {np.corrcoef(am[m], pm[m])[0,1]:+.3f}")
    for lab, q in (("Z≤−1", z <= -1), ("−1<Z<1", (z > -1) & (z < 1)), ("Z≥1", z >= 1)):
        q = q & m; print(f"   {lab}: {q.sum()}일 SOXL오전 {100*am[q].mean():+.2f}% 오후 {100*pm[q].mean():+.2f}%")
    # 오전 SOXL 이 같은 부호일 때/아닐 때 (채권 약세=Z≤-1 → 롱 신호)
    for lab, q in (("Z≤−1 & SOXL오전<0", (z <= -1) & (am < 0)), ("Z≤−1 & SOXL오전≥0", (z <= -1) & (am >= 0)), ("Z≥1 & SOXL오전>0", (z >= 1) & (am > 0)), ("Z≥1 & SOXL오전≤0", (z >= 1) & (am <= 0))):
        q = q & m; print(f"   {lab}: {q.sum()}일 오후 {100*pm[q].mean() if q.sum() else float('nan'):+.2f}%")
