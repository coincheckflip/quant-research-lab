# -*- coding: utf-8 -*-
"""own_lab_m9.py — M9 변동성 벽 되돌림 (queue_m.md 'M9', 숫자 결과 보기 전 고정)
σ = 직전 20거래일 종가→종가 일간 수익률 표준편차(그날 전까지). 기준가 = 당일 09:30 시가. 상단 벽 = 시가×(1+kσ), 하단 = 시가×(1−kσ).
신호: 5분봉 시작 10:00~14:25 ET 에서 고가가 상단 벽 이상 + 종가가 벽 아래 → 다음 분 시가 숏 (하단 대칭 롱). 하루 첫 신호.
손절 = 신호 봉 고가(저가) 바깥 0.5%, 진입가 대비 1~3% 로 자름. 청산: X2 익절 2% / XO 시가(기준가)까지 되돌림 / X5 익절 5% (모두 15:55 강제). 비용 0.08%.
M9 k=1.645 · M9b k=1.28 · M9c = M9 + 직전 30분(5분봉 6개) 거래량 ≥ 직전 20일 같은 시각 평균 × 2.0.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import own_lab as L0
import own_lab_m as LM

ROOT = L0.ROOT; COST = 0.0008; A_END, B_END = L0.A_END, L0.B_END
days = L0.load(); pr = LM.prep(days)
dc = np.array([x["c"][-1] for x in days]); ret = np.r_[np.nan, dc[1:] / dc[:-1] - 1]
SIG = {"M9": (1.645, False), "M9b": (1.28, False), "M9c": (1.645, True)}


def trade(x, j, s, sd, ex, o0):
    m = x["m"]; e = x["o"][j]; tp = {"X2": 0.02, "X5": 0.05}.get(ex)
    stp = e * (1 - s * sd); tgt = e * (1 + s * tp) if tp else o0
    for k in range(j, len(m)):
        if m[k] >= L0.EOD: return s * (x["o"][k] / e - 1) - COST
        h, l = x["h"][k], x["l"][k]
        if (l <= stp) if s > 0 else (h >= stp): return -sd - COST
        if (h >= tgt) if s > 0 else (l <= tgt): return s * (tgt / e - 1) - COST
    return s * (x["c"][-1] / e - 1) - COST


rows = []; touch = {k: [0, 0, 0] for k in SIG}      # 일수, 벽 닿은 날, 닿은 뒤 종가가 벽 안
for i, x in enumerate(days):
    if i < 21 or pr[i] is None: continue
    sd20 = np.nanstd(ret[i - 20:i], ddof=1); o0 = x["o"][0]; b = x["b"]
    for nm, (k, volf) in SIG.items():
        U, D = o0 * (1 + k * sd20), o0 * (1 - k * sd20)
        touch[nm][0] += 1
        tu, td = x["h"].max() >= U, x["l"].min() <= D
        if tu or td:
            touch[nm][1] += 1
            if (tu and x["c"][-1] < U) or (td and x["c"][-1] > D): touch[nm][2] += 1
        for q in range(len(b["m"])):
            if b["m"][q] < 30 or b["m"][q] > 295: continue
            su, sl = b["h"][q] >= U and b["c"][q] < U, b["l"][q] <= D and b["c"][q] > D
            if su == sl: continue
            if volf:
                kk = b["m"][q] // 5
                if kk < 6 or b["v"][q - 5:q + 1].sum() < 2.0 * pr[i]["v"][kk - 5:kk + 1].sum(): continue
            s = -1 if su else 1
            j = int(np.searchsorted(x["m"], b["m"][q] + 5))
            if j >= len(x["m"]): break
            e = x["o"][j]; ext = b["h"][q] * 1.005 if su else b["l"][q] * 0.995
            sd = min(max(abs(ext / e - 1), 0.01), 0.03)
            for ex in ("X2", "XO", "X5"):
                rows.append(dict(sig=nm, ex=ex, d=x["d"], side=s, ret=trade(x, j, s, sd, ex, o0), sd=sd, m_in=int(b["m"][q]) + 5))
            break
T = pd.DataFrame(rows); T["ret_pct"] = T.ret * 100
nwk = lambda lo, hi: sum(1 for x in days[21:] if lo < x["d"] <= hi) / 5
wA, wB = nwk(date(2000, 1, 1), A_END), nwk(A_END, B_END)
L = ["# M9 변동성 벽 되돌림 (m013)", "", L0.__doc__ and open(__file__).read().split('"""')[1].strip(), "", "## 벽 보정 확인 (σ 계산이 맞는지)", "",
     "| 규칙 | 날 수 | 장중 벽에 닿은 날 | 비율(이론: M9 ≈10%, M9b ≈20%) | 닿은 날 중 종가가 벽 안 | 비율 |", "|---|---|---|---|---|---|"]
for nm, (n, t, c) in touch.items():
    L.append(f"| {nm} | {n} | {t} | {100*t/n:.1f}% | {c} | {100*c/max(t,1):.0f}% |")
L += ["", "## 결과 (매매당 순수익 %)", "", "| 규칙 | 청산 | 앞 매매·승률·평균 | 뒤 매매·승률·평균 | 새 날짜 | 롱 평균(앞/뒤) | 숏 평균(앞/뒤) | 주당 신호(앞/뒤) | 후보 | 목표선 |", "|---|---|---|---|---|---|---|---|---|---|"]
for (nm, ex), g in T.groupby(["sig", "ex"]):
    a, b_, c = g[g.d <= A_END], g[(g.d > A_END) & (g.d <= B_END)], g[g.d > B_END]
    cell = lambda q: f"{len(q)}회·{100*(q.ret>0).mean():.0f}%·{q.ret_pct.mean():+.2f}%" if len(q) else "0"
    ok = len(a) >= 20 and len(b_) >= 20 and a.ret_pct.mean() > 0 and b_.ret_pct.mean() > 0
    goal = ok and a.ret_pct.mean() >= 1 and b_.ret_pct.mean() >= 1
    sm = lambda s: " / ".join(f"{q[q.side==s].ret_pct.mean():+.2f}%({(q.side==s).sum()})" if (q.side == s).any() else "-" for q in (a, b_))
    L.append(f"| {nm} | {ex} | {cell(a)} | {cell(b_)} | {cell(c)} | {sm(1)} | {sm(-1)} | {len(a)/wA:.2f}/{len(b_)/wB:.2f} | {'**예**' if ok else ''} | {'**예**' if goal else ''} |")
L += ["", "## 사례 3개 날"]
for d in (date(2026, 10, 2), date(2026, 10, 8), date(2026, 10, 9)):
    g = T[(T.d == d) & (T.ex == "X2")]
    L.append(f"- {d}: " + ("신호 없음" if not len(g) else "; ".join(f"{r.sig} {'롱' if r.side>0 else '숏'} {r.ret_pct:+.2f}%" for r in g.itertuples())))
Path(ROOT / "research/reports/m9_walls.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L[8:]))
