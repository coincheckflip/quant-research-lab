# -*- coding: utf-8 -*-
"""e2_six.py — 트랙 E2-6 추세 속 반 되돌림(롱·숏) / E2-7 라벨 근접 탐색. 숫자·정의는 queue_m.md 'E2 추가' 절 + e2_lab.py 머리말의 E2-6 문장 그대로(결과 보기 전 고정, 2026-10-13).
[더한 정의] 숏은 가격 부호 반전(고↔저)으로 같은 코드. 되돌림 조건에서 '다리 크기 %' 는 |L| 기준. 되돌림 구간 최고 고가가 H 를 넘으면 그 H 는 버림. 청산 목표(RT)가 진입가+0.1% 이하면 그 매매는 건너뜀. 하루 최대 2회(포지션 있는 동안 신호 건너뜀).
 E2-7: 라벨 A(2026-10-13 11:40 ET 롱) 하나만 확인 가능(라벨 B 13:30 ET 는 데이터 13:07 ET 까지라 불가). 본보기 = 신호 직전 24개 5분봉(종가를 구간 최고·최저로 0~1) + 거래량÷직전 20일 같은 시각 평균 24개. 유클리드 거리 하위 1% 중 날마다 최소 거리 1개 → 다음 봉 시가 롱, 손절 2%·익절 3%·15:55. 라벨 날 제외. 라벨 1개 → 판정 아님(참고표).
"""
# -*- coding: utf-8 -*-

import sys, json
from datetime import date
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "engine")); sys.path.insert(0, str(Path(__file__).parent))
from engine import data as ED, parts as PARTS
MODE = sys.argv[1] if len(sys.argv) > 1 else "x"
A_END, B_END, LAST_FULL = date(2025, 9, 30), date(2026, 9, 22), date(2026, 10, 13)
COST = 0.0008
days = ED.build(end=None, verbose=False)
def per(d): return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")

def stat(r):
    r = np.asarray(r, float)
    if not len(r): return "0회"
    st = cur = 0
    for v in r:
        cur = cur + 1 if v <= 0 else 0; st = max(st, cur)
    return f"{len(r)}회 {np.mean(r>0):.0%} {r.mean()*100:+.2f}% (연패 {st})"
def acct(r, lev):
    r = np.asarray(r, float)
    if not len(r): return "-"
    eq = np.cumprod(np.maximum(0, 1 + lev * r)); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
    return f"×{eq[-1]:.2f} 낙폭 {((eq/pk-1).min())*100:.0f}%"
def row(label, tr):
    """tr = [(date, side, ret)]"""
    return f"{label}: 앞 {stat([t[2] for t in tr if per(t[0]) == '앞'])} | 뒤 {stat([t[2] for t in tr if per(t[0]) == '뒤'])} | 새 {stat([t[2] for t in tr if per(t[0]) == '새'])}"

