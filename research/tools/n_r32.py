# -*- coding: utf-8 -*-
"""n_r32.py — m100~m103 다른 종목(SOXX 본주·QQQ·NVDA) 부품 4개, 12:00 ET 진입 (숫자 결과 보기 전 고정, 2026-10-13). 청산·비용·기준선 = n_r30. 모든 값은 11:59 까지의 1분봉만.
SOXX 값은 SOXL 3배 환산 안 하고 SOXX 자체 % 로 문턱 (SOXL 문턱 ÷3).
am_X = 09:30 시가→11:59 종가 (심볼 X). F=신호 방향 따라 / R=반대.
m100 SXV (SOXX 거래량 급증): SOXX 09:30~11:59 거래량 / 직전 20거래일 같은 구간 평균 ≥ 1.5 이고 |am_SOXX| ≥ 0.33% → SOXX 방향 F/R.
m101 RSQ (반도체 상대강도): d = am_SOXX − am_QQQ. d ≥ +0.5% → 롱(F) / 숏(R), d ≤ −0.5% → 숏(F) / 롱(R).
m102 NVR (엔비디아 상대): d = am_NVDA − am_SOXX. d ≥ +1.0% → 롱(F) / 숏(R), d ≤ −1.0% → 숏(F)/롱(R).
m103 SSV (SOXX VWAP 위치): SOXX 09:30 누적 VWAP(전형가×SOXX 거래량), dev = SOXX 11:59 종가/VWAP−1. |dev| ≥ 0.35% → VWAP 위면 롱(F)/숏(R).
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
import n_r15 as R15
import n_r5 as R5

days = R2.load_days()
X = {sym: R5.load_full(sym) for sym in ("SOXX", "QQQ", "NVDA")}


def amx(sym, d):
    D = X[sym].get(d)
    if D is None: return None
    r = D["rth"]; a = r[r.t < 720]
    if len(a) < 100 or a.t.iloc[-1] != 719: return None
    return float(a.close.iloc[-1]) / float(a.open.iloc[0]) - 1


def vol_am(sym, d):
    D = X[sym].get(d)
    if D is None: return None
    r = D["rth"]; a = r[r.t < 720]
    return float(a.volume.sum()) if len(a) >= 100 else None


def vwap_dev(sym, d):
    D = X[sym].get(d)
    if D is None: return None
    r = D["rth"]; a = r[r.t < 720]
    if len(a) < 100 or a.volume.sum() <= 0: return None
    vw = ((a.high + a.low + a.close) / 3 * a.volume).sum() / a.volume.sum()
    return float(a.close.iloc[-1]) / vw - 1


F = {}
for D in days:
    r = D["rth"]; a = r[r.t < 720]
    if len(a) >= 100 and a.t.iloc[-1] == 719: F[D["d"]] = 1
order = [D["d"] for D in days if D["d"] in F]
RS = {}
for D in days:
    if D["d"] not in F: continue
    for s in (1, -1):
        for ex in R15.EXITS:
            v = R15.trade(D["rth"], 720, s, ex)
            if v is not None: RS[(D["d"], s, ex)] = v
cells = {}


def add(name, d, s):
    cells.setdefault(name, []).append((d, s))


vs = {d: vol_am("SOXX", d) for d in order}
for i, d in enumerate(order):
    s_ = amx("SOXX", d); q_ = amx("QQQ", d); n_ = amx("NVDA", d)
    # m100
    pv = [vs[order[j]] for j in range(max(0, i - 20), i) if vs[order[j]]]
    if s_ is not None and vs[d] and len(pv) >= 10 and vs[d] / np.mean(pv) >= 1.5 and abs(s_) >= .0033:
        sg = int(np.sign(s_)); add("SXV-F", d, sg); add("SXV-R", d, -sg)
    # m101
    if s_ is not None and q_ is not None and abs(s_ - q_) >= .005:
        sg = int(np.sign(s_ - q_)); add("RSQ-F", d, sg); add("RSQ-R", d, -sg)
    # m102
    if s_ is not None and n_ is not None and abs(n_ - s_) >= .01:
        sg = int(np.sign(n_ - s_)); add("NVR-F", d, sg); add("NVR-R", d, -sg)
    # m103
    dv = vwap_dev("SOXX", d)
    if dv is not None and abs(dv) >= .0035:
        sg = int(np.sign(dv)); add("SSV-F", d, sg); add("SSV-R", d, -sg)

rng = np.random.default_rng(32)
print(f"일수 {len(order)}  (앞 {sum(R2.per(d)=='앞' for d in order)} 뒤 {sum(R2.per(d)=='뒤' for d in order)} 새 {sum(R2.per(d)=='새' for d in order)})")
for nm, lst in cells.items():
    for ex in R15.EXITS:
        by = {p: [(d, s, RS[(d, s, ex)]) for d, s in lst if R2.per(d) == p and (d, s, ex) in RS] for p in ("앞", "뒤", "새")}
        line = f"{nm:8s} {ex}: " + " | ".join(f"{p} {R2.fmt([r for d,s,r in by[p]])}" for p in ("앞", "뒤", "새"))
        ps = []
        for p in ("앞", "뒤"):
            if not by[p]: ps.append("-"); continue
            nL = sum(1 for d, s, r in by[p] if s > 0); nS = len(by[p]) - nL
            idx = [d for d in order if R2.per(d) == p and (d, 1, ex) in RS and (d, -1, ex) in RS]
            m = np.mean([r for d, s, r in by[p]])
            sim = np.array([np.mean([RS[(idx[k], 1, ex)] for k in rng.choice(len(idx), nL)] +
                                    [RS[(idx[k], -1, ex)] for k in rng.choice(len(idx), nS)]) for _ in range(1000)])
            ps.append(f"p{np.mean(sim >= m):.2f}")
        ok = all(len(by[p]) >= 20 and np.mean([r for d, s, r in by[p]]) > 0 for p in ("앞", "뒤"))
        print(line + f"   [{'/'.join(ps)}]" + ("  ★형식통과" if ok else ""))
        print("      " + " | ".join(f"{p}롱 {R2.fmt([r for d,s,r in by[p] if s>0])} 숏 {R2.fmt([r for d,s,r in by[p] if s<0])}" for p in ("앞", "뒤")))
