# -*- coding: utf-8 -*-
"""n_late.py (m022) — 장 후반 쏠림 소탐색. 숫자는 결과 보기 전 고정(2026-10-12):
진입 T(개장 후 분) ∈ {150,180,210,240,270,295}(12:00~14:25 ET), 하루 첫 신호, 다음 분 시가.
규칙: A30 최근30분 |r|≥1.0% · A60 최근60분 |r|≥1.5% · C 시가→T |r|≥2.0% · D 당일범위 상/하 15% 안(상단=숏/하단=롱이 '반대', 반대방향=따라) · E VWAP거리 ≥1.0%. 각각 따라(F)/반대(R).
청산 (TP,SL): (1,1.5)(2,2)(1,3)% , 15:55 강제, 같은 분 둘 다면 손절. 비용 0.08%. 무작위 기준선: 같은 진입에 방향 동전 5회.
판정: 앞(~2025-09-30)·뒤(~2026-09-22) 둘 다 평균>0 · 각 20회+ ; 기준선 95선 위여야 의미."""
import sys
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import own_lab as L0
COST = 0.0008; A_END, B_END = L0.A_END, L0.B_END
days = L0.load()
TS = [150, 180, 210, 240, 270, 295]; EX = [(.01, .015), (.02, .02), (.01, .03)]
RULES = ["A30", "A60", "C", "D", "E"]

def at(x, t):  # 분 t 시작 인덱스
    return int(np.searchsorted(x["m"], t))

def sim(x, j, s, tp, sl):
    e = x["o"][j]; stp = e * (1 - s * sl); tgt = e * (1 + s * tp)
    for k in range(j, len(x["m"])):
        if x["m"][k] >= 385: return s * (x["o"][k] / e - 1) - COST
        h, l = x["h"][k], x["l"][k]
        if (l <= stp) if s > 0 else (h >= stp): return -sl - COST
        if (h >= tgt) if s > 0 else (l <= tgt): return tp - COST
    return s * (x["c"][-1] / e - 1) - COST

def sig(x, T, r):  # +1/-1/0 : '따라' 방향 기준(추세 쪽)
    j = at(x, T)
    if j >= len(x["m"]) or x["m"][j] > T + 3: return None, 0
    c = x["c"]; pc = c[j - 1]
    if r in ("A30", "A60"):
        w = 30 if r == "A30" else 60; k = at(x, T - w)
        v = pc / c[k - 1 if k > 0 else 0] - 1; th = .01 if r == "A30" else .015
        return j, (1 if v >= th else -1 if v <= -th else 0)
    if r == "C":
        v = pc / x["o"][0] - 1; return j, (1 if v >= .02 else -1 if v <= -.02 else 0)
    hi, lo = x["h"][:j].max(), x["l"][:j].min()
    if r == "D":
        if hi <= lo: return j, 0
        p = (pc - lo) / (hi - lo); return j, (1 if p >= .85 else -1 if p <= .15 else 0)
    tp_ = (x["h"][:j] + x["l"][:j] + x["c"][:j]) / 3; vw = (tp_ * x["v"][:j]).sum() / max(x["v"][:j].sum(), 1)
    v = pc / vw - 1; return j, (1 if v >= .01 else -1 if v <= -.01 else 0)

dts = [x["d"] for x in days]
def seg(rs, ds):
    ds = np.array(ds); a = np.array(rs)
    out = []
    for m in (ds <= A_END, (ds > A_END) & (ds <= B_END)):
        out.append((int(m.sum()), a[m].mean() if m.sum() else np.nan))
    return out
rng = np.random.default_rng(20261012)
def main():
    res = []; basemax = []
    for T in TS:
        for r in RULES:
            S = [sig(x, T, r) for x in days]
            for mode in ("F", "R"):
                for ei, (tp, sl) in enumerate(EX):
                    rs, ds = [], []
                    for x, (j, s) in zip(days, S):
                        if s == 0 or j is None: continue
                        rs.append(sim(x, j, s if mode == "F" else -s, tp, sl)); ds.append(x["d"])
                    if len(rs) < 40: continue
                    (na, ma), (nb, mb) = seg(rs, ds)
                    res.append((T, r, mode, tp, sl, na, ma, nb, mb))
    # 무작위 기준선: 같은 진입(신호 있는 날)에서 방향 동전
    for seed in range(5):
        g = np.random.default_rng(seed); best = -9
        for T in TS:
            for r in RULES:
                S = [sig(x, T, r) for x in days]
                for tp, sl in EX:
                    rs, ds = [], []
                    for x, (j, s) in zip(days, S):
                        if s == 0 or j is None: continue
                        rs.append(sim(x, j, int(g.choice([-1, 1])), tp, sl)); ds.append(x["d"])
                    if len(rs) < 40: continue
                    (na, ma), (nb, mb) = seg(rs, ds)
                    if na >= 20 and nb >= 20: best = max(best, min(ma, mb))
        basemax.append(best)
    ok = [t for t in res if t[5] >= 20 and t[7] >= 20]
    pas = [t for t in ok if t[6] > 0 and t[8] > 0]
    print(f"조합 {len(res)} (표본 20+ {len(ok)}) 둘 다>0 {len(pas)} ({100*len(pas)/max(len(ok),1):.1f}%)")
    print("무작위 기준선 5회 최고 min(앞,뒤):", " ".join(f"{100*b:+.2f}%" for b in basemax))
    for t in sorted(pas, key=lambda t: -min(t[6], t[8]))[:12]:
        print(f"T={t[0]} {t[1]} {t[2]} TP{t[3]*100:g}/SL{t[4]*100:g}: 앞 {t[5]}회 {100*t[6]:+.2f}% · 뒤 {t[7]}회 {100*t[8]:+.2f}%")
    print("규칙·방향별 평균(앞/뒤):")
    for r in RULES:
        for mode in ("F", "R"):
            q = [t for t in ok if t[1] == r and t[2] == mode]
            if q: print(f"  {r}-{mode}: 앞 {100*np.mean([t[6] for t in q]):+.2f}% 뒤 {100*np.mean([t[8] for t in q]):+.2f}% ({len(q)}조합)")

if __name__ == "__main__": main()
