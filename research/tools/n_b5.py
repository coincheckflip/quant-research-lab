# -*- coding: utf-8 -*-
"""n_b5.py — m032 N-B5 (새 이름, N-B 계열 3번째 변형 아님: B2·B3 가 창 변형이므로 이번이 마지막 창 변형).
숫자 결과 보기 전 고정: BondZ=(IEF/0.10%·k+TLT/0.15%·k)/2 부호 반대 (k=sqrt(분/150): 13:00→1.183, 13:30→1.265), 오전 9:30→진입 수익률, |Z|≥1,
진입 13:00 / 13:30 ET, 필터 없음, 청산 0.40σ/0.75σ/15:00 정리. 앞·뒤·새 + 롱/숏."""
import sys
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = [sys.argv[0], "ridge"]
import n_search as N, n_search_run as RUN
days, F, vch, R = RUN.prep(); dts = np.array([x["d"] for x in days]); NEW0 = date(2026, 9, 23)
dc = np.array([x["c"][-1] for x in days]); ret = np.r_[np.nan, dc[1:] / dc[:-1] - 1]
ci = N.CB3.index((0.004, 0.0075, False, 300))
for T in (210, 240):
    k = (T / 150) ** .5
    z = (np.nan_to_num(F[T]["ief"]) / (0.001 * k) + np.nan_to_num(F[T]["tlt"]) / (0.0015 * k)) / 2
    sg = -np.where(np.abs(z) >= 1, np.sign(z), 0.0)
    ix = [i for i in range(21, len(days)) if sg[i] != 0 and np.isfinite(F[T]["j"][i])]
    r = np.array([N.sim_scaled(days[i], int(F[T]["j"][i]), int(sg[i]), float(np.std(ret[i-20:i], ddof=1)))[ci] for i in ix]); d = dts[ix]; s = sg[ix]
    print(f"N-B5 진입 {T} (분)")
    for lab, m in (("앞", d <= date(2025,9,30)), ("뒤", (d > date(2025,9,30)) & (d <= date(2026,9,22))), ("새", d >= NEW0)):
        x = r[m]
        print(f"  {lab}: {len(x)}회 {100*x.mean():+.2f}% 승률 {100*(x>0).mean():.0f}% 롱 {100*x[s[m]>0].mean():+.2f}%({int((s[m]>0).sum())}) 숏 {100*x[s[m]<0].mean():+.2f}%({int((s[m]<0).sum())})")
