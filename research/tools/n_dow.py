# -*- coding: utf-8 -*-
"""n_dow.py (m023) — 요일·월별 '12:00→15:55 ET 방향 없는 표류' 와 W6(TLT_am−) 요일 분해. 숫자 없음(기술 통계), 규칙 아님."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import own_lab as L0
days = L0.load()
rows = []
for x in days:
    j = int(np.searchsorted(x["m"], 150)); k = int(np.searchsorted(x["m"], 385))
    if k >= len(x["m"]) or j >= k: continue
    rows.append((x["d"], x["o"][k] / x["o"][j] - 1, x["o"][j] / x["o"][0] - 1))
d = np.array([r[0] for r in rows]); r = np.array([r[1] for r in rows]); am = np.array([r[2] for r in rows])
for nm, m in (("앞", d <= L0.A_END), ("뒤", (d > L0.A_END) & (d <= L0.B_END))):
    print(nm, f"{m.sum()}일 12→15:55 평균 {100*r[m].mean():+.2f}% 표준편차 {100*r[m].std():.2f}%")
    wd = np.array([x.weekday() for x in d])
    print("  요일(월~금):", " ".join(f"{100*r[m&(wd==w)].mean():+.2f}%({(m&(wd==w)).sum()})" for w in range(5)))
    print("  오전 상승(>+1%) 다음 12→마감:", f"{100*r[m&(am>.01)].mean():+.2f}%({(m&(am>.01)).sum()})", "오전 하락(<−1%):", f"{100*r[m&(am<-.01)].mean():+.2f}%({(m&(am<-.01)).sum()})")
    print("  오전→오후 상관:", f"{np.corrcoef(am[m], r[m])[0,1]:+.3f}")
