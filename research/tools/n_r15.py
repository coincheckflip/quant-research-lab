# -*- coding: utf-8 -*-
"""n_r15.py — m058 전일 큰 움직임 뒤 / m059 갭 메움 / m061 실패한 고저 돌파 (결과 보기 전 숫자 고정, 2026-10-13). 비용 0.08%, 같은 분 손절 우선, 하루 1번, 진입=신호 완성 뒤 다음 분 시가.
청산 E1 손절2%·15:55 / E2 익절1.5%·손절2%·15:55 / E3 익절1%·손절1.5%·15:30. (n_r12 와 같음)
m058: 전일 수익률 pr = 전일 종가/전전일 종가−1. |pr|≥3% → 12:00 시가 진입. F=전일 방향 따라 / R=반대. 같은 틀로 2일 합 |pr2|≥5% (F2/R2).
m059: gap = 시가/전일종가−1, |gap|≥1.5%. 11:59 종가가 아직 갭 쪽(전일종가 대비 gap 과 같은 부호, |c/pc−1|≥1%)이면 12:00 시가 진입. G=전일종가 쪽(메움) / A=갭 방향 더.
m061: 12:00~14:25 5분봉 중 '그날 직전까지 고가를 넘긴(고가>이전 고가) 봉이 범위 ≥0.8%, 종가가 범위 아래 25% 안' → 숏 / 저가를 깨고 범위 ≥0.8%, 종가가 위 25% 안 → 롱 (실패 돌파=RV). FW=반대 방향(대조). 봉 완성 다음 분 시가, 하루 첫 신호.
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
    if b.empty or b.t.iloc[0] != te: return None
    e = float(b.open.iloc[0]); hi = b.high.to_numpy(float); lo = b.low.to_numpy(float)
    adv = ((e - lo) if s > 0 else (hi - e)) / e; fav = ((hi - e) if s > 0 else (e - lo)) / e
    for a, f in zip(adv, fav):
        if a >= sl: return -sl - COST
        if tp and f >= tp: return tp - COST
    return s * (float(b.close.iloc[-1]) / e - 1) - COST

def report(name, res):
    for ex in EXITS:
        print(f"{name} {ex}: " + " | ".join(f"{p} {R2.fmt([r for d,s,e,r in res if e==ex and R2.per(d)==p])}" for p in ("앞","뒤","새")))
        print("      " + " | ".join(f"{p}롱 {R2.fmt([r for d,s,e,r in res if e==ex and R2.per(d)==p and s>0])} 숏 {R2.fmt([r for d,s,e,r in res if e==ex and R2.per(d)==p and s<0])}" for p in ("앞","뒤")))

def add(res, D, s, te):
    for ex in EXITS:
        r = trade(D["rth"], te, s, ex)
        if r is not None: res.append((D["d"], s, ex, r))

if __name__ == "__main__":
    days = R2.load_days()
    close = {D["d"]: float(D["rth"].close.iloc[-1]) for D in days}
    order = [D["d"] for D in days]
    # m058
    for k, th, nm in ((1, .03, "pr"), (2, .05, "pr2")):
        R = {"F": [], "R": []}
        for i, D in enumerate(days):
            if i < k: continue
            x = close[order[i-1]] / (close[order[i-k-1]] if i-k-1 >= 0 else D["pc"]) - 1 if i-k-1 >= 0 else None
            if x is None or abs(x) < th: continue
            sg = int(np.sign(x)); add(R["F"], D, sg, 720); add(R["R"], D, -sg, 720)
        for m in R: report(f"m058 {nm} {m}", R[m])
    # m059
    R = {"G": [], "A": []}
    for D in days:
        rth = D["rth"]; pc = D["pc"]; gap = float(rth.open.iloc[0]) / pc - 1
        if abs(gap) < .015: continue
        p = rth[rth.t == 719]
        if p.empty: continue
        x = float(p.close.iloc[0]) / pc - 1
        if np.sign(x) != np.sign(gap) or abs(x) < .01: continue
        sg = int(np.sign(gap)); add(R["G"], D, -sg, 720); add(R["A"], D, sg, 720)
    for m in R: report(f"m059 {m}", R[m])
    # m061
    R = {"RV": [], "FW": []}
    for D in days:
        rth = D["rth"]; hh = rth[rth.t < 720].high.max(); ll = rth[rth.t < 720].low.min(); done = False
        for k in range(720, 870, 5):
            g = rth[(rth.t >= k) & (rth.t < k + 5)]
            if len(g) < 5: continue
            h, l, o, c = g.high.max(), g.low.min(), float(g.open.iloc[0]), float(g.close.iloc[-1])
            s = 0
            if h > hh and (h - l) / o >= .008 and (c - l) <= .25 * (h - l): s = -1
            elif l < ll and (h - l) / o >= .008 and (h - c) <= .25 * (h - l): s = 1
            hh, ll = max(hh, h), min(ll, l)
            if s and not done:
                add(R["RV"], D, s, k + 5); add(R["FW"], D, -s, k + 5); done = True
    for m in R: report(f"m061 {m}", R[m])
