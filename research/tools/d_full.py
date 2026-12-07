# -*- coding: utf-8 -*-
"""d_full.py — 트랙 D 전 구간 재현 (사용자 PC 가 받아 올린 research/data_ext/daily_long/ 일봉: SPY 1993~·QQQ 1999~·DIA 1998~·TQQQ 2010~·UPRO 2009~). 정의·숫자는 d_partial.py 와 같음(Cowork 사전 점검, 비용 왕복 0.2%).
구간 3개(queue_m.md 트랙 D 판정): ① ~2009-12-31(닷컴·2008 하락장 포함) ② 2010-01~2017-12 ③ 2018-01~2026-09-22. 판정: 구간 모두 거래당 평균 > 0 이면 후보.
3배 합성: 일간 수익률 ×3 − 보수 연 0.95% − 차입 2×3.0%/년(고정 가정; 과거 금리 이력이 없어 일정 3%로 단순화 — 2000년대 초 5~6%, 2010년대 0~2% 이므로 오차 있음, 민감도는 보고서에).
D1 월요일 시가 < 직전 25일 종가 평균(금요일까지) → 월 시가 매수·화 종가 매도 / D1b = D1 + 월요일 종가 기준 손절 −5%(월요일 종가 수익률 ≤ −5% 면 월 종가 청산, 화요일 안 감) /
D1c = 25일선 대신 '지난주 하락'(직전 금요일 종가 < 직전 주 월요일 시가) / D2 월말 종가→다음 달 3번째 거래일 종가 / D3 RSI(2)<10 & 종가>200일선 → 종가>5일선 되는 날 종가 청산 / D4 월말 종가>200일선이면 다음 달 보유 / D6 종가→다음 시가.
(D1b·D1c 는 계열 변형 2번, 결과 보기 전 정의.)
"""
import numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "research/data_ext/daily_long"
COST = 0.002; FIN = 0.0095 / 252 + 2 * 0.03 / 252
END = pd.Timestamp("2026-09-22")
PER = [("①~2009", pd.Timestamp("1900-01-01"), pd.Timestamp("2009-12-31")), ("②2010~17", pd.Timestamp("2010-01-01"), pd.Timestamp("2017-12-31")), ("③2018~", pd.Timestamp("2018-01-01"), END)]
def load(n):
    df = pd.read_csv(D / f"{n}.csv", parse_dates=["Date"]).set_index("Date")[["Open", "Close"]].astype(float)
    return df[df.index <= END]
def lev_daily(df, k, real=False):
    r = df.Close.pct_change()
    return r if k == 1 else k * r - FIN
def pstat(rows):
    out = []
    for lab, a, b in PER:
        x = rows[(rows.entry >= a) & (rows.entry <= b)] if len(rows) else rows
        if not len(x): out.append(f"{lab}: 0회"); continue
        r = x.ret.values; out.append(f"{lab}: {len(r)}회 {np.mean(r>0):.0%} {r.mean()*100:+.2f}%")
    return " | ".join(out)
def tail(rows):
    if not len(rows): return ""
    r = rows.ret.values; eq = np.cumprod(1 + np.maximum(-1, r)); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
    yrs = (rows.exit.max() - rows.entry.min()).days / 365.25
    return f"최악 {r.min()*100:+.1f}% 낙폭 {((eq/pk-1).min())*100:.0f}% 연 {(eq[-1]**(1/yrs)-1)*100:+.1f}% (전체 {len(r)}회 {r.mean()*100:+.2f}%)"
