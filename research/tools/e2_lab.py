# -*- coding: utf-8 -*-
"""e2_lab.py — 트랙 E2: ② '힘 빠진 눌림' 거르기(E2-1~3) · 가짜 이탈 회복 롱(E2-4,5) · 추세 속 반 되돌림(E2-6) · 라벨 근접(E2-7). 숫자 = queue_m.md 'E2' 절 그대로(결과 보기 전 고정, 2026-10-13).
own_lab_s.py soxx|soxl 로 실행(soxx = SOXX×3 합성 1분봉: % 문턱은 SOXL 기준 숫자 그대로 = SOXX 문턱 ÷3). 5분봉 = 엔진 D.b5, 1분봉 = D.m/o/h/l/c/v/vw1.
[결과 보기 전 더한 정의]
 K = tH 이후(tH 제외) 신호 봉 전(신호 봉 제외)까지 봉 수 = i5−iH−1(최소 0). R = 그 봉들 중 고가 ≥ H×0.995 인 봉 수. 숏은 저점·tL 로 대칭(지표 'H' = 그날 최저 저가).
 ② = 엔진 PB2 (시장가·BAR2 손절·TP3_120, n_r3 와 같은 틀), 매매당 수익률 = R×손절폭(비용 0.08% 포함). 그날 정규장 마지막 봉이 미완성인 2026-10-13 은 통계에서 빼고 사례로만.
 E2-3: 진입 5분봉(첫 봉) 몸통 ≤ 범위 25% 이고 둘째 봉이 불리한 방향 봉 + 거래량 ≥ 직전 6봉 평균×1.3 → 둘째 봉 종가 청산(그 사이 원래 손절·익절 닿으면 원래대로).
 E2-4: 그날 5분봉 종가가 VWAP 위에 12봉 연속(60분) 있은 뒤 처음 VWAP 아래로 마감한 봉 a 이후, 신호 봉 k>a(시작 10:00~14:30 ET): 아랫꼬리 ≥ 범위 40% · 거래량 ≥ 직전 6봉 평균×1.5 · 양봉 → 다음 봉 시가 롱.
   손절 = 신호 봉 저가 −0.2%, 진입가 대비 1~3% 로 자름. 청산 3가지: TP3(익절 3%) / TP5(익절 5%) / HV(+3% 에서 절반, 나머지는 5분봉 종가 < VWAP 이면 청산). 15:55 강제. 하루 1회.
 E2-5: E2-4 와 같은 신호 중 그날 ② 가 손절로 끝난 시각 뒤 12봉 안인 것.
 E2-6: 다리 L→H(H 의 앞 24봉 최저 L, H 가 L~H 구간 최고, 걸린 봉 ≤ 18, (H−L)/L ≥ 4%) · H 이후 4~14봉 · 되돌림 최저 P 가 다리의 38~62% · 되돌림 종가 VWAP 아래로 안 감 · 되돌림 평균 거래량 ≤ 다리 평균×0.8 ·
   신호 봉 = P 이후 처음 양봉이고 종가 > 직전 봉 고가, 종가 ≥ H−0.62×다리, 종가 > VWAP, 신호 10:00~15:00 → 다음 봉 시가 롱, 하루 최대 2회(포지션 동안 건너뜀). 손절 = P −0.2% (1~3% 로 자름).
   청산: RT(H −0.1% 재시험 익절) / TP3 / HB(H 넘으면 절반, 나머지 5분봉 종가가 직전 3봉 최저 아래면 청산). 15:55 강제. 숏은 부호 대칭.
 비용 0.08%. 반 청산은 비용 한 번. 레버리지 2·3·4·5배 계좌는 매매당 수익률×배수 복리.
"""
import sys, json
from datetime import date
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "engine")); sys.path.insert(0, str(Path(__file__).parent))
from engine import data as ED, parts as P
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

