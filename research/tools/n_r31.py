# -*- coding: utf-8 -*-
"""n_r31.py — m096~m099 장 후반(12:00 ET 진입) 새 부품 4개 (숫자 결과 보기 전 고정, 2026-10-13). 청산 E1~E3·비용·기준선 = n_r30. 문턱의 '직전 N일' 은 오늘 제외.
m096 OPENVOL (개장 쏠림): ov = 09:30~09:59 거래량 / 09:30~11:59 거래량. 직전 60거래일 ov 의 80분위(HI) / 20분위(LO) (30일 미만 쉼). |am|≥1.0% 인 날 am 방향 F/R.
m097 RVX (변동성 확장): rv5/rv20 = 직전 5·20거래일 일간(종가→종가) 수익률 표준편차 비. 비 ≥1.3 (확장) 또는 ≤0.7 (수축) & |am|≥1.0% → am 방향 F/R.
m098 PULLBACK (오전 극값 이탈): 11:59 종가가 오전 최고 종가보다 ≥3.0% 아래 → 롱 REB(반등)/숏 CON(이어감). 오전 최저 종가보다 ≥3.0% 위 → 숏 REB / 롱 CON. 둘 다면 건너뜀.
m099 ROUND ($10 정수 레벨): 11:59 종가 c, L = 가장 가까운 10 의 배수 달러. |c/L−1| ≤ 0.4%. c<L(아래) → BOUNCE=숏 / BREAK=롱, c>L(위) → BOUNCE=롱 / BREAK=숏.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
import n_r15 as R15

days = R2.load_days()


def feats(D):
    r = D["rth"]; am_ = r[r.t < 720]
    if len(am_) < 100 or am_.t.iloc[-1] != 719: return None
    o0 = float(am_.open.iloc[0]); last = float(am_.close.iloc[-1])
    c = am_.close.to_numpy(float)
    f = dict(am=last / o0 - 1, last=last, dclose=float(r.close.iloc[-1]))
    v = am_.volume.to_numpy(float)
    f["ov"] = v[:30].sum() / v.sum() if v.sum() > 0 else None
    f["dd_hi"] = last / c.max() - 1; f["up_lo"] = last / c.min() - 1
    return f


F = {}
for D in days:
    f = feats(D)
    if f is not None: F[D["d"]] = f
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


cl = np.array([F[d]["dclose"] for d in order])
dr = np.diff(cl) / cl[:-1]    # dr[k] = 수익률 order[k]->order[k+1]
for i, d in enumerate(order):
    f = F[d]; sg = int(np.sign(f["am"]))
    # m096
    past = [F[order[j]]["ov"] for j in range(max(0, i - 60), i) if F[order[j]]["ov"] is not None]
    if len(past) >= 30 and f["ov"] is not None and abs(f["am"]) >= .01:
        if f["ov"] >= np.percentile(past, 80): add("OV-HI-F", d, sg); add("OV-HI-R", d, -sg)
        if f["ov"] <= np.percentile(past, 20): add("OV-LO-F", d, sg); add("OV-LO-R", d, -sg)
    # m097 : 오늘 직전 종가까지의 수익률만 사용 (dr[k] k<i-1+... : order[k]->order[k+1] with k+1<=i-1 → k<=i-2)
    if i >= 22 and abs(f["am"]) >= .01:
        r5 = dr[i - 6:i - 1]; r20 = dr[i - 21:i - 1]
        if len(r5) == 5 and len(r20) == 20 and r20.std() > 0:
            ratio = r5.std() / r20.std()
            if ratio >= 1.3: add("RV-EXP-F", d, sg); add("RV-EXP-R", d, -sg)
            if ratio <= .7: add("RV-CON-F", d, sg); add("RV-CON-R", d, -sg)
    # m098
    a, b = f["dd_hi"] <= -.03, f["up_lo"] >= .03
    if a and not b: add("PB-REB", d, 1); add("PB-CON", d, -1)
    if b and not a: add("PB-REB", d, -1); add("PB-CON", d, 1)
    # m099
    c = f["last"]; L = round(c / 10) * 10
    if L > 0 and abs(c / L - 1) <= .004 and c != L:
        s_ = -1 if c < L else 1   # BOUNCE: 아래면 숏 위면 롱
        add("RND-BOUNCE", d, s_); add("RND-BREAK", d, -s_)

rng = np.random.default_rng(31)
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
