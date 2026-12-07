# -*- coding: utf-8 -*-
"""n_r8.py — m045 PM2 다른 종목 재현(독립 표본) + 요일·전일 방향 분해. 2026-10-13.
[결과 보기 전에 고정]
종목별 같은 PM2 규칙(T=06:00·07:30 ET, x = T 직전 종가/전일 정규장 종가−1 의 반대): NVDA·AMD·MU·AVGO·TSM 은 문턱 3%·익절3%·손절3% (SOXL 과 같음),
 SOXX·QQQ 는 SOXL 의 약 1/3 변동이라 문턱 1%·익절 1%·손절 1%. 청산 15:55, 비용 0.08%(종목마다 같게 가정; 개별주 실제 비용은 다를 수 있음).
SOXL 분해(PM2a/PM2b X2): 요일별 · 전일 정규장 수익률 부호 ≷ x 부호(같은 방향=전일 추세 이어진 날) 별 · 전일 정규장 마지막 30분 수익률과 x 부호가 같은지.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import n_r5 as R5, n_r2 as R2


def run(sym, th, tp, sl):
    S = R5.load_full(sym)
    res = {}
    for T in (360, 450):
        v = []
        for d, D in S.items():
            day, pc = D["day"], D["pc"]
            p = day[day.t == T - 1]
            if p.empty:
                continue
            x = float(p.close.iloc[0]) / pc - 1
            if abs(x) < th:
                continue
            r = R5.sim(day, T, -int(np.sign(x)), tp, sl, 955)
            if r is not None:
                v.append((d, r))
        res[T] = v
    return res


for sym, th, tp, sl in (("NVDA", .03, .03, .03), ("AMD", .03, .03, .03), ("MU", .03, .03, .03), ("AVGO", .03, .03, .03), ("TSM", .03, .03, .03), ("SOXX", .01, .01, .01), ("QQQ", .01, .01, .01)):
    try:
        res = run(sym, th, tp, sl)
    except Exception as e:
        print(sym, "오류", e); continue
    for T, v in res.items():
        print(sym, T, " | ".join(f"{p} {R2.fmt([r for d, r in v if R2.per(d) == p])}" for p in ("앞", "뒤", "새")))

S = R5.load_full("SOXL")
ds = sorted(S)
rows = []
for i, d in enumerate(ds):
    D = S[d]; day, pc = D["day"], D["pc"]
    for T in (360, 450):
        p = day[day.t == T - 1]
        if p.empty:
            continue
        x = float(p.close.iloc[0]) / pc - 1
        if abs(x) < .03:
            continue
        rth_prev = S[ds[i - 1]]["rth"] if i else None
        pr = (float(rth_prev.close.iloc[-1]) / float(rth_prev.open.iloc[0]) - 1) if rth_prev is not None else np.nan
        last30 = (float(rth_prev.close.iloc[-1]) / float(rth_prev[rth_prev.t == 929].open.iloc[0]) - 1) if rth_prev is not None and (rth_prev.t == 929).any() else np.nan
        r = R5.sim(day, T, -int(np.sign(x)), .03, .03, 955)
        if r is None:
            continue
        rows.append(dict(d=d, T=T, x=x, r=r, wd=d.weekday(), prev_same=np.sign(pr) == np.sign(x), last30_same=np.sign(last30) == np.sign(x), per=R2.per(d)))
df = pd.DataFrame(rows)
for T in (360, 450):
    q = df[df["T"] == T]
    print("== T", T)
    for col in ("wd", "prev_same", "last30_same"):
        g = q.groupby([col, "per"]).r.agg(["count", "mean"])
        print(col, {f"{k[0]}|{k[1]}": f"{int(v['count'])}회 {v['mean'] * 100:+.2f}%" for k, v in g.iterrows()})
