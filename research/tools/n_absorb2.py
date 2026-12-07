# -*- coding: utf-8 -*-
"""n_absorb.py (m026 n_absorb2: m025 신호가 0~3일뿐이라 조건을 느슨하게, 변형 1번) — 거래량 급증·가격 정체('흡수') 뒤 돌파. 숫자 결과 보기 전 고정(2026-10-12):
창 = 직전 30분(5분봉 6개). 창 거래량 ≥ 평균 × V (V=1.3 또는 1.6) 이고 |창 수익률(첫 시가→끝 종가)| ≤ 0.8% 이고 범위 ≤ 2.0%.
그 뒤 5분봉(시작 12:00~14:25 ET)의 종가가 창 고가(저가)를 0.1% 이상 넘으면 → 다음 분 시가에 F=돌파 방향 / R=반대. 하루 첫 신호.
청산 (TP,SL)=(1,1.5)(2,2)(2,3)% 15:55 강제, 비용 0.08%. 무작위 기준선: 같은 신호 날 방향 동전 5회. 판정 = 앞·뒤 둘 다>0 · 각 20회+ · 기준선 최고 위."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import own_lab as L0, n_late as NL
days = L0.load()
vb = np.full((len(days), 78), np.nan)
for i, x in enumerate(days):
    b = x["b"]; k = (b["m"] // 5).astype(int); ok = k < 78; vb[i, k[ok]] = b["v"][ok]
def signals(V):
    out = []
    for i, x in enumerate(days):
        out.append(None)
        if i < 20: continue
        b = x["b"]; km = {int(m // 5): n for n, m in enumerate(b["m"])}
        for k in range(30, 57):  # 5분봉 시작 12:30.. 신호 봉 index k (시작 = 5k 분): 12:00=150분=k30
            w = range(k - 6, k)
            if any(q not in km for q in w) or k not in km: continue
            ii = [km[q] for q in w]
            v30 = b["v"][ii].sum(); avg = np.nanmean(np.nansum(vb[i - 20:i, k - 6:k], axis=1))
            o0 = b["o"][ii[0]]; c1 = b["c"][ii[-1]]; hi = b["h"][ii].max(); lo = b["l"][ii].min()
            if not (avg > 0 and v30 >= V * avg and abs(c1 / o0 - 1) <= .008 and (hi - lo) / o0 <= .020): continue
            n = km[k]; c = b["c"][n]
            s = 1 if c >= hi * 1.001 else -1 if c <= lo * .999 else 0
            if s == 0: continue
            if 5 * k + 5 >= 295 + 5: break
            j = int(np.searchsorted(x["m"], 5 * k + 5))
            if j >= len(x["m"]): break
            out[-1] = (j, s); break
    return out
res = []; EX = [(.01, .015), (.02, .02), (.02, .03)]
def ev(S, mode, tp, sl, g=None):
    rs, ds = [], []
    for x, sg in zip(days, S):
        if sg is None: continue
        j, s = sg
        s = int(g.choice([-1, 1])) if g is not None else (s if mode == "F" else -s)
        rs.append(NL.sim(x, j, s, tp, sl)); ds.append(x["d"])
    return (NL.seg(rs, ds), rs, ds) if len(rs) >= 20 else None
for V in (1.3, 1.6):
    S = signals(V); n = sum(s is not None for s in S)
    print(f"V={V}: 신호 {n}일")
    for mode in ("F", "R"):
        for tp, sl in EX:
            r = ev(S, mode, tp, sl)
            if r: (a, b), rs, ds = r; print(f"  {mode} TP{tp*100:g}/SL{sl*100:g}: 앞 {a[0]}회 {100*a[1]:+.2f}% · 뒤 {b[0]}회 {100*b[1]:+.2f}% · 롱 {sum(1 for s in S if s and s[1]>0)}/숏 {sum(1 for s in S if s and s[1]<0)}")
    best = []
    for seed in range(5):
        g = np.random.default_rng(seed); m = -9
        for tp, sl in EX:
            r = ev(S, "F", tp, sl, g)
            if r and r[0][0][0] >= 20 and r[0][1][0] >= 20: m = max(m, min(r[0][0][1], r[0][1][1]))
        best.append(m)
    print("  무작위 기준선 최고:", " ".join(f"{100*b:+.2f}%" for b in best))
