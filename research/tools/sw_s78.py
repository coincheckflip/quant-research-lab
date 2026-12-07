# -*- coding: utf-8 -*-
"""sw_s78.py — SW S7(갭 이어가기, 1분봉 기간)·S8(② 스윙 연장). own_lab_s.py soxx|soxl 로 실행(soxx = SOXX×3 합성 1분봉).
S7: 그날 시가 갭(직전 정규장 종가 대비) |g| ≥ 4.5%(합성 = SOXX 1.5%; soxl 모드는 SOXL 4.5%) 이고 첫 30분(09:30~09:59) 종가가 시가 대비 갭 방향 → 그날 마지막 1분봉 종가 진입(갭 방향), 다음 거래일 종가 청산.
  손절 −5%(SOXL 기준, 다음 날 갭이면 시가 체결·장중 닿으면 손절가) [결과 보기 전 고정], 비용 0.08% + 펀딩 0.03%.
S8: ② = 엔진 PB2(시장가·BAR2 손절, n_r3 와 같은 진입). 15:55 까지 BAR2 손절만 두고 보유(익절·시간청산 없음) → 15:55 에 미실현 ≥ +2%(SOXL) 이고 종가 > 그날 VWAP 이면 다음 날 종가까지 연장(손절 = 15:55 가격 기준 −5%, 갭 시가 체결),
  아니면 15:55 청산. 비교 = 같은 진입·손절로 '항상 15:55 청산'(당일). 둘 다 비용 0.08%, 연장 시 펀딩 0.03%.
"""
import sys
from datetime import date, timedelta
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "engine")); sys.path.insert(0, str(Path(__file__).parent))
import own_lab as L0
from engine import data as ED, parts as P
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
COST, FUND = 0.0008, 0.0003
def per(d): return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")
def fm(r):
    r = np.array(r)
    if not len(r): return "0회"
    st = cur = 0
    for v in r:
        cur = cur + 1 if v <= 0 else 0; st = max(st, cur)
    eq = np.cumprod(np.maximum(0, 1 + 3 * r)); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
    return f"{len(r)}회 {np.mean(r>0):.0%} {r.mean()*100:+.2f}% (연패 {st}, 3배 낙폭 {((eq/pk-1).min())*100:.0f}%, 최악 {r.min()*100:+.1f}%)"

def overnight(e, side, x2, stop=0.05):
    """진입가 e, 다음 날 x2(arrays o,h,l,c) → 수익률"""
    stp = e * (1 - side * stop)
    o = x2["o"][0]
    if (o <= stp) if side > 0 else (o >= stp): px = o
    else:
        px = x2["c"][-1]
        for h, l in zip(x2["h"], x2["l"]):
            if (l <= stp) if side > 0 else (h >= stp): px = stp; break
    return side * (px / e - 1) - COST - FUND

# ── S7
days = L0.load(); res = []
for i in range(1, len(days) - 1):
    x, pcx, nx = days[i], days[i - 1]["c"][-1], days[i + 1]
    if (nx["d"] - x["d"]).days > 4: continue
    g = x["o"][0] / pcx - 1
    if abs(g) < 0.045: continue
    k = np.flatnonzero(x["m"] == 29)
    if not len(k): continue
    s = 1 if g > 0 else -1
    if s * (x["c"][k[0]] / x["o"][0] - 1) <= 0: continue
    res.append((x["d"], s, overnight(x["c"][-1], s, nx)))
print("S7 갭 이어가기 (|갭| ≥ 4.5% & 첫 30분 갭 방향 → 종가 진입·다음 날 종가, 손절 −5%)")
for p in ("앞", "뒤", "새"):
    print(f"  {p}: {fm([r[2] for r in res if per(r[0]) == p])}")
print(f"  전체: {fm([r[2] for r in res])} 롱 {sum(1 for r in res if r[1]>0)}/숏 {sum(1 for r in res if r[1]<0)}")
for s_, nm in ((1, "롱(갭업)"), (-1, "숏(갭다운)")):
    print(f"  {nm}: {fm([r[2] for r in res if r[1]==s_])}")