# ── 1분봉 시뮬 (부호 s, 손절가, 모드)
def sim1(D, j, s, stop, mode, e, extra=None):
    """반환 (수익률(비용 포함), 청산 1분 인덱스, 사유)"""
    n = len(D.m); half = None; lastj = n - 1
    for q in range(j, n):
        if mode == 'HB' and extra is not None and extra[1].get('half') is not None: half = extra[1]['half']
        if D.m[q] >= 385: return fin(half, s * (D.o[q] / e - 1)) - COST, q, "EOD"
        lo, hi = D.l[q], D.h[q]
        if (lo <= stop) if s > 0 else (hi >= stop):
            px = stop if q == j else (min(D.o[q], stop) if s > 0 else max(D.o[q], stop))
            return fin(half, s * (px / e - 1)) - COST, q, "STOP"
        if mode in ("TP3", "TP5", "HV", "TP3_120") and half is None:
            tp = {"TP3": .03, "TP5": .05, "HV": .03, "TP3_120": .03}[mode]
            tgt = e * (1 + s * tp)
            if (hi >= tgt) if s > 0 else (lo <= tgt):
                if mode == "HV": half = tp * 0.5     # 절반 익절 고정, 나머지 계속
                else: return s * (tgt / e - 1) - COST, q, "TP"
        if mode == "TP3_120" and D.m[q] >= D.m[j] + 120: return s * (D.o[q] / e - 1) - COST, q, "T120"
        if mode == "RT" and extra is not None:
            tgt = extra
            if (hi >= tgt) if s > 0 else (lo <= tgt): return s * (tgt / e - 1) - COST, q, "RT"
        if mode in ("HV",) and half is not None and (D.m[q] + 1) % 5 == 0:
            i5 = D.m[q] // 5
            if i5 < len(D.b5["vw"]) and (D.c[q] < D.b5["vw"][i5] if s > 0 else D.c[q] > D.b5["vw"][i5]):
                return fin(half, s * (D.c[q] / e - 1)) - COST, q, "VW"
        if mode == "HB" and extra is not None:
            hb_level, st = extra
            if st.get("half") is None and ((hi >= hb_level) if s > 0 else (lo <= hb_level)):
                st["half"] = s * (hb_level / e - 1) * 0.5
            if st.get("half") is not None and (D.m[q] + 1) % 5 == 0:
                i5 = D.m[q] // 5
                if i5 >= 3:
                    ref = D.b5["l"][i5 - 3:i5].min() if s > 0 else D.b5["h"][i5 - 3:i5].max()
                    if (D.c[q] < ref) if s > 0 else (D.c[q] > ref): return fin(st["half"], s * (D.c[q] / e - 1)) - COST, q, "TRAIL"
    return fin(half, s * (D.c[-1] / e - 1)) - COST, n - 1, "END"
def fin(half, r_rest):
    return r_rest if half is None else half + 0.5 * r_rest if half > 0.0 and False else (half + 0.5 * r_rest if half is not None else r_rest)


rng = np.random.default_rng(5)
def mirror(b, sg):
    if sg > 0: return b["o"], b["h"], b["l"], b["c"], b["vw"]
    return -b["o"], -b["l"], -b["h"], -b["c"], -b["vw"]
def scan6(D, sg):
    b = D.b5; n = len(b["m"]); op, hi, lo, cl, vw = mirror(b, sg); v = b["v"]; out = []
    for hI in range(3, n - 5):
        st = max(0, hI - 24)
        if hI - st < 3: continue
        iL = st + int(np.argmin(lo[st:hI])); L = lo[iL]; H = hi[hI]
        if hI - iL > 18 or iL >= hI or H < hi[iL:hI + 1].max() or (H - L) / abs(L) < 0.04: continue
        leg_v = v[iL:hI + 1].mean()
        for k in range(hI + 4, min(hI + 15, n - 1)):
            if hi[hI + 1:k + 1].max() > H: break
            P = lo[hI + 1:k].min(); p = hI + 1 + int(np.argmin(lo[hI + 1:k]))
            ret = (H - P) / (H - L)
            if not (0.38 <= ret <= 0.62): continue
            if not np.all(cl[hI + 1:k + 1] > vw[hI + 1:k + 1]): break
            if v[hI + 1:k].mean() > 0.8 * leg_v: continue
            if not (k > p and cl[k] > op[k] and cl[k] > hi[k - 1] and cl[k] >= H - 0.62 * (H - L) and cl[k] > vw[k]): continue
            if not (30 <= b["m"][k] <= 330): continue
            out.append((k, H, L, P)); break
    seen = set(); res = []
    for x in sorted(out):
        if x[0] in seen: continue
        seen.add(x[0]); res.append(x)
    return res
def clip_d(e, stop):
    return min(max(abs(e - stop) / e, 0.01), 0.03)
allsig = {"RT": [], "TP3": [], "HB": []}; sig_info = []
for D in days:
    if D.d > LAST_FULL and D.d != date(2026, 10, 13): continue
    for sg in (1, -1):
        for (k, H, L, P) in scan6(D, sg):
            sig_info.append((D, sg, k, H, L, P))