# ── ② 매매
pb = []     # dict
for D in days:
    sg = P.ENTRIES["PB2"](D)
    if not sg: continue
    s = min(sg, key=lambda k: sg[k][0]); i5, ref = sg[s]
    f = P.fill(D, i5, s, "MKT")
    if f is None: continue
    j, e = f
    sd = P.stop_sd(D, i5, s, e, ref, "BAR2")
    if sd is None: continue
    res = P.sim(D, j, e, s, sd, i5)
    if not res: continue
    r_orig = res["TP3_120"][0] * sd
    stop = e * (1 - s * sd)
    ro, qo, why = sim1(D, j, s, stop, "TP3_120", e)       # 자체 재현(점검용)
    pb.append(dict(D=D, d=D.d, s=s, i5=i5, j=j, e=e, sd=sd, r=r_orig, r_own=ro, q_own=qo, why=why))
full = [t for t in pb if t["d"] <= LAST_FULL]
print(f"② 매매 {len(full)}회 (미완성일 제외), 자체 재현 평균 {np.mean([t['r_own'] for t in full])*100:+.3f}% vs 엔진 {np.mean([t['r'] for t in full])*100:+.3f}% (일치 점검)")
case = [t for t in pb if t["d"] == date(2026, 10, 13)]
for t in case: print("사례 10-13 ②:", "롱" if t["s"] > 0 else "숏", f"i5={t['i5']} 진입 {t['e']:.2f} 손절폭 {t['sd']*100:.2f}%  → 10-13 데이터 13:07 ET 까지(미완성)")

# ── K, R
def KR(D, i5, s):
    b = D.b5
    hs = b["h"][:i5 + 1] if s > 0 else -b["l"][:i5 + 1]
    iH = int(np.argmax(hs)); H = hs[iH]
    K = max(0, i5 - iH - 1)
    seg = hs[iH + 1:i5]
    R = int(np.sum(seg >= H - abs(H) * 0.005)) if len(seg) else 0
    return K, R
for t in pb: t["K"], t["R"] = KR(t["D"], t["i5"], t["s"])
def kb(K): return "0~3" if K <= 3 else "4~6" if K <= 6 else "7~9" if K <= 9 else "10+"
def rb(R): return "0" if R == 0 else "1" if R == 1 else "2" if R == 2 else "3+"
print("== ② K(고점 이후 정체 봉 수) 구간별 승률·매매당 (TP3_120 틀, 앞/뒤/새 합계 | 앞 | 뒤)")
for lab in ("0~3", "4~6", "7~9", "10+"):
    sel = [t for t in full if kb(t["K"]) == lab]
    print(f"  K {lab}: 전체 {stat([t['r'] for t in sel])} | 앞 {stat([t['r'] for t in sel if per(t['d'])=='앞'])} | 뒤 {stat([t['r'] for t in sel if per(t['d'])=='뒤'])}")
print("== ② R(고점 재시험 횟수) 구간별")
for lab in ("0", "1", "2", "3+"):
    sel = [t for t in full if rb(t["R"]) == lab]
    print(f"  R {lab}: 전체 {stat([t['r'] for t in sel])} | 앞 {stat([t['r'] for t in sel if per(t['d'])=='앞'])} | 뒤 {stat([t['r'] for t in sel if per(t['d'])=='뒤'])}")
print("== 롱 / 숏 분해:", f"롱 {stat([t['r'] for t in full if t['s']>0])} | 숏 {stat([t['r'] for t in full if t['s']<0])}")
for t in case: print(f"  사례 10-13 ② K={t['K']} R={t['R']}")

