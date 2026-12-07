# -*- coding: utf-8 -*-
"""tf_lab.py — 트랙 TF: 규칙 × 봉 크기(5·15·60·240분) 나눠 보기 중 ②(엔진 PB2)·E2-4. 숫자는 결과 보기 전 고정(2026-10-14, queue_add_20261014.md '트랙 TF' 그대로).
실행: own_lab_s.py soxx|soxl tools/tf_lab.py  (soxx = SOXX×3 합성 1분봉: % 문턱은 SOXL 숫자 그대로)
봉 크기 T: 정규장 1분봉을 09:30 기준 T분 묶음(마지막 봉은 남는 분만큼 짧음). 신호는 '완성된 봉'만, 진입 = 신호 봉 끝 다음 분 시가, 시각 제한·청산은 분 기준 그대로(15:55 강제, 진입 ≤ 15:30).
봉 '수'로 정의된 숫자는 그대로(② n_above=3봉, E2-4 12봉 연속·거래량 직전 6봉 평균). 손절·익절 % 그대로.
 ②: M.pull_at(봉 목록, VWAP, i, s, RULE{t0=30,t1=150분}) 그날 방향별 첫 신호 → 더 이른 쪽 → 시장가 체결, BAR2 손절(신호 봉 끝, 1.5~2.5%), 청산 TP3_120. 5분봉 결과는 e2_lab 의 ②와 같아야 함(재현 점검).
   [결과 보기 전 더한 변형 1개] ②w = 60분봉에서만 신호 창을 t1=330분(15:00 ET)으로 넓힌 것(분 기준 창 150 에서는 60분봉 신호가 구조상 0 이라서). 240분봉은 하루 2봉이라 n_above=3 불가 → 판정 불가.
 E2-4: e2_lab 의 scan_e24 를 봉 크기 T 로(12봉 연속 VWAP 위 뒤 처음 아래 마감한 a, 이후 신호 봉 시작 30~300분, i≥6, 아랫꼬리≥40%, 거래량≥6봉 평균×1.5, 양봉) → 하루 1회 롱. 손절 = 신호 봉 저가 −0.2%, 1~3%. 청산 TP3(대표)·TP5·HV(HV 의 VWAP 판정은 5분봉 그대로).
 무작위 기준선: 같은 진입 시각·같은 손절 거리·익절에서 방향만 동전(2,000회) → 평균의 95선. 판정 칸: 앞·뒤 모두 평균>0, 각 20회+, 각 기간 95선 위.
 점검: 신호 봉 시작 시각(ET 시)별 평균 표(미래 정보 버그 확인용).
"""
import sys, json
from datetime import date
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "engine")); sys.path.insert(0, str(Path(__file__).parent))
_src = open(ROOT / "research/tools/e2_lab.py", encoding="utf-8").read()
_src = _src.split("# ── ② 매매")[0].replace("days = ED.build(end=None, verbose=False)", "days = ED.build(end=None, verbose=False, tfs=(5, 15, 60, 240))")
exec(_src, globals())          # ED, P, M?, days, per, sim1, fin, stat, row, COST, A_END, B_END, LAST_FULL, acct
import soxl_monitor as M
MODE_TAG = sys.argv[1] if len(sys.argv) > 1 else "x"
TS = (5, 15, 60, 240)
rng = np.random.default_rng(14)
nd = {"앞": sum(1 for D in days if D.d <= A_END), "뒤": sum(1 for D in days if A_END < D.d <= B_END), "새": sum(1 for D in days if D.d > B_END)}


def fillT(D, bm, T):
    m0 = int(bm) + T
    if m0 > ED.LAST_ENTRY_M: return None
    j = int(np.searchsorted(D.m, m0))
    if j >= len(D.m): return None
    return j, float(D.o[j])


def sig_pb2(D, T, t1):
    b, bl = D.bars[T]
    if len(b["m"]) < 5: return {}
    vw = list(b["vw"]); rule = dict(M.RULE, t0=30, t1=t1)
    out = {}
    for i in range(1, len(b["m"]) - 1):
        m = int(b["m"][i])
        if m < 30 or m > 330: continue
        for s in (1, -1):
            if s in out: continue
            ref = M.pull_at(bl, vw, i, s, rule)
            if ref is not None: out[s] = (i, ref)
        if len(out) == 2: break
    return out


