# -*- coding: utf-8 -*-
"""v_events.py — 트랙 V: 옵션 변동성 이벤트 날 (V0 날 성격표 · V1 ② 성적 분리 · V2 '쉼' 필터 · V3 무작위 기준선). 숫자·정의는 queue_m.md '트랙 V' 그대로(결과 보기 전 고정).
날짜: OPEX_월(셋째 금요일, 3·6·9·12월 제외) · TW(3·6·9·12월 셋째 금요일) · VIXX(다음 달 셋째 금요일 −30일 = 수요일) · QEND(3·6·9·12월 마지막 거래일) · EV−1(위 이벤트 하루 전 거래일) · 기준(어느 이벤트·EV−1도 아닌 날).
 휴장이면 전 거래일. 거래일 달력 = 평일 − NYSE 휴장 목록(코드에 명시), 데이터 날짜와 대조해 불일치를 출력. 겹치는 날은 모든 묶음에 넣고 겹침 수를 적음.
 ② = 엔진 PB2 (n_r3.m038 과 같은 틀: 시장가·BAR2 손절·TP3_120, 비용 0.08%). V2 정책 = 해당 묶음 날 ② 쉼(VIXX_am 은 VIXX 날 신호 봉 시작 < 10:30 ET 만 쉼).
 채택 후보 조건(고정): 앞·뒤 둘 다 뺀 매매 평균 < 0 · 정책 전체 누적(합 %)이 원래보다 좋음 · 뺀 매매 각 기간 5회 이상. 하나라도 아니면 불통과.
 V3: 같은 수의 날을 무작위(전체 거래일에서) 골라 쉼 → ② 합 변화 분포 200회, 실제 쉼의 합 변화가 5분위(하위 5%) 아래인지.
 기간: 앞 ~2025-09-30 · 뒤 2025-10-01~2026-09-22 · 최근 2026-09-01~ · 새 2026-09-23~. own_lab_s.py 로 SOXL/SOXX 모드 실행.
"""
import sys, json
from datetime import date, timedelta
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "engine")); sys.path.insert(0, str(Path(__file__).parent))
from engine import data as ED, parts as P  # noqa
import own_lab as L0  # noqa
import s_mc  # noqa

MODE = sys.argv[1] if len(sys.argv) > 1 else "x"
A_END, B_END, REC = date(2025, 9, 30), date(2026, 9, 22), date(2026, 9, 1)
HOL = {date(2024, 11, 28), date(2024, 12, 25), date(2025, 1, 1), date(2025, 1, 9), date(2025, 1, 20), date(2025, 2, 17), date(2025, 4, 18), date(2025, 5, 26), date(2025, 6, 19),
       date(2025, 7, 4), date(2025, 9, 1), date(2025, 11, 27), date(2025, 12, 25), date(2026, 1, 1), date(2026, 1, 19), date(2026, 2, 16), date(2026, 4, 3), date(2026, 5, 25),
       date(2026, 6, 19), date(2026, 7, 3), date(2026, 9, 7), date(2026, 11, 26), date(2026, 12, 25)}
cal = []
d = date(2024, 9, 1)
while d <= date(2026, 12, 31):
    if d.weekday() < 5 and d not in HOL: cal.append(d)
    d += timedelta(days=1)
calset = set(cal)
def prev_td(d):
    while d not in calset: d -= timedelta(days=1)
    return d
def third_fri(y, m):
    d = date(y, m, 1)
    while d.weekday() != 4: d += timedelta(days=1)
    return d + timedelta(days=14)
def prev_of(d):
    i = cal.index(d); return cal[i - 1]

ev = {k: set() for k in ("OPEX_월", "TW", "VIXX", "QEND")}
for y in (2024, 2025, 2026, 2027):
    for m in range(1, 13):
        if not (date(2024, 9, 1) <= date(y, m, 1) <= date(2026, 11, 1)): continue
        tf = prev_td(third_fri(y, m))
        (ev["TW"] if m in (3, 6, 9, 12) else ev["OPEX_월"]).add(tf)
        ny, nm = (y + (m == 12), m % 12 + 1)
        ev["VIXX"].add(prev_td(third_fri(ny, nm) - timedelta(days=30)))
        if m in (3, 6, 9, 12):
            nxt = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
            ev["QEND"].add(prev_td(nxt))