# ── E2-1 / E2-2 / 기준선
rng = np.random.default_rng(21)
def policy(name, keep):
    k = [t for t in full if keep(t)]; rem = [t for t in full if not keep(t)]
    tot_o = sum(t["r"] for t in full); tot_k = sum(t["r"] for t in k)
    print(f"{name}: 매매 {len(k)}/{len(full)}  원래 {row('', [(t['d'], t['s'], t['r']) for t in full])[2:]}")
    print(f"   정책: {row('', [(t['d'], t['s'], t['r']) for t in k])[2:]} | 합 {tot_k*100:+.1f}% (원래 {tot_o*100:+.1f}%) | 뺀 매매 {stat([t['r'] for t in rem])}")
    print(f"   2/3/4/5배 계좌: 원래 " + " ".join(f"{L}배 {acct([t['r'] for t in full], L)}" for L in (2, 3, 4, 5)))
    print(f"                 정책 " + " ".join(f"{L}배 {acct([t['r'] for t in k], L)}" for L in (2, 3, 4, 5)))
    sims = [sum(t["r"] for t in full) - sum(full[i]["r"] for i in rng.choice(len(full), len(rem), replace=False)) for _ in range(200)]
    print(f"   무작위로 같은 수({len(rem)}) 뺐을 때 합 평균 {np.mean(sims)*100:+.1f}% 95선 {np.percentile(sims,95)*100:+.1f}% | 실제 정책 합 {tot_k*100:+.1f}% → {'95선 밖(좋음)' if tot_k > np.percentile(sims,95) else '구분 안 됨'}")
    return k
e21 = policy("E2-1 신선한 눌림만 (K≤6 & R≤1)", lambda t: t["K"] <= 6 and t["R"] <= 1)
e22 = policy("E2-2 정체 거르기 (K≥9 or R≥3 쉼)", lambda t: not (t["K"] >= 9 or t["R"] >= 3))

# ── E2-1b/E2-2b (변형 1번, 새 이름, 숫자는 결과 보기 전 고정: 사례 10-13 이 K=2·R=0 으로 E2-1 에 안 걸린 것을 본 뒤 만든 것 → 사후 착시 위험 높음)
# K2 = 그날 09:30 이후 신호 봉 전(신호 봉 제외)까지 5분봉 중 종가가 H(그날 최고 고가; 숏은 최저 저가)의 1.0% 안에 있던 봉 수(고점 부근 체류, 연속 아님). E2-1b: K2≤6 만 진입, E2-2b: K2≥9 쉼.
def K2(D, i5, s):
    b = D.b5; hs = b["h"][:i5 + 1] if s > 0 else -b["l"][:i5 + 1]
    H = hs.max(); cl = b["c"][:i5] if s > 0 else -b["c"][:i5]
    return int(np.sum(cl >= H - abs(H) * 0.01))
for t in pb: t["K2"] = K2(t["D"], t["i5"], t["s"])
full = [t for t in pb if t["d"] <= LAST_FULL]
print("== ② K2(고점 1% 안 체류 봉 수) 구간별 (변형 E2-1b 용)")
for lab, f in (("0~3", lambda k: k <= 3), ("4~6", lambda k: 4 <= k <= 6), ("7~9", lambda k: 7 <= k <= 9), ("10+", lambda k: k >= 10)):
    sel = [t for t in full if f(t["K2"])]
    print(f"  K2 {lab}: 전체 {stat([t['r'] for t in sel])} | 앞 {stat([t['r'] for t in sel if per(t['d'])=='앞'])} | 뒤 {stat([t['r'] for t in sel if per(t['d'])=='뒤'])}")
