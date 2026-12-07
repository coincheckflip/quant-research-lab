# -*- coding: utf-8 -*-
"""n_r5.py — m041 프리마켓 진입(비트겟은 24시간이라 가능) · m042 QQQ 프리마켓 동반 여부 필터. 2026-10-13.
[결과 보기 전에 고정]
m041: 기준 pc = 전일 정규장 마지막 종가. 신호 시각 T ∈ {06:00, 07:30, 09:00} ET: x = (T 직전 1분 종가)/pc − 1. |x| ≥ 3% 이면 T 시가에 x 방향 따라(PM1)/반대(PM2). 하루 T 마다 1번.
  청산 X1 = 익절2%·손절2%·09:25 ET 까지 / X2 = 익절3%·손절3%·15:55 / X3 = 익절1.5%·손절2%·120분. 비용 0.08%, 같은 분 손절 우선. 프리마켓 1분봉이 비는 분은 건너뜀(T 시가 봉이 없으면 거래 없음).
m042: n_r2 의 G1(갭 따라)·G2(갭 반대) 에 QQQ 조건 추가 — QQQ 프리 변화 q = QQQ 09:29 종가/QQQ 전일 종가 − 1. 같은 방향 = sign(q)==sign(갭) 이고 |q| ≥ 0.5%.
  GQ1 = G1 신호 & 같은 방향(따라) · GQ2 = G2 신호 & 같은 방향 아님(반대로 베팅: 갭 반대). 청산 E1·E2·E3 (n_r2).
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2  # noqa


def load_full(sym):
    df = pd.read_csv(ROOT / f"toss_data/soxl_lab/{sym}_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date; df["t"] = st.dt.hour * 60 + st.dt.minute
    df = df.drop_duplicates(["d", "t"]).sort_values(["d", "t"])
    out, pc = {}, None
    for d, x in df.groupby("d"):
        rth = x[(x.t >= 570) & (x.t < 960)]
        day = x[(x.t >= 240) & (x.t < 960)]
        if len(rth) >= 330:
            if pc is not None:
                out[d] = dict(day=day.reset_index(drop=True), pc=pc, rth=rth)
            pc = float(rth.close.iloc[-1])
    return out


def sim(day, T, s, tp, sl, tend):
    m = day.t.to_numpy(int); o = day.open.to_numpy(float); h = day.high.to_numpy(float); l = day.low.to_numpy(float); c = day.close.to_numpy(float)
    j = int(np.searchsorted(m, T))
    if j >= len(m) or m[j] != T:
        return None
    e = o[j]; stp, tgt = e * (1 - s * sl), e * (1 + s * tp)
    px = None
    for k in range(j, len(m)):
        if m[k] >= tend:
            px = o[k]; break
        if (l[k] <= stp) if s > 0 else (h[k] >= stp):
            px = stp if k == j else (min(o[k], stp) if s > 0 else max(o[k], stp)); break
        if (h[k] >= tgt) if s > 0 else (l[k] <= tgt):
            px = tgt; break
    if px is None:
        px = c[k]
    return s * (px / e - 1) - R2.COST


def m041(S):
    X = {"X1": (.02, .02, lambda T: 565), "X2": (.03, .03, lambda T: 955), "X3": (.015, .02, lambda T: min(T + 120, 955))}
    res = {}
    vol = []
    for d, D in S.items():
        day, pc = D["day"], D["pc"]
        for T in (360, 450, 540):
            prev = day[day.t == T - 1]
            if prev.empty:
                continue
            x = float(prev.close.iloc[0]) / pc - 1
            if abs(x) < .03:
                continue
            vol.append(float(day[(day.t >= T - 30) & (day.t < T)].volume.sum()))
            for nm, sg in (("PM1", 1), ("PM2", -1)):
                for xn, (tp, sl, te) in X.items():
                    r = sim(day, T, int(np.sign(x)) * sg, tp, sl, te(T))
                    if r is not None:
                        res.setdefault((nm, T, xn), []).append((d, r))
    for key, v in sorted(res.items()):
        print(key, " | ".join(f"{p} {R2.fmt([r for d, r in v if R2.per(d) == p])}" for p in ("앞", "뒤", "새")))
    print("신호 직전30분 거래량 중앙값(주)", np.median(vol) if vol else None)


def m042(S, Q):
    res = {}
    for d, D in S.items():
        if d not in Q:
            continue
        rth, pre, pc = D["rth"], D["day"][D["day"].t < 570], D["pc"]
        o = float(rth.open.iloc[0]); gap = o / pc - 1
        first5 = rth[rth.t < 575]
        if len(first5) < 5:
            continue
        d5 = np.sign(float(first5.close.iloc[-1]) - o)
        qd = Q[d]["day"]; q0 = qd[qd.t == 569]
        if q0.empty:
            continue
        q = float(q0.close.iloc[0]) / Q[d]["pc"] - 1
        agree = np.sign(q) == np.sign(gap) and abs(q) >= .005
        if abs(gap) >= .02:
            sig = {}
            if d5 == np.sign(gap) and agree:
                sig["GQ1"] = int(np.sign(gap))
            if d5 == -np.sign(gap) and not agree:
                sig["GQ2"] = int(-np.sign(gap))
            for nm, s in sig.items():
                for xn, (tp, sl, hold) in R2.EXITS.items():
                    r = R2.run_trade(rth, 575, s, tp, sl, hold)
                    if r is not None:
                        res.setdefault((nm, xn), []).append((d, r))
    for key, v in sorted(res.items()):
        print(key, " | ".join(f"{p} {R2.fmt([r for d, r in v if R2.per(d) == p])}" for p in ("앞", "뒤", "새")))


if __name__ == "__main__":
    S = load_full("SOXL"); Q = load_full("QQQ")
    print("days", len(S), "QQQ days", len(Q))
    m041(S); print("----"); m042(S, Q)