ev["EV-1"] = {prev_of(d) for k in ("OPEX_월", "TW", "VIXX", "QEND") for d in ev[k] if d in calset}

days = L0.load(); dset = [x["d"] for x in days]
miss = [d for d in dset if d not in calset]
print("달력 점검: 데이터 날짜 중 달력에 없는 날", miss)
alld = set(dset)
allev = set().union(*ev.values())
bundle = {k: sorted(v & alld) for k, v in ev.items()}
bundle["기준"] = sorted(alld - allev)
cnt = {k: len(v) for k, v in bundle.items()}
ovl = {f"{a}&{b}": len(set(bundle[a]) & set(bundle[b])) for a in ("OPEX_월", "TW", "VIXX", "QEND") for b in ("OPEX_월", "TW", "VIXX", "QEND") if a < b and set(bundle[a]) & set(bundle[b])}
print("묶음별 거래일 수(데이터 안):", cnt, "겹침:", ovl)

# V0
pr = L0.profiles(days)
o0s = [x["o"][0] for x in days]
rng = [(x["h"].max() - x["l"].min()) / x["o"][0] for x in days]
def vwap_cross(x):
    b = x["b"]; tp = (b["h"] + b["l"] + b["c"]) / 3; cv = np.cumsum(b["v"]); vw = np.cumsum(tp * b["v"]) / np.maximum(cv, 1)
    s = np.sign(b["c"] - vw); s = s[s != 0]
    return int((np.diff(s) != 0).sum()) if len(s) > 1 else 0
rows0 = {}
for i, x in enumerate(days):
    if i < 20: continue
    rr = rng[i] / np.mean(rng[i - 20:i])
    c30 = x["c"][np.flatnonzero(x["m"] == 29)[0]] if (x["m"] == 29).any() else np.nan
    rows0[x["d"]] = (rr, abs(c30 / x["o"][0] - 1), x["c"][-1] / x["o"][0] - 1, vwap_cross(x))
print("V0 날 성격표 (하루 폭÷직전20일평균 | 09:30→10:00 |수익률| % | 시가→종가 양수 비율 | 시가→종가 평균 % | VWAP 교차(5분봉) 평균 | 날 수)")
base_oc = np.array([rows0[d][2] for d in bundle["기준"] if d in rows0])
print("  (EV-1 이 다른 이벤트 날과 겹친 수:", len(set(bundle["EV-1"]) & set().union(*[set(bundle[k]) for k in ("OPEX_월","TW","VIXX","QEND")])), ")")
for k, v in bundle.items():
    x = [rows0[d] for d in v if d in rows0]
    if not x: print(f"  {k}: 0일"); continue
    a = np.array(x)
    tt = (a[:,2].mean() - base_oc.mean()) / np.sqrt(a[:,2].var(ddof=1)/len(a) + base_oc.var(ddof=1)/len(base_oc)) if len(a) > 2 and k != "기준" else float("nan")
    print(f"  V0 t(시가→종가, 기준 대비) {tt:+.2f} |", end=" ")
    print(f"  V0 {k}: 폭비 {a[:,0].mean():.2f} | 30분 {a[:,1].mean()*100:.2f}% | 양수 {np.mean(a[:,2]>0):.0%} | 시가→종가 {a[:,2].mean()*100:+.2f}% | VWAP교차 {a[:,3].mean():.1f} | {len(x)}일")

# ② 매매 (m038 PB2 틀)
eds = ED.build(end=None, verbose=False)
tr = []     # (date, side, ret, 신호 봉 시작 분)
for D in eds:
    sg = P.ENTRIES["PB2"](D)
    if not sg: continue
    s = min(sg, key=lambda k: sg[k][0]); i5, ref = sg[s]
    f = P.fill(D, i5, s, "MKT")
    if f is None: continue
    j, e = f
    sd = P.stop_sd(D, i5, s, e, ref, "BAR2")
    if sd is None: continue
    res = P.sim(D, j, e, s, sd, i5)
    if res: tr.append((D.d, s, res["TP3_120"][0] * sd, int(D.b5["m"][i5])))
