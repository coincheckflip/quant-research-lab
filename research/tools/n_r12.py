# -*- coding: utf-8 -*-
"""n_r12.py — m049~m052 장 후반 4계열 (결과 보기 전 숫자 고정, 2026-10-13). 비용 0.08%, 같은 분 손절 우선, 하루 1번, 진입=신호 완성 뒤 다음 분 시가.
청산 E1 = 손절2%·15:55 종가 / E2 = 익절1.5%·손절2%·15:55 / E3 = 익절1%·손절1.5%·15:30(t=930) 종가. (n_r2.load_days 의 RTH 분봉: t=ET 분)
m049 마감 모멘텀: T=13:30(810)/14:00(840) 시가 진입. x = 직전 봉 종가/그날 시가−1. |x|≥3% → F 따라 / R 반대.
m050 점심 압축 뒤 돌파: rng12 = (12:00~12:59 고가−저가)/12:00 시가. 직전 20일 rng12 평균의 0.7배 이하면 '압축'. 13:00~14:25 사이 처음 종가가 12시대 고가 위(롱)/저가 아래(숏)로 닫힌 봉 다음 시가 진입. C = 압축일만 / A = 전부(대조).
m051 전일 막판: prev = 전일 15:30~15:55 종가/15:30 시가−1, |prev|≥1.5% → 12:00 시가 진입 F 따라 / R 반대. + 요일별 13:00→15:55 롱(정보).
m052 장 후반 되돌림: 12:00~14:25, 5분봉 3개 연속 같은 방향 & 3개 합 |r|≥1.5% → 다음 분 시가에 반대(RV), 같은 방향(FW).
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2

COST = R2.COST
EXITS = {"E1": (None, .02, 955), "E2": (.015, .02, 955), "E3": (.01, .015, 930)}


def trade(rth, te, s, ex):
    tp, sl, tx = EXITS[ex]
    b = rth[(rth.t >= te) & (rth.t <= tx)]
    if b.empty or b.t.iloc[0] != te:
        return None
    e = float(b.open.iloc[0])
    for _, r in b.iterrows():
        lo, hi = (float(r.low), float(r.high))
        adv = (e - lo) / e if s > 0 else (hi - e) / e
        fav = (hi - e) / e if s > 0 else (e - lo) / e
        if adv >= sl:
            return -sl - COST
        if tp and fav >= tp:
            return tp - COST
    last = b.iloc[-1]
    return s * (float(last.close) / e - 1) - COST


def agg5(rth):
    out = []
    for k in range(570, 960, 5):
        g = rth[(rth.t >= k) & (rth.t < k + 5)]
        if len(g) == 5:
            out.append((k, float(g.open.iloc[0]), float(g.close.iloc[-1])))
    return out


def report(name, res):
    for ex in EXITS:
        row = []
        for p in ("앞", "뒤", "새"):
            row.append(f"{p} {R2.fmt([r for d, s, e, r in res if e == ex and R2.per(d) == p])}")
        ls = []
        for p in ("앞", "뒤"):
            ls.append(f"{p}롱 {R2.fmt([r for d, s, e, r in res if e == ex and R2.per(d) == p and s > 0])} 숏 {R2.fmt([r for d, s, e, r in res if e == ex and R2.per(d) == p and s < 0])}")
        print(f"{name} {ex}: " + " | ".join(row))
        print("      " + " | ".join(ls))


days = R2.load_days()
byd = {D["d"]: D for D in days}
order = [D["d"] for D in days]

# m049
for T in (810, 840):
    for mode in ("F", "R"):
        res = []
        for D in days:
            rth = D["rth"]; p = rth[rth.t == T - 1]
            if p.empty: continue
            x = float(p.close.iloc[0]) / float(rth.open.iloc[0]) - 1
            if abs(x) < .03: continue
            s = int(np.sign(x)) * (1 if mode == "F" else -1)
            for ex in EXITS:
                r = trade(rth, T, s, ex)
                if r is not None: res.append((D["d"], s, ex, r))
        report(f"m049 T{T//60}:{T%60:02d} {mode}", res)

# m050
rng = {}
for D in days:
    w = D["rth"][(D["rth"].t >= 720) & (D["rth"].t < 780)]
    if len(w) >= 55:
        rng[D["d"]] = (float(w.high.max()), float(w.low.min()), (float(w.high.max()) - float(w.low.min())) / float(w.open.iloc[0]))
for mode in ("C", "A"):
    res = []
    for i, d in enumerate(order):
        if d not in rng: continue
        prev = [rng[o][2] for o in order[max(0, i - 20):i] if o in rng]
        if len(prev) < 10: continue
        comp = rng[d][2] <= .7 * np.mean(prev)
        if mode == "C" and not comp: continue
        rth = byd[d]["rth"]; hi, lo, _ = rng[d]
        for _, r in rth[(rth.t >= 780) & (rth.t <= 864)].iterrows():
            c = float(r.close); s = 1 if c > hi else (-1 if c < lo else 0)
            if s:
                for ex in EXITS:
                    q = trade(rth, int(r.t) + 1, s, ex)
                    if q is not None: res.append((d, s, ex, q))
                break
    report(f"m050 {mode}", res)

# m051
for mode in ("F", "R"):
    res = []
    for i, d in enumerate(order):
        if i == 0: continue
        pr = byd[order[i - 1]]["rth"]; q = pr[pr.t >= 930]
        if len(q) < 20: continue
        prev = float(q.close.iloc[-1]) / float(q.open.iloc[0]) - 1
        if abs(prev) < .015: continue
        s = int(np.sign(prev)) * (1 if mode == "F" else -1)
        for ex in EXITS:
            r = trade(byd[d]["rth"], 720, s, ex)
            if r is not None: res.append((d, s, ex, r))
    report(f"m051 {mode}", res)
for wd in range(5):
    v = {p: [] for p in ("앞", "뒤")}
    for d in order:
        if d.weekday() != wd or R2.per(d) == "새": continue
        r = trade(byd[d]["rth"], 780, 1, "E1")
        if r is not None: v[R2.per(d)].append(r)
    print(f"m051 요일{wd} 13:00롱→15:55(E1):", " | ".join(f"{p} {R2.fmt(v[p])}" for p in v))

# m052
for mode in ("RV", "FW"):
    res = []
    for D in days:
        rth = D["rth"]; a = agg5(rth); sig = None
        for j in range(2, len(a)):
            k = a[j][0]
            if k < 720 or k + 5 > 865 + 5: continue
            seg = a[j - 2:j + 1]
            ds = [np.sign(c - o) for _, o, c in seg]
            if ds[0] != 0 and ds[0] == ds[1] == ds[2]:
                r3 = seg[2][2] / seg[0][1] - 1
                if abs(r3) >= .015:
                    sig = (k + 5, int(ds[0]) * (-1 if mode == "RV" else 1)); break
        if sig:
            for ex in EXITS:
                q = trade(rth, sig[0], sig[1], ex)
                if q is not None: res.append((D["d"], sig[1], ex, q))
    report(f"m052 {mode}", res)