for t in case: print(f"  사례 10-13 ② K2={t['K2']}")
e21b = policy("E2-1b K2≤6 만", lambda t: t["K2"] <= 6)
e22b = policy("E2-2b K2≥9 쉼", lambda t: not (t["K2"] >= 9))
# ── E2-3
e23 = []; trig = 0
for t in full:
    D, i5, s, e, sd = t["D"], t["i5"], t["s"], t["e"], t["sd"]
    b = D.b5; f1 = i5 + 1; f2 = i5 + 2
    r = t["r"]
    if f2 < len(b["m"]):
        rg1 = b["h"][f1] - b["l"][f1]
        body1 = abs(b["c"][f1] - b["o"][f1])
        bad2 = s * (b["c"][f2] - b["o"][f2]) < 0
        vavg = b["v"][max(0, f2 - 6):f2].mean()
        if rg1 > 0 and body1 <= 0.25 * rg1 and bad2 and b["v"][f2] >= 1.3 * vavg:
            end_min = int(b["m"][f2]) + 4        # 둘째 봉 마지막 분
            stop = e * (1 - s * sd)
            # 둘째 봉 끝 전에 원래 청산(손절·익절 3%)이 있었나?
            tgt = e * (1 + s * 0.03); hit = False
            for q in range(t["j"], len(D.m)):
                if D.m[q] > end_min: break
                if ((D.l[q] <= stop) if s > 0 else (D.h[q] >= stop)) or ((D.h[q] >= tgt) if s > 0 else (D.l[q] <= tgt)): hit = True; break
            if not hit:
                q = int(np.searchsorted(D.m, end_min)); q = min(q, len(D.m) - 1)
                r = s * (D.c[q] / e - 1) - COST; trig += 1
    e23.append((t["d"], t["s"], r))
print(f"E2-3 진입 직후 약세 탈출: 발동 {trig}회 / {len(full)}")
print("   " + row("정책", e23)); print("   " + row("원래 ②", [(t['d'], t['s'], t['r']) for t in full]))
print("   2/3/4/5배: 정책 " + " ".join(f"{L}배 {acct([x[2] for x in e23], L)}" for L in (2, 3, 4, 5)))
print(f"   발동 매매: 원래 {np.mean([t['r'] for t, x in zip(full, e23) if x[2] != t['r']] or [float('nan')])*100:+.2f}% → 탈출 {np.mean([x[2] for t, x in zip(full, e23) if x[2] != t['r']] or [float('nan')])*100:+.2f}%")


# E2-3b (변형 3번째 이름, 같은 숫자): '진입 후 첫 봉' = 진입 봉 바로 다음 봉(진입 봉은 신호 봉 다음 봉). 사례 10-13 의 10:40 팽이 → 10:45 음봉 해석.
e23b = []; trigb = 0
for t in full:
    D, i5, s, e, sd = t["D"], t["i5"], t["s"], t["e"], t["sd"]
    b = D.b5; f1 = i5 + 2; f2 = i5 + 3; r = t["r"]
    if f2 < len(b["m"]):
        rg1 = b["h"][f1] - b["l"][f1]; body1 = abs(b["c"][f1] - b["o"][f1])
        bad2 = s * (b["c"][f2] - b["o"][f2]) < 0; vavg = b["v"][max(0, f2 - 6):f2].mean()
        if rg1 > 0 and body1 <= 0.25 * rg1 and bad2 and b["v"][f2] >= 1.3 * vavg:
            end_min = int(b["m"][f2]) + 4; stop = e * (1 - s * sd); tgt = e * (1 + s * 0.03); hit = False
            for q in range(t["j"], len(D.m)):
                if D.m[q] > end_min: break
                if ((D.l[q] <= stop) if s > 0 else (D.h[q] >= stop)) or ((D.h[q] >= tgt) if s > 0 else (D.l[q] <= tgt)): hit = True; break
            if not hit:
                q = min(int(np.searchsorted(D.m, end_min)), len(D.m) - 1); r = s * (D.c[q] / e - 1) - COST; trigb += 1
    e23b.append((t["d"], t["s"], r))
print(f"E2-3b (첫 봉 = 진입 봉 다음 봉) 발동 {trigb}회 / {len(full)}")
print("   " + row("정책", e23b))
print(f"   발동 매매: 원래 {np.mean([t['r'] for t, x in zip(full, e23b) if x[2] != t['r']] or [float('nan')])*100:+.2f}% → 탈출 {np.mean([x[2] for t, x in zip(full, e23b) if x[2] != t['r']] or [float('nan')])*100:+.2f}%")
# ── E2-4 / E2-5 신호
def clip_dist(e, stop_px, s):
    d = abs(e - stop_px) / e
    return min(max(d, 0.01), 0.03)
