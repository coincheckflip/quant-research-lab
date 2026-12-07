# -*- coding: utf-8 -*-
"""n_r2b.py — R2 질문 B (m036): '이미 많이 간 날' 의 ② 신호 성적. 2026-10-13.
[결과 보기 전에 고정] ② = 엔진 PB2·시장가·BAR2 손절, 하루 1번(먼저 나온 방향). 청산 TP3_120(익절3%/120분)과 TP2_120, 그리고 추가로 익절 1.5%·손절=BAR2 손절·120분(P15).
구간(신호 방향으로 본 '이미 간 거리' mv = s·(진입가/전일종가−1)): mv<0 / 0~3% / 3~5% / ≥5%.  보조: 개장 후 이동 s·(진입가/시가−1) ≥ 3% 여부.
출력: 구간별 매매 수·TP3 도달률·2시간 시간청산 비율·평균%(앞·뒤·새 합쳐, 표본이 작아 기간 분해는 매매 수만).
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT / "research" / "engine"))
from engine import data as ED, parts as P  # noqa

days = ED.build(end=None, verbose=False)
rows = []
for D in days:
    sg = P.ENTRIES["PB2"](D)
    if not sg:
        continue
    s = min(sg, key=lambda k: sg[k][0])
    i5, ref = sg[s]
    f = P.fill(D, i5, s, "MKT")
    if f is None:
        continue
    j, e = f
    sd = P.stop_sd(D, i5, s, e, ref, "BAR2")
    if sd is None:
        continue
    res = P.sim(D, j, e, s, sd, i5)
    if not res:
        continue
    # 익절 1.5% 별도
    end = int(np.searchsorted(D.m, P.EOD_M))
    h, l, c, o = D.h[j:end], D.l[j:end], D.c[j:end], D.o[j:end]
    fav = s * ((h if s > 0 else l) / e - 1); adv = s * ((l if s > 0 else h) / e - 1); cr = s * (c / e - 1)
    kS = next((k for k in range(len(c)) if adv[k] <= -sd), None); kT = next((k for k in range(len(c)) if fav[k] >= .015), None)
    kE = min(len(c) - 1, 119)
    if kS is not None and kS <= kE and (kT is None or kS <= kT):
        r15 = -sd
    elif kT is not None and kT <= kE:
        r15 = .015
    else:
        r15 = cr[kE]
    rows.append(dict(d=D.d, s=s, mv=s * (e / D.ctx["pc"] - 1), mvo=s * (e / D.o[0] - 1), gap=D.ctx["gap"], sd=sd,
                     r3=res["TP3_120"][0] * sd, r2=res["TP2_120"][0] * sd, r15=r15 - 0.0008,
                     hit3=res["TP3_120"][0] * sd + 0.0008 > 0.0299, t_in=int(D.m[j])))
import pandas as pd
T = pd.DataFrame(rows)
T["per"] = T.d.map(lambda d: "앞" if d <= date(2025, 9, 30) else ("뒤" if d <= date(2026, 9, 22) else "새"))
T["bk"] = pd.cut(T.mv, [-9, 0, .03, .05, 9], labels=["<0", "0~3%", "3~5%", "≥5%"], right=False)
T.to_csv(ROOT / "research/dd/n_r2b_trades.csv", index=False)
print("② 신호일", len(T), T.per.value_counts().to_dict())
g = T.groupby("bk", observed=True)
print(pd.DataFrame({"n": g.size(), "앞": g.apply(lambda x: (x.per == "앞").sum()), "뒤": g.apply(lambda x: (x.per == "뒤").sum()), "새": g.apply(lambda x: (x.per == "새").sum()),
                    "TP3도달": g.hit3.mean(), "r3%": g.r3.mean() * 100, "r2%": g.r2.mean() * 100, "r1.5%": g.r15.mean() * 100, "손절폭": g.sd.mean() * 100}).round(2).to_string())
for p in ("앞", "뒤", "새"):
    x = T[T.per == p]; g = x.groupby("bk", observed=True)
    print(p, g.apply(lambda y: f"{len(y)}회 r3 {y.r3.mean()*100:+.2f}% r15 {y.r15.mean()*100:+.2f}%").to_dict())
for lo in (.03,):
    x = T[T.mvo >= lo]; print("개장후 같은방향 ≥3% 이미 간:", len(x), "r3", x.r3.mean() * 100, "hit3", x.hit3.mean(), "| 나머지", len(T) - len(x), T[T.mvo < lo].r3.mean() * 100)
print("전체 r3 %.2f%% hit3 %.2f" % (T.r3.mean() * 100, T.hit3.mean()))
print(T[T.d >= date(2026, 9, 23)][["d", "s", "mv", "mvo", "gap", "r3", "t_in"]].round(3).to_string())