print(f"② PB2 매매 {len(tr)}회 (엔진 일수 {len(eds)})")
def per(d): return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")
def fm(x):
    if not len(x): return "0회"
    v = np.array(x); return f"{len(v)}회 {np.mean(v>0):.0%} {v.mean()*100:+.2f}%"
print("V1 ② 성적 분리 (매매 수 승률 매매당 순수익): 앞 | 뒤 | 최근(9/1~)")
sel = {k: set(bundle[k]) for k in bundle}
sel["VIXX_am"] = set()
for k in list(bundle) + ["VIXX_am"]:
    if k == "VIXX_am": t = [x for x in tr if x[0] in sel["VIXX"] and x[3] < 60]
    else: t = [x for x in tr if x[0] in sel[k]]
    print(f"  V1 {k}: 앞 {fm([x[2] for x in t if x[0] <= A_END])} | 뒤 {fm([x[2] for x in t if A_END < x[0] <= B_END])} | 최근 {fm([x[2] for x in t if x[0] >= REC])}")
# V2
def stat(r, nd):
    r = np.array(r)
    if not len(r): return "0회"
    eq = np.cumprod(np.maximum(0, 1 + 4 * r)); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
    h, b, _ = s_mc.sim(r, len(r) / nd, 1, 4, 4000)
    return f"{len(r)}회 평균 {r.mean()*100:+.2f}% 합 {r.sum()*100:+.1f}% 4배누적 ×{eq[-1]:.2f} 낙폭 {((eq/pk-1).min())*100:.0f}% 도달 {h:.1%}/−50% {b:.0%}"
nd = len(eds)
allr = [x[2] for x in tr]
print("V2 원래 ②:", stat(allr, nd))
rest_days = {}
for k in list(bundle)[:5] + ["VIXX_am"]:
    if k == "기준": continue
    rem = [x for x in tr if (x[0] in sel["VIXX"] and x[3] < 60)] if k == "VIXX_am" else [x for x in tr if x[0] in sel[k]]
    keep = [x for x in tr if x not in rem]
    ra = [x[2] for x in rem if x[0] <= A_END]; rb = [x[2] for x in rem if A_END < x[0] <= B_END]
    c1 = len(ra) >= 5 and len(rb) >= 5 and np.mean(ra) < 0 and np.mean(rb) < 0
    c2 = sum(x[2] for x in keep) > sum(allr)
    ok = c1 and c2
    print(f"V2 {k}: 쉼 정책 {stat([x[2] for x in keep], nd)} | 뺀 매매 앞 {fm(ra)} 뒤 {fm(rb)} | 채택 후보 조건: 뺀 매매 앞·뒤 음수·각 5회↑ {c1}, 누적 개선 {c2} → {'채택 후보' if ok else '불통과'}")
    rest_days[k] = (len([d for d in sel["VIXX"]]) if k == "VIXX_am" else len(sel[k]), sum(r for r in [x[2] for x in rem]))
# V3 무작위
rng3 = np.random.default_rng(5)
tdates = np.array([x[0] for x in tr], dtype=object); tret = np.array([x[2] for x in tr])
for k, (ndays_, obs) in rest_days.items():
    if k == "VIXX_am": pool = None
    sims = []
    for _ in range(200):
        pick = set(rng3.choice(np.array(dset, dtype=object), ndays_, replace=False))
        sims.append(sum(r for d, r in zip(tdates, tret) if d in pick))
    sims = np.array(sims)
    print(f"V3 {k}: 실제로 뺀 매매 합 {obs*100:+.1f}% (쉬는 날 {ndays_}일) | 무작위 {ndays_}일 쉬면 뺀 합 평균 {sims.mean()*100:+.1f}% 하위5% {np.percentile(sims,5)*100:+.1f}% → 실제가 하위 5% {'아래(95선 밖)' if obs <= np.percentile(sims,5) else '안(우연과 구분 안 됨)'} (순위 {np.mean(sims<=obs):.0%})")
json.dump([(str(x[0]), x[1], x[2], x[3]) for x in tr], open(ROOT / "research/s_out" / f"v_pb2_trades_{MODE}.json", "w"))