def trades_pb2(T, t1):
    tr = []
    for D in days:
        if D.d > LAST_FULL: continue
        sg = sig_pb2(D, T, t1)
        if not sg: continue
        s = min(sg, key=lambda k: sg[k][0]); i, ref = sg[s]
        b = D.bars[T][0]
        f = fillT(D, b["m"][i], T)
        if f is None: continue
        j, e = f
        sd = P.stop_sd(D, 0, s, e, ref, "BAR2")
        if sd is None: continue
        stop = e * (1 - s * sd)
        r, q, why = sim1(D, j, s, stop, "TP3_120", e)
        ra = sim1(D, j, -s, e * (1 + s * sd), "TP3_120", e)[0]
        tr.append(dict(d=D.d, s=s, r=r, alt=ra, h=(int(b["m"][i]) + 570) // 60, sd=sd))
    return tr


def scan_e24T(D, T):
    b = D.bars[T][0]; n = len(b["m"]); vw = b["vw"]
    run = 0; reached = False; a = None
    for i in range(n):
        if b["c"][i] > vw[i]:
            run += 1
            if run >= 12: reached = True
        else:
            if reached and a is None: a = i
            run = 0
        if a is not None and i > a and 30 <= b["m"][i] <= 300 and i + 1 < n:
            rg = b["h"][i] - b["l"][i]
            if rg <= 0 or i < 6: continue
            lw = (min(b["o"][i], b["c"][i]) - b["l"][i]) / rg
            if lw >= 0.4 and b["v"][i] >= 1.5 * b["v"][i - 6:i].mean() and b["c"][i] > b["o"][i]:
                return i
    return None


def trades_e24(T, mode):
    tr = []
    for D in days:
        if D.d > LAST_FULL: continue
        i = scan_e24T(D, T)
        if i is None: continue
        b = D.bars[T][0]
        f = fillT(D, b["m"][i], T)
        if f is None: continue
        j, e = f
        dist = min(max(abs(e - b["l"][i] * (1 - 0.002)) / e, 0.01), 0.03)
        r = sim1(D, j, 1, e * (1 - dist), mode, e)[0]
        ra = sim1(D, j, -1, e * (1 + dist), mode, e)[0]
        tr.append(dict(d=D.d, s=1, r=r, alt=ra, h=(int(b["m"][i]) + 570) // 60, sd=dist))
    return tr


def cell(tr, label):
    res = {}
    for p in ("앞", "뒤", "새"):
        x = [t for t in tr if per(t["d"]) == p]
        n = len(x)
        if not n: res[p] = dict(n=0); continue
        v = np.array([t["r"] for t in x]); al = np.array([[t["r"], t["alt"]] for t in x])
        r = dict(n=n, win=float((v > 0).mean()), mean=float(v.mean()), wk=n / max(1, nd[p]) * 5, longs=int(sum(1 for t in x if t["s"] > 0)))
        if n >= 5:
            sel = rng.integers(0, 2, (2000, n)); mm = al[np.arange(n), sel].mean(axis=1)
            r["p95"] = float(np.percentile(mm, 95)); r["above"] = bool(v.mean() > r["p95"])
        st = cur = 0
        for q in v:
            cur = cur + 1 if q <= 0 else 0; st = max(st, cur)
        r["streak"] = st
        res[p] = r
    ok = all(res[p].get("n", 0) >= 20 and res[p].get("mean", -1) > 0 and res[p].get("above", False) for p in ("앞", "뒤"))
    res["formal"] = bool(ok)
    hrs = {}
    for t in tr: hrs.setdefault(t["h"], []).append(t["r"])
    res["hours"] = {str(h): (len(v), float(np.mean(v))) for h, v in sorted(hrs.items())}
    return res


out = {}
# 5분봉 재현 점검: 엔진 ② 와 일치?
chk = trades_pb2(5, 150)
print(f"[재현 점검] ② 5분봉 {len(chk)}회 평균 {np.mean([t['r'] for t in chk])*100:+.3f}% (e2_lab 기준: 엔진 ② 154회 안팎, 앞·뒤·새 구분은 아래 표)")
for T in TS:
    c = cell(trades_pb2(T, 150), f"②{T}")
    out[f"②|{T}"] = c
    print(f"② {T}분봉: " + " | ".join(f"{p} {c[p]['n']}회" + (f" 승률 {c[p]['win']:.0%} 평균 {c[p]['mean']*100:+.2f}% 연패{c[p]['streak']} 주당{c[p]['wk']:.2f} 롱{c[p]['longs']}/{c[p]['n']} 95선{c[p].get('p95',float('nan'))*100:+.2f}%" if c[p]['n'] else "") for p in ("앞", "뒤", "새")) + f" → 형식통과 {c['formal']}")
c = cell(trades_pb2(60, 330), "②w60")
out["②w|60"] = c
print(f"②w 60분봉(신호 창 15:00 ET 까지): " + " | ".join(f"{p} {c[p]['n']}회" + (f" 승률 {c[p]['win']:.0%} 평균 {c[p]['mean']*100:+.2f}% 주당{c[p]['wk']:.2f} 95선{c[p].get('p95',float('nan'))*100:+.2f}%" if c[p]['n'] else "") for p in ("앞", "뒤", "새")) + f" → 형식통과 {c['formal']}")
for mode in ("TP3", "TP5", "HV"):
    for T in TS:
        c = cell(trades_e24(T, mode), f"E24{mode}{T}")
        out[f"E2-4 {mode}|{T}"] = c
        print(f"E2-4 {mode} {T}분봉: " + " | ".join(f"{p} {c[p]['n']}회" + (f" 승률 {c[p]['win']:.0%} 평균 {c[p]['mean']*100:+.2f}% 연패{c[p]['streak']} 주당{c[p]['wk']:.2f} 95선{c[p].get('p95',float('nan'))*100:+.2f}%" if c[p]['n'] else "") for p in ("앞", "뒤", "새")) + f" → 형식통과 {c['formal']}")
print("== 신호 봉 시작 시각(ET 시)별 평균 (점검; ② 와 E2-4 TP3)")
for key in ("②|5", "②|15", "②|60", "E2-4 TP3|5", "E2-4 TP3|15"):
    print(f"  {key}: " + " ".join(f"{h}h:{v[1]*100:+.2f}%({v[0]})" for h, v in out[key]["hours"].items()))
json.dump(out, open(ROOT / "research/s_out" / f"tf_lab_{MODE_TAG}.json", "w"), default=float)