def run(name, k, label):
    df = load(name); c, o = df.Close, df.Open; dr = lev_daily(df, k); idx = df.index; res = {}
    def hold_ret(i, j): return float(np.prod(1 + dr.iloc[i + 1:j + 1].values) - 1)
    sma25 = c.rolling(25).mean().shift(1); sma200 = c.rolling(200).mean(); sma5 = c.rolling(5).mean()
    d1, d1b, d1c, base = [], [], [], []
    for t in range(1, len(idx) - 1):
        if idx[t].weekday() == 0 and idx[t + 1].weekday() == 1:
            a = c.iloc[t] / o.iloc[t] - 1; b = c.iloc[t + 1] / c.iloc[t] - 1
            if k == 1: r2 = c.iloc[t + 1] / o.iloc[t] - 1; r1 = a
            else: r1 = k * a; r2 = (1 + k * a) * (1 + k * b - FIN) - 1
            full = (idx[t], idx[t + 1], r2 - COST); base.append(full)
            if np.isfinite(sma25.iloc[t]) and o.iloc[t] < sma25.iloc[t]:
                d1.append(full)
                d1b.append(full if r1 > -0.05 else (idx[t], idx[t], r1 - COST))
            # D1c 지난주 하락
            pm = [q for q in range(max(0, t - 8), t) if idx[q].weekday() == 0]
            if pm and c.iloc[t - 1] < o.iloc[pm[-1]]: d1c.append(full)
    R = lambda x: pd.DataFrame(x, columns=["entry", "exit", "ret"])
    res["D1"] = R(d1); res["D1b"] = R(d1b); res["D1c"] = R(d1c); res["D1대조"] = R(base)
    ym = pd.Series(idx.to_period("M"), index=idx); last = ym.groupby(ym).apply(lambda s: s.index[-1]); rows = []
    for p in list(last.index)[:-1]:
        i = idx.get_loc(last[p]); nxt = ym[ym == p + 1].index
        if len(nxt) < 3: continue
        j = idx.get_loc(nxt[2]); rows.append((idx[i], idx[j], hold_ret(i, j) - COST))
    res["D2"] = R(rows)
    dd = c.diff(); up = dd.clip(lower=0).ewm(alpha=1/2, adjust=False).mean(); dn = (-dd.clip(upper=0)).ewm(alpha=1/2, adjust=False).mean(); rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    rows = []; t = 201
    while t < len(idx) - 1:
        if rsi.iloc[t] < 10 and c.iloc[t] > sma200.iloc[t]:
            j = t + 1
            while j < len(idx) - 1 and not (c.iloc[j] > sma5.iloc[j]): j += 1
            rows.append((idx[t], idx[j], hold_ret(t, j) - COST)); t = j + 1
        else: t += 1
    res["D3"] = R(rows)
    if k == 1:
        r6 = (o.shift(-1) / c - 1).dropna(); res["D6"] = R(list(zip(r6.index, r6.index + pd.Timedelta(days=1), r6.values - COST)))
    held = pd.Series(0.0, index=idx); me = ym.groupby(ym).apply(lambda s: s.index[-1])
    for p in list(me.index)[:-1]:
        i = idx.get_loc(me[p])
        if i >= 200 and c.iloc[i] > sma200.iloc[i]: held.loc[ym[ym == p + 1].index] = 1.0
    strat = (1 + held * dr.fillna(0)).cumprod(); bh = (1 + dr.fillna(0)).cumprod(); yrs = (idx[-1] - idx[0]).days / 365.25
    dd_ = lambda x: ((x / x.cummax()) - 1).min() * 100
    seg = []
    for lab, a, b in PER:
        m = (idx >= a) & (idx <= b)
        if m.sum() < 50: continue
        s_, b_ = (1 + held[m] * dr[m].fillna(0)).cumprod(), (1 + dr[m].fillna(0)).cumprod(); y = m.sum() / 252
        seg.append(f"{lab}: 전략 연 {(s_.iloc[-1]**(1/y)-1)*100:+.1f}% 낙폭 {dd_(s_):.0f}% | 보유 연 {(b_.iloc[-1]**(1/y)-1)*100:+.1f}% 낙폭 {dd_(b_):.0f}%")
    res["D4"] = " ; ".join(seg)
    print(f"=== {label} ({idx[0].date()}~)")
    for kk, v in res.items():
        print(f"  {kk}: " + (pstat(v) + " || " + tail(v) if isinstance(v, pd.DataFrame) else v))
    return res
for name, k, label in (("QQQ", 1, "QQQ 1배"), ("QQQ", 3, "QQQ×3 합성(TQQQ 근사)"), ("SPY", 1, "SPY 1배"), ("SPY", 3, "SPY×3 합성(UPRO 근사)"), ("DIA", 1, "DIA 1배"), ("TQQQ", 1, "TQQQ 실제"), ("UPRO", 1, "UPRO 실제")):
    run(name, k, label)
