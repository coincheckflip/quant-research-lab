# -*- coding: utf-8 -*-
"""n_search_fwd.py — 선택 편향 점검: 앞·뒤 둘 다 평균>0 으로 '고른' 조합들이 새 날짜(2026-09-23~)에서 어땠나. pkl 여러 개 인자(환경변수 EXSET=2 면 청산 16개)."""
import sys, pickle, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import n_search as N
for path in sys.argv[1:]:
    ev = pickle.load(open(path, "rb")); rows = ev["rows"]
    nA = np.array([r[1]["A"][0] for r in rows]); nB = np.array([r[1]["B"][0] for r in rows]); nN = np.array([r[1]["N"][0] for r in rows])
    mA = np.array([r[1]["A"][1] for r in rows]); mB = np.array([r[1]["B"][1] for r in rows]); mN = np.array([r[1]["N"][1] for r in rows])
    ok = (nA >= 20) & (nB >= 20) & (nN >= 3)
    mn = np.minimum(mA, mB)
    def agg(sel, tag):
        w = nN[sel]; v = np.where(np.isfinite(mN[sel]), mN[sel], 0)
        print(f"  {tag}: 조합 {sel.sum():,} · 새 날짜 평균 {100*(v*w).sum()/max(w.sum(),1):+.3f}% (매매 가중, 평균 매매 {w.mean():.1f}회)")
    print(path.split("/")[-1], "그룹", len(rows))
    agg(ok, "20회+ 전체(기준)")
    agg(ok & (mA > 0) & (mB > 0), "앞·뒤 둘 다>0 으로 고른 것")
    agg(ok & (mn >= np.nanpercentile(np.where(ok, mn, np.nan), 99)), "min(앞,뒤) 상위 1%")
    agg(ok & (mn >= np.nanpercentile(np.where(ok, mn, np.nan), 99.9)), "min(앞,뒤) 상위 0.1%")
