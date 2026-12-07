# -*- coding: utf-8 -*-
"""n_w7s.py — m030. W7 를 롱/숏으로 나눠 새 날짜 채점. 숫자 고정(W7 와 동일, 방향만 분해): W7s=W7 중 숏만, W7l=롱만. 결과 보고 숫자 안 바꿈."""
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
z = (np.nan_to_num(F[150]["ief"]) / 0.001 + np.nan_to_num(F[150]["tlt"]) / 0.0015) / 2
sg = -np.where(np.abs(z) >= 1, np.sign(z), 0.0)
ix = [i for i in range(21, len(days)) if sg[i] != 0 and np.isfinite(F[150]["j"][i])]
r = np.array([N.sim_scaled(days[i], int(F[150]["j"][i]), int(sg[i]), float(np.std(ret[i-20:i], ddof=1)))[ci] for i in ix]); d = dts[ix]; s = sg[ix]
def mdd(x):
    st=cur=0; run=wr=0.0
    for v in x:
        if v<=0: cur+=1; run+=v
        else: cur=0; run=0.0
        st=max(st,cur); wr=min(wr,run)
    return st, 400*wr
for nm, side in (("W7s 숏", -1), ("W7l 롱", 1)):
    print(nm)
    for lab, m in (("앞", d<=date(2025,9,30)), ("뒤", (d>date(2025,9,30))&(d<=date(2026,9,22))), ("최근(2026-09-01~09-22)", (d>=date(2026,9,1))&(d<=date(2026,9,22))), ("새", d>=NEW0)):
        x = r[m&(s==side)]
        if len(x)==0: print(f"  {lab}: 0회"); continue
        st,w = mdd(x); print(f"  {lab}: {len(x)}회 {100*x.mean():+.2f}% 승률 {100*(x>0).mean():.0f}% 최대연패 {st} 연패구간 {w:+.0f}%(4배)")