cnt_day = {}
tr6 = {m: [] for m in allsig}; used = []
for D, sg, k, H, L, P in sorted(sig_info, key=lambda x: (x[0].d, x[2])):
    b = D.b5
    jk = int(np.searchsorted(D.m, int(b["m"][k]) + 5))
    if jk >= len(D.m): continue
    key = (D.d, sg)
    # 하루 최대 2회: 같은 날 이미 2번이면 건너뜀 / 포지션 중 건너뜀(RT 기준 청산 시각으로 판단)
    if cnt_day.get(D.d, 0) >= 2: continue
    if any(u[0] == D.d and u[1] > jk for u in used): continue
    e = D.o[jk]
    P_o = P if sg > 0 else -P; H_o = H if sg > 0 else -H
    stop_px = P_o * (1 - 0.002) if sg > 0 else P_o * (1 + 0.002)
    dist = clip_d(e, stop_px); stop = e * (1 - sg * dist)
    tgt = H_o * 0.999 if sg > 0 else H_o * 1.001           # 롱: H−0.1%, 숏(H_o 는 다리의 저점): L+0.1%
    if (tgt - e) * sg <= e * 0.001: continue
    rr = sim1(D, jk, sg, stop, "RT", e, extra=tgt)
    used.append((D.d, rr[1])); cnt_day[D.d] = cnt_day.get(D.d, 0) + 1
    r3 = sim1(D, jk, sg, stop, "TP3", e)
    hb_level = H_o
    rh = sim1(D, jk, sg, stop, "HB", e, extra=(hb_level, {}))
    if D.d <= LAST_FULL:
        tr6["RT"].append((D.d, sg, rr[0])); tr6["TP3"].append((D.d, sg, r3[0])); tr6["HB"].append((D.d, sg, rh[0]))
    else:
        print(f"라벨 B 후보 점검 날({D.d}) E2-6 신호: {'롱' if sg>0 else '숏'} 봉 {int(b['m'][k])//60+9}:{(int(b['m'][k])+30)%60:02d} ET 진입 {e:.2f} 손절 {stop:.2f} (13:07 ET 까지 RT {rr[0]*100:+.2f}% {rr[2]})")
nd = len([D for D in days if D.d <= LAST_FULL])
print(f"E2-6 신호(통계) 롱 {sum(1 for x in tr6['RT'] if x[1]>0)} / 숏 {sum(1 for x in tr6['RT'] if x[1]<0)} 일수 {nd} → 주당 {len(tr6['RT'])/nd*5:.2f}")
for m, tr in tr6.items():
    print("   " + row(f"E2-6 {m}", tr))
    print("      롱 " + stat([x[2] for x in tr if x[1] > 0]) + " | 숏 " + stat([x[2] for x in tr if x[1] < 0]))
    print("      2/3/4/5배: " + " ".join(f"{L}배 {acct([x[2] for x in tr], L)}" for L in (2, 3, 4, 5)))
# ② 와 겹치는 날
pbd = set()
for D in days:
    if PARTS.ENTRIES["PB2"](D): pbd.add(D.d)
ov = [x for x in tr6["TP3"] if x[0] in pbd]; nov = [x for x in tr6["TP3"] if x[0] not in pbd]
print(f"   ② 와 같은 날 TP3: {stat([x[2] for x in ov])} | ② 없는 날: {stat([x[2] for x in nov])}")
# 무작위 기준선: 같은 날·같은 방향 반복이 아니라 '같은 시각(진입 분)·같은 손절·익절 거리, 방향 동전' — TP3 판 기준
def base_r(D, sg, jk, dist):
    out = []
    for s2 in (1, -1):
        e = D.o[jk]; out.append(sim1(D, jk, s2, e * (1 - s2 * dist), "TP3", e)[0])
    return out
