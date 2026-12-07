# -*- coding: utf-8 -*-
"""d_partial.py — 트랙 D '다른 성격의 수익원' D1~D4·D6 부분 재현 (2026-10-13). 데이터 제약: 이 클라우드는 외부 접속이 막혀(yfinance·Binance 000) 저장소의 research/data_ext/daily
 일봉(QQQ·SOXX·IRX 등, 2021-10-13~2026-10-12 약 5년)만 쓴다. SPY·DIA·TQQQ·UPRO 일봉과 1999~2009 합성 검증은 못 함 → '구간 3개 판정' 대신 앞반(~2024-03-31)·뒷반(2024-04-01~)으로 쪼갠다(2022 하락장은 앞반에 포함).
정의(Cowork 사전 점검 그대로, 비용 왕복 0.2%, 숫자 변경 없음):
 D1 월요일 시가 < 직전 25일 종가 평균(금요일까지) → 월 시가 매수 · 화 종가 매도 (월·화 모두 거래일일 때만). 대조: 조건 없이 모든 월요일.
 D2 월 마지막 거래일 종가 매수 → 다음 달 3번째 거래일 종가 매도.
 D3 RSI(2, Wilder) < 10 & 종가 > 200일 평균 → 그날 종가 매수 → 이후 처음 종가 > 5일 평균인 날 종가 매도 (보유 중 신호 무시). 종가 체결 가정(낙관).
 D4 월말 종가 > 200일 평균이면 다음 달 보유, 아니면 현금 (월말 판정). 그냥 보유와 비교.
 D6 종가 매수 → 다음 날 시가 매도 (매일).
 3배 합성 = 일간 수익률 ×3 − 보수 연 0.95% − 차입 2×IRX(3개월물 %)/252 (일별, 보유일만). 같은 규칙을 QQQ(1배)·QQQ×3(TQQQ 근사)·SOXX×3(SOXL 근사)로.
"""
import numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "research/data_ext/daily"
COST = 0.002
irx = pd.read_csv(D / "IRX.csv", parse_dates=["date"]).set_index("date")["Close"]
HALF = pd.Timestamp("2024-03-31")


def load(n):
    return pd.read_csv(D / f"{n}.csv", parse_dates=["date"]).set_index("date")[["Open", "Close"]].astype(float)


def lev_daily(df, k):          # 일간 수익률(종가→종가) k배 − 비용
    r = df.Close.pct_change()
    if k == 1: return r
    fin = (0.0095 + 2 * irx.reindex(df.index).ffill().fillna(0) / 100) / 252
    return k * r - fin


SAVE = {}


def stats(rows, label):
    SAVE[(CUR[0], label)] = rows.ret.values.tolist() if not rows.empty else []
    """rows: DataFrame(entry, exit, ret) ret 은 비용 반영 후"""
    if rows.empty: return f"{label}: 0회"
    r = rows.ret.values; a = rows[rows.entry <= HALF].ret; b = rows[rows.entry > HALF].ret
    eq = np.cumprod(1 + r); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
    yrs = (rows.exit.max() - rows.entry.min()).days / 365.25
    hold = sum((e - s).days for s, e in zip(rows.entry, rows.exit)) / ((rows.exit.max() - rows.entry.min()).days)
    return (f"{label}: {len(r)}회 승률 {np.mean(r>0):.0%} 평균 {r.mean()*100:+.2f}% | 앞반 {len(a)}회 {a.mean()*100 if len(a) else float('nan'):+.2f}% 뒷반 {len(b)}회 {b.mean()*100 if len(b) else float('nan'):+.2f}%"
            f" | 최악 {r.min()*100:+.1f}% 낙폭 {((eq/pk-1).min())*100:.0f}% 복리연 {(eq[-1]**(1/yrs)-1)*100:+.1f}% 노출 {hold:.0%}")