# ── S8
eds = ED.build(end=None, verbose=False)
bydate = {x["d"]: x for x in days}
order = [x["d"] for x in days]
ext, same = [], []
for D in eds:
    sg = P.ENTRIES["PB2"](D)
    if not sg: continue
    s = min(sg, key=lambda k: sg[k][0]); i5, ref = sg[s]
    f = P.fill(D, i5, s, "MKT")
    if f is None: continue
    j, e = f
    sd = P.stop_sd(D, i5, s, e, ref, "BAR2")
    if sd is None: continue
    stp = e * (1 - s * sd); ex = None
    for q in range(j, len(D.m)):
        if D.m[q] >= 385: ex = D.o[q]; qq = q; break
        if (D.l[q] <= stp) if s > 0 else (D.h[q] >= stp): ex = stp if q == j else (min(D.o[q], stp) if s > 0 else max(D.o[q], stp)); qq = q; break
    if ex is None: ex = D.c[-1]; qq = len(D.m) - 1
    r_same = s * (ex / e - 1) - COST
    held = D.m[qq] >= 385 or qq == len(D.m) - 1 and ex == D.c[-1] and not ((D.l[qq] <= stp) if s > 0 else (D.h[qq] >= stp))
    cond = held and s * (ex / e - 1) >= 0.02 and s * (ex - D.vw1[qq]) > 0
    r_ext = r_same
    if cond:
        k = order.index(D.d) if D.d in order else None
        if k is not None and k + 1 < len(order) and (order[k + 1] - D.d).days <= 4:
            r_ext = s * (overnight(ex, s, days[k + 1]) + COST + FUND) * 0 + (s * (0))   # placeholder
            nx = days[k + 1]; stp2 = ex * (1 - s * 0.05); o = nx["o"][0]
            if (o <= stp2) if s > 0 else (o >= stp2): px = o
            else:
                px = nx["c"][-1]
                for h_, l_ in zip(nx["h"], nx["l"]):
                    if (l_ <= stp2) if s > 0 else (h_ >= stp2): px = stp2; break
            r_ext = s * (px / e - 1) - COST - FUND
    ext.append((D.d, s, r_same, r_ext, cond))
print("S8 ② 스윙 연장 (15:55 미실현 ≥ +2% & 종가>VWAP 이면 다음 날 종가까지, 손절 −5%) vs 항상 15:55 청산")
print(f"  ② 매매 {len(ext)}회, 연장 조건 충족 {sum(1 for t in ext if t[4])}회")
for p in ("앞", "뒤", "새"):
    sel = [t for t in ext if per(t[0]) == p]; ce = [t for t in sel if t[4]]
    print(f"  {p}: 15:55 청산 {fm([t[2] for t in sel])} | 연장정책 {fm([t[3] for t in sel])} | 조건 충족 {len(ce)}회: 당일 {np.mean([t[2] for t in ce])*100 if ce else float('nan'):+.2f}% → 연장 {np.mean([t[3] for t in ce])*100 if ce else float('nan'):+.2f}%")
print(f"  전체: 15:55 청산 {fm([t[2] for t in ext])} | 연장정책 {fm([t[3] for t in ext])}")
# ── 보강: S7 상위3 제외·방향 동전 기준선, S8 무작위 연장 기준선, 월별 분포
rng = np.random.default_rng(9)
r7 = np.array([r[2] for r in res]); d7 = [r[0] for r in res]
top = np.argsort(r7)[-3:]
print("  S7 상위 3매매:", [(str(d7[k]), f"{r7[k]*100:+.1f}%") for k in top], "| 3개 뺀 평균", f"{np.delete(r7, top).mean()*100:+.2f}%",
      "앞 뺀", f"{np.mean([r7[k] for k in range(len(r7)) if per(d7[k]) == '앞' and k not in top])*100:+.2f}%", "뒤 뺀", f"{np.mean([r7[k] for k in range(len(r7)) if per(d7[k]) == '뒤' and k not in top])*100:+.2f}%")
# 방향 동전: 같은 날, 같은 진입·청산·손절, 방향 무작위
alt = []
for (d, s, r) in res:
    i = order.index(d); x = days[i]; nx = days[i + 1]
    alt.append((r, overnight(x["c"][-1], -s, nx)))
alt = np.array(alt)
for p in ("앞", "뒤"):
    ix = [k for k, t in enumerate(res) if per(t[0]) == p]
    sims = [alt[ix, rng.integers(0, 2, len(ix))][np.arange(len(ix))].mean() if False else np.mean([alt[k, rng.integers(0, 2)] for k in ix]) for _ in range(300)]
    print(f"  S7 기준선 {p}: 방향 동전 평균 {np.mean(sims)*100:+.2f}% 95선 {np.percentile(sims,95)*100:+.2f}% | 실제 {np.mean([res[k][2] for k in ix])*100:+.2f}%")
inc = np.array([t[3] - t[2] for t in ext]); cond = np.array([t[4] for t in ext]); nc = int(cond.sum())
sims = [inc[rng.choice(len(inc), nc, replace=False)].mean() for _ in range(2000)]
print(f"  S8 연장 증가분: 조건 충족 {nc}회 평균 {inc[cond].mean()*100:+.2f}%p vs 무작위 {nc}개 ② 매매를 연장했을 때 평균 {np.mean(sims)*100:+.2f}%p (95선 {np.percentile(sims,95)*100:+.2f}%p) · 상위 3 증가 {sorted(inc[cond])[-3:]}")
import json
MODE = sys.argv[1] if len(sys.argv) > 1 else "x"
json.dump({"S7": [(str(d), s, r) for d, s, r in res], "S8": [(str(t[0]), t[1], t[2], t[3], bool(t[4])) for t in ext], "ndays": len(days)}, open(ROOT / "research/s_out" / f"sw_s78_{MODE}.json", "w"))
