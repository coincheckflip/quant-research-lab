# -*- coding: utf-8 -*-
"""n_r30.py — m092~m095 장 후반(12:00 ET 진입) 새 부품 4개 (숫자 결과 보기 전 고정, 2026-10-13). 청산 E1~E3·비용 0.08%·하루 1번·같은 분 손절 우선 = n_r15. 진입 = 12:00 시가(12:00 이전 완성 봉만 사용).
공통: am = 09:30 시가→11:59 종가. 문턱의 '직전 N일' 은 오늘 제외 과거 값. F=신호 방향 따라 / R=반대. 우연 기준선: 같은 기간·같은 매매 수·같은 롱숏 수를 아무 날 12:00 에서 무작위 2000회.
m092 LATE (오전 고저점 시각): 1분 종가열에서 오전 최고 종가 시각 ≥ 11:00 이고 11:59 종가가 그 최고의 0.5% 안이고 am ≥ +1% → 상승 신호 / 최저 시각 ≥ 11:00 & 최저의 0.5% 안 & am ≤ −1% → 하락 신호. F/R.
m093 ER (효율비): 5분봉 종가열(시가 포함) ER = |끝−시작| / Σ|변화|. 문턱 = 직전 60거래일 ER 의 80분위(HI) / 20분위(LO), 30일 미만이면 쉼. HI & |am|≥1.0% → am 방향 F/R. LO & |am|≥1.5% → F/R.
m094 GAPFAIL (갭 실패): gap = 시가/전일종가−1, |gap|≥1.5%, x = 09:59 종가/시가−1 이 갭 반대 부호이고 |x|≥0.7% → GF-1 = x 방향(갭 반대 계속) / GF-2 = 갭 방향 복귀.
m095 VWAPX (오전 VWAP 교차): 09:30 누적 VWAP(전형가×거래량), 5분봉 종가가 VWAP 위/아래 바뀐 횟수 cross. dev = 11:59 종가/VWAP−1. 휩쏘: cross≥6 & |dev|≥0.5% → X-F(VWAP 위면 롱) / X-R(VWAP 쪽 복귀). 깨끗한 추세: cross≤1 & |dev|≥0.8% → C-F / C-R.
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
    c = am_.close.to_numpy(float); t = am_.t.to_numpy(int)
    f = dict(am=last / o0 - 1, o0=o0, last=last)
    # LATE
    ih, il = int(c.argmax()), int(c.argmin())
    f["hi_t"], f["lo_t"] = t[ih], t[il]; f["near_hi"] = last >= c.max() * .995; f["near_lo"] = last <= c.min() * 1.005
    # ER on 5-min closes
    g = am_.assign(b=(am_.t // 5)).groupby("b")
    c5 = g.close.last().to_numpy(float); ser = np.concatenate([[o0], c5])
    sd = np.abs(np.diff(ser)).sum(); f["er"] = abs(ser[-1] - ser[0]) / sd if sd > 0 else 0
    # gap fail
    p = am_[am_.t == 599]
    f["x"] = float(p.close.iloc[0]) / o0 - 1 if not p.empty else None
    f["gap"] = o0 / D["pc"] - 1
    # VWAP cross
    tp = (am_.high + am_.low + am_.close) / 3 * am_.volume
    vw = tp.cumsum() / am_.volume.cumsum().replace(0, np.nan)
    am2 = am_.assign(vw=vw.values)
    last5 = am2.groupby(am2.t // 5).agg(c=("close", "last"), v=("vw", "last"))
    sg = np.sign(last5.c.values - last5.v.values); sg = sg[sg != 0]
    f["cross"] = int((np.diff(sg) != 0).sum()) if len(sg) > 1 else 0
    f["dev"] = last / float(vw.iloc[-1]) - 1 if vw.iloc[-1] == vw.iloc[-1] else None
    return f


F = {}
for D in days:
    f = feats(D)
    if f is not None: F[D["d"]] = f
order = [D["d"] for D in days if D["d"] in F]
# 하루 결과 캐시
RS = {}
for D in days:
    if D["d"] not in F: continue
    for s in (1, -1):
        for ex in R15.EXITS:
            v = R15.trade(D["rth"], 720, s, ex)
            if v is not None: RS[(D["d"], s, ex)] = v

cells = {}   # name -> list (d, s)


def add(name, d, s):
    cells.setdefault(name, []).append((d, s))


for i, d in enumerate(order):
    f = F[d]
    # m092
    if f["hi_t"] >= 660 and f["near_hi"] and f["am"] >= .01: add("LATE-F", d, 1); add("LATE-R", d, -1)
    if f["lo_t"] >= 660 and f["near_lo"] and f["am"] <= -.01: add("LATE-F", d, -1); add("LATE-R", d, 1)
    # m093
    past = [F[order[j]]["er"] for j in range(max(0, i - 60), i)]
    if len(past) >= 30:
        hi, lo = np.percentile(past, 80), np.percentile(past, 20)
        sg = int(np.sign(f["am"]))
        if f["er"] >= hi and abs(f["am"]) >= .01: add("ER-HI-F", d, sg); add("ER-HI-R", d, -sg)
        if f["er"] <= lo and abs(f["am"]) >= .015: add("ER-LO-F", d, sg); add("ER-LO-R", d, -sg)
    # m094
    g, x = f["gap"], f["x"]
    if x is not None and abs(g) >= .015 and np.sign(x) == -np.sign(g) and abs(x) >= .007:
        add("GF-1", d, int(np.sign(x))); add("GF-2", d, int(np.sign(g)))
    # m095
    dv = f["dev"]
    if dv is not None:
        sg = int(np.sign(dv))
        if f["cross"] >= 6 and abs(dv) >= .005: add("X-F", d, sg); add("X-R", d, -sg)
        if f["cross"] <= 1 and abs(dv) >= .008: add("C-F", d, sg); add("C-R", d, -sg)

rng = np.random.default_rng(30)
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