bl = []
for D, sg, k, H, L, P in sorted(sig_info, key=lambda x: (x[0].d, x[2])):
    if D.d > LAST_FULL: continue
    jk = int(np.searchsorted(D.m, int(D.b5["m"][k]) + 5))
    if jk >= len(D.m): continue
    P_o = P if sg > 0 else -P; e = D.o[jk]
    st_ = P_o * (1 - 0.002) if sg > 0 else P_o * (1 + 0.002)
    bl.append(base_r(D, sg, jk, clip_d(e, st_)))
bl = np.array(bl); sims = [np.mean(bl[np.arange(len(bl)), rng.integers(0, 2, len(bl))]) for _ in range(300)]
act = np.mean([x[2] for x in tr6["TP3"]]) if tr6["TP3"] else float("nan")
print(f"   TP3 기준선(같은 진입 시각·손절 거리, 방향 동전; 신호 중복 날 포함 {len(bl)}개): 평균 {np.mean(sims)*100:+.2f}% 95선 {np.percentile(sims,95)*100:+.2f}% | 실제 TP3 평균 {act*100:+.2f}%")
# ── E2-7
prof = {}
Dl = [D for D in days]
vols = {D.d: D.b5["v"] for D in Dl}
order = [D.d for D in Dl]
def feat(i_day, k):
    D = Dl[i_day]; b = D.b5
    if k < 24 or k >= len(b["m"]): return None
    c = b["c"][k - 24:k]; lo, hi = c.min(), c.max()
    if hi <= lo: return None
    prev = [vols[order[q]] for q in range(max(0, i_day - 20), i_day) if len(vols[order[q]]) > k]
    if len(prev) < 10: return None
    base = np.mean([p[k - 24:k] for p in prev], axis=0)
    if np.any(base <= 0): return None
    return np.r_[(c - lo) / (hi - lo), b["v"][k - 24:k] / base]
labd = [i for i, D in enumerate(Dl) if D.d == date(2026, 10, 13)]
if labd:
    D = Dl[labd[0]]; kA = int(np.searchsorted(D.b5["m"], 125))       # 11:35 ET 봉(신호 봉) 인덱스 → 직전 24봉
    lab = feat(labd[0], kA + 1) if False else feat(labd[0], kA)
    print("E2-7 본보기(라벨 A) 생성:", lab is not None, "신호 봉 인덱스", kA)
    dist_all = []
    for i, Dd in enumerate(Dl):
        if Dd.d >= date(2026, 10, 13) or i < 20: continue
        for k in range(24, len(Dd.b5["m"]) - 1):
            if not (30 <= Dd.b5["m"][k] <= 330): continue
            f = feat(i, k)
            if f is None: continue
            dist_all.append((np.linalg.norm(f - lab), i, k))
    dist_all.sort(); cut = max(1, len(dist_all) // 100)
    best = {}
    for dd, i, k in dist_all[:cut]:
        if i not in best or dd < best[i][0]: best[i] = (dd, k)
    tr7 = []
    for i, (dd, k) in sorted(best.items()):
        Dd = Dl[i]; jk = int(np.searchsorted(Dd.m, int(Dd.b5["m"][k]) + 5))
        if jk >= len(Dd.m): continue
        e = Dd.o[jk]; r = sim1(Dd, jk, 1, e * 0.98, "TP3", e)[0]
        tr7.append((Dd.d, 1, r))
    print(f"E2-7 비슷한 자리 (거리 하위 1% = {cut}개 중 날마다 1개, 라벨 날 제외): {len(tr7)}회 (연 {len(tr7)/ (nd/252):.1f}회)")
    print("   " + row("E2-7 롱 손절2%·익절3%", tr7))
    print("   2/3/4/5배: " + " ".join(f"{L}배 {acct([x[2] for x in tr7], L)}" for L in (2, 3, 4, 5)))
json.dump({"e26": {m: [(str(x[0]), x[1], x[2]) for x in v] for m, v in tr6.items()}, "e27": [(str(x[0]), x[1], x[2]) for x in tr7] if labd else [], "ndays": nd}, open(ROOT / "research/s_out" / f"e2b_{MODE}.json", "w"))
