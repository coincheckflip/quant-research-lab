# -*- coding: utf-8 -*-
"""n_r13.py — m053~m056 (결과 보기 전 숫자 고정, 2026-10-13). 비용 0.08%, 하루 1번, 같은 분 손절 우선. 청산 E1~E3 = n_r12 와 같음(E1 손절2%·15:55 / E2 익절1.5·손절2·15:55 / E3 익절1·손절1.5·15:30).
m053 거래량 폭발 봉: 12:00~14:25 의 5분봉 중 처음으로 (거래량 ≥ 직전 20일 같은 시각 5분봉 평균×3.0 & 몸통 |c/o−1| ≥ 0.8%) → 다음 분 시가에 반대(RV)/같은 방향(FW).
m054 오전 범위 50% 붕괴: 오전(09:30~11:59) 범위 ≥ 4%이고 11:59 종가가 오전 범위 중앙 위(아래)이면 '오전 강세(약세)'. 12:00~14:25 처음 종가가 중앙선을 반대로 가로지르면 그 방향 진입(강세→숏, 약세→롱) = BR / 반대로 복귀를 기다리지 않고 바로 12:00 오전 방향 따라 = TR(대조).
m055 마감 베팅: 15:00 시가 진입, x = 14:00~14:59 수익률(14:00 시가→14:59 종가), |x| ≥ 1.0% 따라(F)/반대(R). 청산 15:55 종가 + 손절 1.5%만 (E4).
m056 VWAP 복귀: 12:00~14:25, 종가가 VWAP(RTH 누적 대표가×거래량) 아래 0.8% 이상 갔다가 처음 VWAP 위로 종가 복귀 → 롱 / 위 0.8% 이상 갔다가 아래로 복귀 → 숏. 다음 분 시가.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
COST = R2.COST
EXITS = {"E1": (None, .02, 955), "E2": (.015, .02, 955), "E3": (.01, .015, 930), "E4": (None, .015, 955)}


def trade(rth, te, s, ex):
    tp, sl, tx = EXITS[ex]
    b = rth[(rth.t >= te) & (rth.t <= tx)]
    if b.empty or b.t.iloc[0] != te: return None
    e = float(b.open.iloc[0])
    for _, r in b.iterrows():
        adv = (e - float(r.low)) / e if s > 0 else (float(r.high) - e) / e
        fav = (float(r.high) - e) / e if s > 0 else (e - float(r.low)) / e
        if adv >= sl: return -sl - COST
        if tp and fav >= tp: return tp - COST
    return s * (float(b.close.iloc[-1]) / e - 1) - COST


def report(name, res, exs):
    for ex in exs:
        row = [f"{p} {R2.fmt([r for d, s, e, r in res if e == ex and R2.per(d) == p])}" for p in ("앞", "뒤", "새")]
        ls = [f"{p}롱 {R2.fmt([r for d, s, e, r in res if e == ex and R2.per(d) == p and s > 0])} 숏 {R2.fmt([r for d, s, e, r in res if e == ex and R2.per(d) == p and s < 0])}" for p in ("앞", "뒤")]
        print(f"{name} {ex}: " + " | ".join(row)); print("      " + " | ".join(ls))


days = R2.load_days(); order = [D["d"] for D in days]
E3 = ("E1", "E2", "E3")

# m053
v5 = {}
for D in days:
    r = D["rth"]; m = {}
    for k in range(570, 960, 5):
        g = r[(r.t >= k) & (r.t < k + 5)]
        if len(g) == 5: m[k] = (float(g.open.iloc[0]), float(g.close.iloc[-1]), float(g.volume.sum()))
    v5[D["d"]] = m
for mode in ("RV", "FW"):
    res = []
    for i, D in enumerate(days):
        if i < 20: continue
        for k in range(720, 865, 5):
            cur = v5[D["d"]].get(k)
            hist = [v5[o][k][2] for o in order[i - 20:i] if k in v5[o]]
            if not cur or len(hist) < 10: continue
            body = cur[1] / cur[0] - 1
            if cur[2] >= 3 * np.mean(hist) and abs(body) >= .008:
                s = int(np.sign(body)) * (-1 if mode == "RV" else 1)
                for ex in E3:
                    q = trade(D["rth"], k + 5, s, ex)
                    if q is not None: res.append((D["d"], s, ex, q))
                break
    report(f"m053 {mode}", res, E3)

# m054
for mode in ("BR", "TR"):
    res = []
    for D in days:
        r = D["rth"]; am = r[r.t < 720]
        if len(am) < 150: continue
        hi, lo = float(am.high.max()), float(am.low.min())
        if (hi - lo) / float(am.open.iloc[0]) < .04: continue
        mid = (hi + lo) / 2; c = float(am.close.iloc[-1]); st = 1 if c > mid else -1
        if mode == "TR":
            for ex in E3:
                q = trade(r, 720, st, ex)
                if q is not None: res.append((D["d"], st, ex, q))
            continue
        for _, b in r[(r.t >= 720) & (r.t <= 864)].iterrows():
            if (st > 0 and float(b.close) < mid) or (st < 0 and float(b.close) > mid):
                for ex in E3:
                    q = trade(r, int(b.t) + 1, -st, ex)
                    if q is not None: res.append((D["d"], -st, ex, q))
                break
    report(f"m054 {mode}", res, E3)

# m055
for mode in ("F", "R"):
    res = []
    for D in days:
        r = D["rth"]; a = r[r.t == 840]; b = r[r.t == 899]
        if a.empty or b.empty: continue
        x = float(b.close.iloc[0]) / float(a.open.iloc[0]) - 1
        if abs(x) < .01: continue
        s = int(np.sign(x)) * (1 if mode == "F" else -1)
        q = trade(r, 900, s, "E4")
        if q is not None: res.append((D["d"], s, "E4", q))
    report(f"m055 {mode}", res, ("E4",))

# m056
res = []
for D in days:
    r = D["rth"].copy(); tp = (r.high + r.low + r.close) / 3
    vw = (tp * r.volume).cumsum() / r.volume.cumsum().replace(0, np.nan)
    r["dev"] = r.close / vw - 1
    seen = 0
    for _, b in r[(r.t >= 720) & (r.t <= 864)].iterrows():
        dv = float(b.dev)
        if dv <= -.008: seen = -1
        elif dv >= .008: seen = 1
        elif seen == -1 and dv > 0: s = 1
        elif seen == 1 and dv < 0: s = -1
        else: continue
        if (seen == -1 and dv > 0) or (seen == 1 and dv < 0):
            for ex in E3:
                q = trade(D["rth"], int(b.t) + 1, s, ex)
                if q is not None: res.append((D["d"], s, ex, q))
            break
report("m056 VWAP복귀", res, E3)
