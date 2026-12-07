# -*- coding: utf-8 -*-
"""n_r4.py — m046 (n_r4 의 앞·뒤 분리판) 국면 분해: 아룬 A0 · 칼만 KF_X_F · ② PB2 를 같은 3개 날 분류로 나눠 본다. 2026-10-13.
[결과 보기 전에 고정] 날 분류 (모두 그날 시작 전 값만): atr_hi = 직전10일 ATR 이 직전 60일 중앙값 초과(엔진 ctx) · D1 = 그날 프리~09:59 에 전일종가 대비 ±5% 이상 간 날
  (장 시작 전 알 수 있음, 단 진입이 10:00 이후이므로 미래정보 아님) · sma50_up = 전일종가 > 50일 평균.
규칙: 아룬 A0(n_r1.py 와 동일, 정규장 5분봉 N25·ema·1%/3%/120분) 의 거래표(dd/n_r1.pkl), 칼만 KF_X_F·② PB2 는 엔진(시장가·BAR2·TP3_120).
출력: 분류별 매매 수·평균 % (앞+뒤 합쳐 / 새 날짜 따로). 20회 미만 칸은 '표본 작음'.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "engine"))
from engine import data as ED, parts as P  # noqa

days = ED.build(end=None, verbose=False)
cat = pd.read_csv(ROOT / "research/dd/n_r2_catalog.csv"); cat["d"] = pd.to_datetime(cat.d).dt.date
d1 = dict(zip(cat.d, cat.d1max.abs() >= .05))
cls = {D.d: dict(atr_hi=bool(D.ctx["atr_hi"]), D1=bool(d1.get(D.d, False)), sma_up=bool(D.ctx["sma50_up"])) for D in days}
res, _, _ = pd.read_pickle(ROOT / "research/dd/n_r1.pkl")
A0 = [(r.d, r.ret) for r in res["A0"].itertuples()]
eng = {}
for nm in ("KF_X_F", "PB2"):
    rows = []
    for D in days:
        sg = P.ENTRIES[nm](D)
        if not sg:
            continue
        s = min(sg, key=lambda k: sg[k][0]); i5, ref = sg[s]
        f = P.fill(D, i5, s, "MKT")
        if f is None:
            continue
        j, e = f
        sd = P.stop_sd(D, i5, s, e, ref, "BAR2")
        if sd is None:
            continue
        r = P.sim(D, j, e, s, sd, i5)
        if r:
            rows.append((D.d, r["TP3_120"][0] * sd))
    eng[nm] = rows
sets = {"아룬A0": A0, "칼만KF_X_F": eng["KF_X_F"], "②PB2": eng["PB2"]}
for flag in ("atr_hi", "D1", "sma_up"):
    print("==", flag)
    for nm, rows in sets.items():
        cells = []
        for val in (True, False):
            for lab, sel in (("앞", lambda d: d <= date(2025, 9, 30)), ("뒤", lambda d: date(2025, 9, 30) < d <= date(2026, 9, 22))):
                x = np.array([r for d, r in rows if d in cls and cls[d][flag] == val and sel(d)])
                n = len(x)
                cells.append(f"{flag}={int(val)} {lab} {n}회 {x.mean() * 100:+.2f}%" if n else f"{flag}={int(val)} {lab} 0회")
        print(nm, "|", " | ".join(cells))
newd = [D.d for D in days if D.d > date(2026, 9, 22)]
print("새 날짜", len(newd), {k: sum(cls[d][k] for d in newd) for k in ("atr_hi", "D1", "sma_up")})
print("앞뒤 비율", {k: round(np.mean([cls[D.d][k] for D in days if D.d <= date(2026, 9, 22)]), 2) for k in ("atr_hi", "D1", "sma_up")})
