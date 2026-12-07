# -*- coding: utf-8 -*-
"""n_r33.py — m104 SXV-F(SOXX 거래량 급증 + 오전 방향 따라, E1 12:00 진입) 점검·변형 (숫자 결과 보기 전 고정, 2026-10-13). 기준 규칙은 n_r32 m100 SXV-F.
견제: 상위 3일 뺀 평균, 비용 0.30%, 롱/숏, 분기별, 월 수, 신호일 목록(새 날짜 포함).
변형(새 이름, 계열 3번 중 3개): SXV2 = 거래량비 ≥2.0 & |am_SOXX|≥0.33% · SXV3 = 거래량비 ≥1.5 & |am_SOXX|≥0.50% · SXV4(트랙 S 3a 대조) = SOXX 가 아니라 SOXL 자신의 거래량비 ≥1.5 & |am_SOXL|≥1.0% (같은 규칙, 거래량 출처만 다름).
청산 E1 = 손절 2%·15:55 종가 (n_r15). 앞/뒤 각 20회 이상·평균>0 이 통과 후보 기준.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2, n_r15 as R15, n_r5 as R5
days = R2.load_days()
X = {s: R5.load_full(s) for s in ("SOXX",)}
def am_vol(D, close_only=False):
    r = D["rth"]; a = r[r.t < 720]
    if len(a) < 100 or a.t.iloc[-1] != 719: return None
    return float(a.close.iloc[-1]) / float(a.open.iloc[0]) - 1, float(a.volume.sum())
rows = []   # d, soxl(am,vol), soxx(am,vol), D
for D in days:
    a = am_vol(D); b = am_vol(X["SOXX"][D["d"]]) if D["d"] in X["SOXX"] else None
    if a: rows.append((D["d"], a, b, D))
def sig(kind, i):
    d, a, b, D = rows[i]
    src = 2 if kind != "SXV4" else 1
    cur = rows[i][src]
    if cur is None: return None
    pv = [rows[j][src][1] for j in range(max(0, i - 20), i) if rows[j][src]]
    if len(pv) < 10: return None
    ratio = cur[1] / np.mean(pv); amv = cur[0]
    th_r, th_a = {"SXV": (1.5, .0033), "SXV2": (2.0, .0033), "SXV3": (1.5, .005), "SXV4": (1.5, .01)}[kind]
    if ratio >= th_r and abs(amv) >= th_a: return int(np.sign(amv))
    return None
for kind in ("SXV", "SXV2", "SXV3", "SXV4"):
    tr = []
    for i, (d, a, b, D) in enumerate(rows):
        s = sig(kind, i)
        if s is None: continue
        r = R15.trade(D["rth"], 720, s, "E1")
        if r is not None: tr.append((d, s, r))
    print(f"== {kind}")
    for p in ("앞", "뒤", "새"):
        x = [r for d, s, r in tr if R2.per(d) == p]
        if not x: print(f"  {p} 0회"); continue
        xs = sorted(x, reverse=True); ex3 = xs[3:] if len(xs) > 6 else xs
        c30 = [r - .0022 for r in x]
        print(f"  {p} {R2.fmt(x)} | 상위3 뺀 평균 {np.mean(ex3)*100:+.2f}% | 비용0.30% {np.mean(c30)*100:+.2f}% | 롱 {R2.fmt([r for d,s,r in tr if R2.per(d)==p and s>0])} 숏 {R2.fmt([r for d,s,r in tr if R2.per(d)==p and s<0])}")
    if kind == "SXV":
        q = {}
        for d, s, r in tr: q.setdefault((d.year, (d.month - 1) // 3 + 1), []).append(r)
        print("  분기별:", " ".join(f"{k[0]}Q{k[1]}:{len(v)}회{np.mean(v)*100:+.1f}%" for k, v in sorted(q.items())))
        print("  신호일(새):", [(str(d), s, f"{r*100:+.2f}") for d, s, r in tr if R2.per(d) == "새"])
        print("  큰 5일:", [(str(d), s, f"{r*100:+.1f}") for d, s, r in sorted(tr, key=lambda z: -z[2])[:5]])
