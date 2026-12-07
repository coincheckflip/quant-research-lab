# -*- coding: utf-8 -*-
"""
qa_score.py — 사용자 판단(저녁 문답 answers.csv · 실전 my_calls.csv)을 1분봉으로 채점.

  python3 research/tools/qa_score.py                 # research/qa/answers.csv 전부 채점 → 표 출력 + answers_scored.csv
  python3 research/tools/qa_score.py --calls PATH    # my_calls.csv 형식(date_kst,time_kst,...,my_call)도 같이

채점 규칙 (결과 보기 전에 고정, 2026-10-10):
  진입 = 판단 시각 다음 1분봉 시가. 방향 = 롱/숏 (쉼이면 '쉼' 으로 적고 그 뒤 120분 |이동| 1% 미만이면 적중).
  120분 안에 +1% 먼저 = 적중, −1% 먼저 = 실패, 같은 분에 둘 다 = 실패, 둘 다 안 닿으면 120분 뒤 종가 방향으로 반적중(+0.5)/반실패.
  R = 손절 1% 기준 (+1 / −1 / 끝 수익률÷1%), 비용 0.08% 뺌.
  같은 시각 규칙 신호(②·아룬·칼만)는 research/dd/pol_pb2_aroon.csv 가 있으면 같이 표시.
"""
import argparse
import csv
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ET, KST = ZoneInfo("America/New_York"), ZoneInfo("Asia/Seoul")
COST = 0.0008
HOLD = 120
TP = SL = 0.01


def load_1m():
    df = pd.read_csv(ROOT / "toss_data/soxl_lab/SOXL_1m.csv", usecols=["ts_utc", "open", "high", "low", "close"])
    df["t"] = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    return df.sort_values("t").reset_index(drop=True)


def side_of(call):
    c = str(call)
    if "롱" in c:
        return 1
    if "숏" in c:
        return -1
    if "쉼" in c or "관망" in c:
        return 0
    return None


def score(df, t_kst, side):
    t_et = t_kst.astimezone(ET).replace(second=0, microsecond=0)
    # 판단 시각 = 그 시각에 끝난 봉까지 본 것. 진입 = 그 시각에 시작하는 봉(다음 봉)의 시가부터 120개 (정규장 같은 날만)
    fut = df[(df.t >= pd.Timestamp(t_et)) & (df.t.dt.date == t_et.date())].head(HOLD)
    fut = fut[(fut.t.dt.hour * 60 + fut.t.dt.minute) < 16 * 60]
    if len(fut) < 5:
        return None
    e = float(fut.open.iloc[0])
    if side == 0:
        mv = max(fut.high.max() / e - 1, 1 - fut.low.min() / e)
        return dict(entry=e, hit="적중" if mv < 0.01 else "실패", R=0.0, end=(fut.close.iloc[-1] / e - 1) * 100, mins=len(fut))
    for i, r in enumerate(fut.itertuples()):
        up, dn = r.high / e - 1, 1 - r.low / e
        win = up >= TP if side > 0 else dn >= TP
        lose = dn >= SL if side > 0 else up >= SL
        if lose:
            return dict(entry=e, hit="실패", R=-1 - COST / SL, end=side * (r.close / e - 1) * 100, mins=i + 1)
        if win:
            return dict(entry=e, hit="적중", R=1 - COST / SL, end=side * (r.close / e - 1) * 100, mins=i + 1)
    endr = side * (fut.close.iloc[-1] / e - 1)
    return dict(entry=e, hit="반적중" if endr > 0 else "반실패", R=endr / SL - COST / SL, end=endr * 100, mins=len(fut))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", default=str(ROOT / "research/qa/answers.csv"))
    ap.add_argument("--calls", default=None)
    a = ap.parse_args()
    df = load_1m()
    rows = []
    for src, p in (("문답", a.answers), ("실전", a.calls)):
        if not p or not Path(p).exists():
            continue
        with open(p, newline="", encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                d, tm = r.get("date_kst", "").strip(), r.get("time_kst", "").strip()
                if not d.startswith("20") or ":" not in tm:
                    continue
                side = side_of(r.get("my_call", ""))
                if side is None:
                    continue
                t_kst = datetime.strptime(d + " " + tm, "%Y-%m-%d %H:%M").replace(tzinfo=KST)
                s = score(df, t_kst, side)
                rows.append(dict(src=src, date_kst=d, time_kst=tm, call=r.get("my_call", ""), reason=r.get("reason", r.get("note", ""))[:60],
                                 **(s or dict(entry=None, hit="데이터 없음", R=None, end=None, mins=0))))
    T = pd.DataFrame(rows)
    if T.empty:
        print("채점할 판단이 없음")
        return
    out = ROOT / "research/qa/answers_scored.csv"
    T.to_csv(out, index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 200, "display.max_columns", 20, "display.unicode.east_asian_width", True)
    print(T[["src", "date_kst", "time_kst", "call", "entry", "hit", "R", "end", "mins"]].to_string(index=False))
    ok = T[T.hit.isin(["적중", "실패", "반적중", "반실패"])]
    if len(ok):
        print(f"\n합계 {len(ok)}개 · 적중(반적중 포함) {(ok.hit.str.contains('적중')).mean():.0%} · 평균 {ok.R.mean():+.2f}R · 합 {ok.R.sum():+.1f}R")
        for s, g in ok.groupby("src"):
            print(f"  {s}: {len(g)}개 · 적중 {(g.hit.str.contains('적중')).mean():.0%} · 평균 {g.R.mean():+.2f}R")
    print(f"→ {out}")


if __name__ == "__main__":
    main()
