# -*- coding: utf-8 -*-
"""n_forward.py — 관찰 대상 W1~W4 를 새 날짜(2026-09-23~)에서 채점한다 (규칙 숫자는 queue_m.md 'N-search 진행' 절에 고정, 여기서 안 바꿈).
사용: python3.13 research/tools/n_forward.py   (python3.13 은 numpy 가 있는 쪽 — research/py.sh 참고)
출력: 규칙별 앞·뒤(참고)·새 날짜 매매 수·평균·승률 + 새 날짜 매매 목록.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = [sys.argv[0], "ridge"]
import n_search as N
import n_search_run as RUN

NEW0 = date(2026, 9, 23)
days, F, vch, R = RUN.prep()
dr, fl = RUN.make(days, F, vch, "ridge")         # 릿지 방향(W1)
dts = np.array([x["d"] for x in days])
c = lambda tp, sl, ts: N.CB.index((tp, sl, False, ts))
W = [("W1 N-R1 릿지+오전폭좁음 12:00 2/2/15:30", 150, dr[150]["ridge_all+"], fl[150]["amrng_lo"], c(.02, .02, 330)),
     ("W2 IEF_am− & 5일하락 12:00 2/2/15:00", 150, N.dir_rules(F[150], vch, 150)["IEF_am-"], N.filters(F[150], days, 150)["d5_dn"], c(.02, .02, 300)),
     ("W3 VIX_prev+ 13:00 2/3/15:55", 210, N.dir_rules(F[210], vch, 210)["VIX_prev+"], np.ones(len(days), bool), c(.02, .03, None)),
     ("W4 VolDelta60− 13:30 2/3/15:55", 240, N.dir_rules(F[240], vch, 240)["VolDelta60-"], np.ones(len(days), bool), c(.02, .03, None))]
for nm, T, sign, flt, ci in W:
    ok = (sign != 0) & flt & (np.arange(len(days)) >= 20) & np.isfinite(R[(T, 1)][:, 0])
    ix = np.flatnonzero(ok); r = np.array([R[(T, int(sign[i]))][i][ci] for i in ix]); dd = dts[ix]
    print(nm)
    for lab, m in (("앞(참고)", dd <= date(2025, 9, 30)), ("뒤(참고)", (dd > date(2025, 9, 30)) & (dd <= date(2026, 9, 22))), ("새 날짜", dd >= NEW0)):
        x = r[m]; print(f"   {lab}: {len(x)}회 평균 {100*x.mean() if len(x) else float('nan'):+.2f}% 승률 {100*(x>0).mean() if len(x) else float('nan'):.0f}%")
    for i, v in zip(ix[dd >= NEW0], r[dd >= NEW0]):
        print(f"      {dts[i]} {'롱' if sign[i] > 0 else '숏'} {100*v:+.2f}%")

# W5 = W2 와 같은 진입, 청산만 σ 비례(익절 0.40σ · 손절 0.75σ · 15:00 정리; σ=직전 20일 일간 수익률 표준편차). 2026-10-12 v7 보고 뒤 등록(새 이름, 숫자 고정).
dc = np.array([x["c"][-1] for x in days]); ret = np.r_[np.nan, dc[1:] / dc[:-1] - 1]
sign = N.dir_rules(F[150], vch, 150)["IEF_am-"]; flt = N.filters(F[150], days, 150)["d5_dn"]
ci = N.CB3.index((0.004, 0.0075, False, 300))
ix = [i for i in range(21, len(days)) if sign[i] != 0 and flt[i] and np.isfinite(F[150]["j"][i])]
r = np.array([N.sim_scaled(days[i], int(F[150]["j"][i]), int(sign[i]), float(np.std(ret[i - 20:i], ddof=1)))[ci] for i in ix]); dd = dts[ix]
print("W5 IEF_am− & 5일하락 12:00 0.40σ/0.75σ/15:00")
for lab, m in (("앞(참고)", dd <= date(2025, 9, 30)), ("뒤(참고)", (dd > date(2025, 9, 30)) & (dd <= date(2026, 9, 22))), ("새 날짜", dd >= NEW0)):
    x = r[m]; print(f"   {lab}: {len(x)}회 평균 {100*x.mean() if len(x) else float('nan'):+.2f}% 승률 {100*(x>0).mean() if len(x) else float('nan'):.0f}%")
for i, v in zip(np.array(ix)[dd >= NEW0], r[dd >= NEW0]):
    print(f"      {dts[i]} {'롱' if sign[i] > 0 else '숏'} {100*v:+.2f}%")
if len(sys.argv) > 0:
    for lab, m in (("앞", dd <= date(2025, 9, 30)), ("뒤", (dd > date(2025, 9, 30)) & (dd <= date(2026, 9, 22)))):
        x = r[m]; sd_ = sign[np.array(ix)[m]]; st = cur = 0; wr = run = 0.0
        for v in x:
            if v <= 0: cur += 1; run += v
            else: cur = 0; run = 0.0
            st = max(st, cur); wr = min(wr, run)
        print(f"   [W5 {lab}] 롱 {int((sd_>0).sum())}회 {100*x[sd_>0].mean():+.2f}% / 숏 {int((sd_<0).sum())}회 {100*x[sd_<0].mean():+.2f}% · 최대연패 {st} · 연패구간 {400*wr:+.0f}%(4배) · 한 번 최악 {400*x.min():+.1f}% · 1,500만→{1500*np.prod(1+4*x):.0f}만 · 2,200만→{2200*np.prod(1+4*x):.0f}만")

# W6 = TLT_am−(오전 TLT 수익률 ±0.15% 초과면 그 반대) 필터 없음 12:00, 0.40σ/0.75σ/15:00 (v8 보고 뒤 등록, 숫자 고정)
sign6 = N.sg(F[150]["tlt"], 0.0015) * -1
ix6 = [i for i in range(21, len(days)) if sign6[i] != 0 and np.isfinite(F[150]["j"][i])]
r6 = np.array([N.sim_scaled(days[i], int(F[150]["j"][i]), int(sign6[i]), float(np.std(ret[i - 20:i], ddof=1)))[ci] for i in ix6]); d6 = dts[ix6]
print("W6 TLT_am− 필터없음 12:00 0.40σ/0.75σ/15:00")
for lab, m in (("앞(참고)", d6 <= date(2025, 9, 30)), ("뒤(참고)", (d6 > date(2025, 9, 30)) & (d6 <= date(2026, 9, 22))), ("새 날짜", d6 >= NEW0)):
    x = r6[m]; print(f"   {lab}: {len(x)}회 평균 {100*x.mean() if len(x) else float('nan'):+.2f}% 승률 {100*(x>0).mean() if len(x) else float('nan'):.0f}%")
for i, v in zip(np.array(ix6)[d6 >= NEW0], r6[d6 >= NEW0]):
    print(f"      {dts[i]} {'롱' if sign6[i] > 0 else '숏'} {100*v:+.2f}%")

# W7 = N-B1: BondZ=(IEF오전/0.10%+TLT오전/0.15%)/2, |BondZ|≥1 이면 부호 반대, 필터 없음 12:00, 0.40σ/0.75σ/15:00 (bond 보고 뒤 등록, 숫자 고정)
z7 = (np.nan_to_num(F[150]["ief"]) / 0.001 + np.nan_to_num(F[150]["tlt"]) / 0.0015) / 2
sign7 = -np.where(np.abs(z7) >= 1, np.sign(z7), 0.0)
ix7 = [i for i in range(21, len(days)) if sign7[i] != 0 and np.isfinite(F[150]["j"][i])]
r7 = np.array([N.sim_scaled(days[i], int(F[150]["j"][i]), int(sign7[i]), float(np.std(ret[i - 20:i], ddof=1)))[ci] for i in ix7]); d7 = dts[ix7]
print("W7 N-B1 BondZ− 필터없음 12:00 0.40σ/0.75σ/15:00")
for lab, m in (("앞(참고)", d7 <= date(2025, 9, 30)), ("뒤(참고)", (d7 > date(2025, 9, 30)) & (d7 <= date(2026, 9, 22))), ("새 날짜", d7 >= NEW0)):
    x = r7[m]; print(f"   {lab}: {len(x)}회 평균 {100*x.mean() if len(x) else float('nan'):+.2f}% 승률 {100*(x>0).mean() if len(x) else float('nan'):.0f}%")
for i, v in zip(np.array(ix7)[d7 >= NEW0], r7[d7 >= NEW0]):
    print(f"      {dts[i]} {'롱' if sign7[i] > 0 else '숏'} {100*v:+.2f}%")
print("---- W7 4배 계좌/분해")
for lab, m in (("앞", d7 <= date(2025, 9, 30)), ("뒤", (d7 > date(2025, 9, 30)) & (d7 <= date(2026, 9, 22)))):
    x = r7[m]; sd_ = sign7[np.array(ix7)[m]]; st = cur = 0; wr = run = 0.0; eq = peak = 1.0; mdd = 0.0
    for v in x:
        if v <= 0: cur += 1; run += v
        else: cur = 0; run = 0.0
        st = max(st, cur); wr = min(wr, run); eq *= 1 + 4 * v; peak = max(peak, eq); mdd = min(mdd, eq / peak - 1)
    print(f"   [W7 {lab}] 롱 {int((sd_>0).sum())}회 {100*x[sd_>0].mean():+.2f}% / 숏 {int((sd_<0).sum())}회 {100*x[sd_<0].mean():+.2f}% · 최대연패 {st} · 연패구간 {400*wr:+.0f}% · 한 번 최악 {400*x.min():+.1f}% · 4배 복리 최대낙폭 {100*mdd:.0f}% · 1,500만→{1500*eq:.0f}만 · 2,200만→{2200*eq:.0f}만 · 주당 {len(x)/ (52 if lab=='뒤' else 36):.1f}회")
print("---- W7 분기별 안정성")
import collections
q = collections.defaultdict(list)
for d_, v in zip(d7, r7): q[(d_.year, (d_.month - 1) // 3 + 1)].append(v)
print("   " + " ".join(f"{y}Q{k}:{len(v)}회{100*np.mean(v):+.2f}%" for (y, k), v in sorted(q.items())))
print("   양수 분기", sum(np.mean(v) > 0 for v in q.values()), "/", len(q))
