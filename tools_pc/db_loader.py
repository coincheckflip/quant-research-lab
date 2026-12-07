"""Databento 1분봉 로더 — 분할·기업 이벤트 보정 (2026-10-20)
쓰는 법:  from db_loader import load
          df = load("NVDA")                  # XNAS, 보정, 봉 시작 시각(UTC) 인덱스
          df = load("SOXL", rth=True)        # 정규장 09:30~16:00 ET 만
열: open high low close volume. 가격 = 오늘 기준(분할 전 가격 ÷ 비율), 거래량 × 비율.
주의: XNAS 거래량 = 나스닥 한 곳(전체의 약 20~50%). 거래 없는 분은 행이 없음.
"""
import os, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "toss_data", "databento_1m")
CA = pd.read_csv(os.path.join(HERE, "corp_actions.csv"))

def _raw(sym, src):
    d = pd.read_csv(os.path.join(ROOT, src, f"{sym}.csv.gz"))
    d.index = pd.to_datetime(d.pop("ts_event"), utc=True)
    d = d.astype("float64")
    return d.sort_index()

def _cut(day):  # 그날 00:00 ET (프리마켓 포함 그날부터)
    return pd.Timestamp(day).tz_localize("America/New_York").tz_convert("UTC")

def load(sym, src="XNAS_ITCH", rth=False):
    d = _raw(sym, src)
    ca = CA[CA.sym == sym]
    for _, r in ca.iterrows():
        c = _cut(r.date)
        if r.action == "cut_before": d = d[d.index >= c]
        elif r.action == "cut_after": d = d[d.index < c]
    for _, r in ca[ca.action == "stitch_from"].iterrows():
        prev = load(r.ratio, src)
        d = pd.concat([prev[prev.index < _cut(r.date)], d[d.index >= _cut(r.date)]])
    px = ["open", "high", "low", "close"]
    for _, r in ca[ca.action.isin(["split", "price_only"])].iterrows():
        m = d.index < _cut(r.date); k = float(r.ratio)
        d.loc[m, px] = d.loc[m, px] / k
        if r.action == "split": d.loc[m, "volume"] = d.loc[m, "volume"] * k
    if rth:
        ny = d.index.tz_convert("America/New_York"); t = ny.hour * 60 + ny.minute
        d = d[(t >= 570) & (t < 960)]
    return d
