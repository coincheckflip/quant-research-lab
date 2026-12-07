# -*- coding: utf-8 -*-
"""n_r34.py — m105~m108 레벨 교차·돈치안·실적 (숫자 결과 보기 전 고정, 2026-10-13). 청산 E1~E3·비용 = n_r15. 하루 첫 신호 1번.
m105 PCX (전일 종가 처음 교차): 09:30~11:59 5분봉 종가가 모두 전일 종가 pc 의 한쪽(위 또는 아래)인 날만. 12:00~14:25 첫 5분봉 종가가 pc 반대편에 닫히면 신호 — 교차 방향(예: 위→아래면 숏)으로 PCX-F / 반대로 PCX-R. 진입 = 그 봉 완성 다음 분 시가.
m106 OPX (당일 시가 처음 교차): 같은 모양을 기준선 = 당일 09:30 시가 로. 오전 5분봉 종가가 모두 시가 한쪽, 12:00~14:25 첫 반대편 마감 → OPX-F / OPX-R.
m107 DON20 (일 단위 신고가): 12:00 시점 11:59 종가가 직전 20거래일(오늘 제외) 일 종가 최고 초과면 롱(F)/숏(R), 최저 미만이면 숏(F)/롱(R). 12:00 시가 진입.
m108 EARN (실적, 정보용·표본 작음): data_ext/earnings.csv 의 NVDA·AMD·AVGO. post-market 이면 발표 다음 거래일, pre-market 이면 발표일 = 반응일. 반응일 12:00 시가에 오전 방향(|am|≥1%) 따라(EARN-F)/반대(EARN-R). (표본이 20 미만이라 판정이 아니라 기록용)
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
import n_r15 as R15

days = R2.load_days()
F = {}
for D in days:
    r = D["rth"]; a = r[r.t < 720]
    if len(a) >= 100 and a.t.iloc[-1] == 719: F[D["d"]] = D
order = [D["d"] for D in days if D["d"] in F]
RS = {}      # 12:00 진입 캐시 (기준선용)
for d in order:
    for s in (1, -1):
        for ex in R15.EXITS:
            v = R15.trade(F[d]["rth"], 720, s, ex)
            if v is not None: RS[(d, s, ex)] = v
cells = {}
CUSTOM = {}   # (name,d,s,ex) -> 결과 (12:00 이외 진입)


def add(name, d, s, te=720):
    cells.setdefault(name, []).append((d, s))
    if te != 720:
        for ex in R15.EXITS:
            v = R15.trade(F[d]["rth"], te, s, ex)
            if v is not None: RS[(d, s, ex, name)] = v


def first_cross(D, ref):
    r = D["rth"]; am_ = r[r.t < 720]
    g = am_.groupby(am_.t // 5).close.last().to_numpy(float)
    side = np.sign(g - ref)
    if (side == 0).any() or len(set(side)) != 1: return None
    pm = r[(r.t >= 720) & (r.t <= 869)]
    gg = pm.groupby(pm.t // 5).agg(c=("close", "last"), t0=("t", "min"))
    for t0, c in zip(gg.t0, gg.c):
        if np.sign(c - ref) == -side[0]:
            return int(-side[0]), int(t0) + 5     # 교차 방향, 진입 시각
    return None


cl = {d: float(F[d]["rth"].close.iloc[-1]) for d in order}
earn = pd.read_csv(Path(__file__).resolve().parents[1] / "data_ext/earnings.csv")
react = set()
for _, e in earn.iterrows():
    dd = pd.Timestamp(e.reported_date).date()
    if e.report_time == "pre-market": react.add(dd)
    else:
        nxt = [d for d in order if d > dd]
        if nxt: react.add(nxt[0])
for i, d in enumerate(order):
    D = F[d]; r = D["rth"]; am_ = r[r.t < 720]
    am = float(am_.close.iloc[-1]) / float(am_.open.iloc[0]) - 1
    x = first_cross(D, D["pc"])
    if x: add("PCX-F", d, x[0], x[1]); add("PCX-R", d, -x[0], x[1])
    x = first_cross(D, float(am_.open.iloc[0]))
    if x: add("OPX-F", d, x[0], x[1]); add("OPX-R", d, -x[0], x[1])
    if i >= 20:
        p = [cl[order[j]] for j in range(i - 20, i)]; c = float(am_.close.iloc[-1])
        if c > max(p): add("DON-F", d, 1); add("DON-R", d, -1)
        if c < min(p): add("DON-F", d, -1); add("DON-R", d, 1)
    if d in react and abs(am) >= .01:
        sg = int(np.sign(am)); add("EARN-F", d, sg); add("EARN-R", d, -sg)

rng = np.random.default_rng(34)
print(f"일수 {len(order)}  (앞 {sum(R2.per(d)=='앞' for d in order)} 뒤 {sum(R2.per(d)=='뒤' for d in order)} 새 {sum(R2.per(d)=='새' for d in order)})")
for nm, lst in cells.items():
    for ex in R15.EXITS:
        key = (lambda d, s: (d, s, ex, nm)) if nm[:3] in ("PCX", "OPX") else (lambda d, s: (d, s, ex))
        by = {p: [(d, s, RS[key(d, s)]) for d, s in lst if R2.per(d) == p and key(d, s) in RS] for p in ("앞", "뒤", "새")}
        line = f"{nm:8s} {ex}: " + " | ".join(f"{p} {R2.fmt([r for d,s,r in by[p]])}" for p in ("앞", "뒤", "새"))
        ps = []
        for p in ("앞", "뒤"):
            if not by[p]: ps.append("-"); continue
            nL = sum(1 for d, s, r in by[p] if s > 0); nS = len(by[p]) - nL
            idx = [d for d in order if R2.per(d) == p and (d, 1, ex) in RS and (d, -1, ex) in RS]
            if nm[:3] in ("PCX", "OPX"):
                idx = [d for d in order if R2.per(d) == p and (d, 1, ex) in RS and (d, -1, ex) in RS]   # 기준선은 12:00 진입 무작위(참고)
            m = np.mean([r for d, s, r in by[p]])
            sim = np.array([np.mean([RS[(idx[k], 1, ex)] for k in rng.choice(len(idx), nL)] +
                                    [RS[(idx[k], -1, ex)] for k in rng.choice(len(idx), nS)]) for _ in range(1000)])
            ps.append(f"p{np.mean(sim >= m):.2f}")
        ok = all(len(by[p]) >= 20 and np.mean([r for d, s, r in by[p]]) > 0 for p in ("앞", "뒤"))
        print(line + f"   [{'/'.join(ps)}]" + ("  ★형식통과" if ok else ""))
        print("      " + " | ".join(f"{p}롱 {R2.fmt([r for d,s,r in by[p] if s>0])} 숏 {R2.fmt([r for d,s,r in by[p] if s<0])}" for p in ("앞", "뒤")))