def scan_e24(D):
    b = D.b5; n = len(b["m"]); vw = b["vw"]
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
            low_wick = (min(b["o"][i], b["c"][i]) - b["l"][i]) / rg
            if low_wick >= 0.4 and b["v"][i] >= 1.5 * b["v"][i - 6:i].mean() and b["c"][i] > b["o"][i]:
                return i
    return None
pbmap = {t["d"]: t for t in pb}
sig4 = []
for D in days:
    i = scan_e24(D)
    if i is None: continue
    b = D.b5; j = int(np.searchsorted(D.m, int(b["m"][i]) + 5))
    if j >= len(D.m): continue
    e = D.o[j]; stop_px = b["l"][i] * (1 - 0.002); dist = clip_dist(e, stop_px, 1)
    sig4.append((D, i, j, e, dist))
print(f"E2-4 신호 {len([x for x in sig4 if x[0].d <= LAST_FULL])}일 (하루 1회, 미완성일 제외)")
res4 = {}
for mode in ("TP3", "TP5", "HV"):
    tr = []
    for D, i, j, e, dist in sig4:
        if D.d > LAST_FULL: continue
        r, q, why = sim1(D, j, 1, e * (1 - dist), mode, e)
        tr.append((D.d, 1, r))
    res4[mode] = tr
    print("   " + row(f"E2-4 {mode}", tr))
    print("      2/3/4/5배: " + " ".join(f"{L}배 {acct([x[2] for x in tr], L)}" for L in (2, 3, 4, 5)))
# E2-5
tr5 = {m: [] for m in ("TP3", "TP5", "HV")}; n5 = 0
for D, i, j, e, dist in sig4:
    t = pbmap.get(D.d)
    if t is None or D.d > LAST_FULL or t["why"] != "STOP": continue
    stop_bar = int(D.m[t["q_own"]]) // 5
    if not (0 < i - stop_bar <= 12): continue
    n5 += 1
    for m in tr5: tr5[m].append((D.d, 1, sim1(D, j, 1, e * (1 - dist), m, e)[0]))
print(f"E2-5 ② 손절 뒤 12봉 안 E2-4 신호: {n5}회")
for m, tr in tr5.items(): print("   " + row(f"E2-5 {m}", tr))
# 라벨 A 확인 (10-13)
for D, i, j, e, dist in sig4:
    if D.d == date(2026, 10, 13):
        print(f"라벨 A 점검: E2-4 가 10-13 에서 신호 → 신호 봉 시작 {int(D.b5['m'][i])//60+9}:{(int(D.b5['m'][i])+30)%60:02d} ET, 진입 {e:.2f}(1분 시가), 손절폭 {dist*100:.2f}%")
        print("   (13:07 ET 까지 데이터: 진입 후 경로 TP3 결과", f"{sim1(D, j, 1, e*(1-dist), 'TP3', e)[0]*100:+.2f}% 사유 {sim1(D, j, 1, e*(1-dist), 'TP3', e)[2]})")
        break
else: print("라벨 A 점검: E2-4 신호가 10-13 에서 안 나옴")
json.dump({"pb2": [(str(t["d"]), t["s"], t["r"], t["K"], t["R"], int(t["D"].b5["m"][t["i5"]])) for t in full], "e2b": [(str(t["d"]), t["s"], t["r"], t["K2"]) for t in full], "e23": [(str(x[0]), x[1], x[2]) for x in e23], "e24": {m: [(str(x[0]), x[1], x[2]) for x in v] for m, v in res4.items()},
           "e25": {m: [(str(x[0]), x[1], x[2]) for x in v] for m, v in tr5.items()}, "ndays": len([D for D in days if D.d <= LAST_FULL])},
          open(ROOT / "research/s_out" / f"e2a_{MODE}.json", "w"))