def run(name, k):
    df = load(name); c, o = df.Close, df.Open; dr = lev_daily(df, k)
    idx = df.index; out = {}
    # 일별 누적 곱 함수: 진입 종가일 i → 청산 종가일 j : prod(1+dr[i+1..j])−1
    def hold_ret(i, j):
        return float(np.prod(1 + dr.iloc[i + 1:j + 1].values) - 1)
    sma25 = c.rolling(25).mean().shift(1); sma200 = c.rolling(200).mean(); sma5 = c.rolling(5).mean()
    # D1
    rows, base = [], []
    for t in range(1, len(idx) - 1):
        if idx[t].weekday() == 0 and idx[t + 1].weekday() == 1 and np.isfinite(sma25.iloc[t]):
            a = c.iloc[t] / o.iloc[t] - 1; b = c.iloc[t + 1] / c.iloc[t] - 1
            if k == 1: r = c.iloc[t + 1] / o.iloc[t] - 1
            else: r = (1 + k * a) * (1 + k * b - (0.0095 + 2 * irx.reindex(idx).ffill().iloc[t + 1] / 100) / 252) - 1
            rows_ = (idx[t], idx[t + 1], r - COST)
            base.append(rows_)
            if o.iloc[t] < sma25.iloc[t]: rows.append(rows_)
    out["D1"] = stats(pd.DataFrame(rows, columns=["entry", "exit", "ret"]), "D1 월시가<25일선")
    out["D1대조"] = stats(pd.DataFrame(base, columns=["entry", "exit", "ret"]), "D1 대조(모든 월요일)")
    # D2
    ym = pd.Series(idx.to_period("M"), index=idx); last = ym.groupby(ym).apply(lambda s: s.index[-1])
    rows = []
    for p in list(last.index)[:-1]:
        i = idx.get_loc(last[p]); nxt = ym[ym == p + 1].index
        if len(nxt) < 3: continue
        j = idx.get_loc(nxt[2]); rows.append((idx[i], idx[j], hold_ret(i, j) - COST))
    out["D2"] = stats(pd.DataFrame(rows, columns=["entry", "exit", "ret"]), "D2 월말→3번째 거래일")
    # D3
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/2, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/2, adjust=False).mean()
    rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    rows = []; t = 201
    while t < len(idx) - 1:
        if rsi.iloc[t] < 10 and c.iloc[t] > sma200.iloc[t]:
            j = t + 1
            while j < len(idx) - 1 and not (c.iloc[j] > sma5.iloc[j]): j += 1
            rows.append((idx[t], idx[j], hold_ret(t, j) - COST)); t = j + 1
        else: t += 1
    out["D3"] = stats(pd.DataFrame(rows, columns=["entry", "exit", "ret"]), "D3 RSI2<10 & 200일선 위")
    # D6
    r6 = (o.shift(-1) / c - 1).dropna()
    rows = pd.DataFrame({"entry": r6.index, "exit": r6.index + pd.Timedelta(days=1), "ret": (r6.values - COST)})
    if k == 1: out["D6"] = stats(rows, "D6 오버나이트(1배)")
    # D4
    held = pd.Series(0.0, index=idx); me = ym.groupby(ym).apply(lambda s: s.index[-1])
    for p in list(me.index)[:-1]:
        i = idx.get_loc(me[p])
        if i >= 200 and c.iloc[i] > sma200.iloc[i]:
            nxt = ym[ym == p + 1].index
            held.loc[nxt] = 1.0
    stv = held.shift(0)
    strat = (1 + (stv * dr.fillna(0))).cumprod(); bh = (1 + dr.fillna(0)).cumprod()
    yrs = (idx[-1] - idx[0]).days / 365.25
    def dd(x): return ((x / x.cummax()) - 1).min() * 100
    out["D4"] = f"D4 200일선 위만 보유: 연 {(strat.iloc[-1]**(1/yrs)-1)*100:+.1f}% 낙폭 {dd(strat):.0f}% 노출 {stv.mean():.0%} | 그냥 보유: 연 {(bh.iloc[-1]**(1/yrs)-1)*100:+.1f}% 낙폭 {dd(bh):.0f}%"
    return out


CUR = [None]
for name, k in (("QQQ", 1), ("QQQ", 3), ("SOXX", 1), ("SOXX", 3)):
    print(f"=== {name} ×{k}"); CUR[0] = f"{name}x{k}"
    for kk, v in run(name, k).items(): print("  " + v)

import json, sys
sys.path.insert(0, str(ROOT / "research/tools"))
import s_mc
for (tag, lab), r in SAVE.items():
    if tag in ("QQQx1", "SOXXx1") and (lab.startswith("D1 월시가") or lab.startswith("D3")) and r:
        s_mc.add_rule("daily", f"{lab.split()[0]} {tag} (일봉 5년)", r, 1254)
