# -*- coding: utf-8 -*-
"""
f025_knn_day — 비슷했던 날(kNN)의 오후 평균 수익률이 크면 따라간다: 10:00 모양이 비슷한 과거 15일을 찾아 이어진 움직임을 본다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-KNN-DAY
  특징 8개·행: f022 와 같은 정의(10:00 이전 값 8개). 목표값 y = 15:55 직전 분봉 종가 / m30 분봉 시가 − 1 (연속 수익률).
  학습: 달 m 의 날들은 [2024-10-01, m) 모든 날(60일 미만이면 쉼) 을 '이웃 후보'로. 특징은 그 후보들의 평균·표준편차로 표준화. 유클리드 거리, k=15.
  실행: 이웃 15일의 y 평균이 ≥ +1.0% 면 롱, ≤ −1.0% 면 숏. m30 시가 진입, 손절 2.5%(sd), 15:55 청산, 하루 1회.
  왜 통할 것 같은가: 변동성·갭·거래량이 비슷한 날은 오후 흐름도 비슷하다는 유사 사례 추론(비모수 — 선형 모델이 못 잡는 모양을 잡을 수 있음).
  왜 안 통할 것 같은가: 차원 8 에 후보 100~400일이면 '가까운' 이웃이 사실상 없다. 평균의 표준오차(≈0.8%)가 문턱(1%)과 비슷해 우연한 큰 평균이 자주 난다.
  사후 착시 위험: 낮음 (k·문턱 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f025_knn_day.py --smoke
  python3 research/harness.py lock research/tests/f025_knn_day.py "설명"
  sh research/py.sh research/tests/f025_knn_day.py
"""
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-KNN-DAY"
MIN_ROWS, K, THR, SD = 60, 15, 0.010, 0.025
OOS_A, OOS_B = H.PERIODS["oos"]


def build_rows():
    by, days = WF.all_period_days()
    one = {d: T.bars(by[d], d, 1) for d in days}
    v30 = {d: sum(b["v"] for b in one[d][:30]) for d in days}
    dl = T.daily()[0]
    rows = []
    for k, d in enumerate(days):
        b = one[d]
        if len(b) < 380 or k < 21:
            continue
        pc = T.prev_ohlc(d)
        pp = T.prev_days(d, 2)
        r20, atr = T.daily_return(d, 20), T.daily_atr(d, 14)
        if pc is None or len(pp) < 2 or r20 is None or atr is None:
            continue
        o0 = b[0]["o"]
        first = b[:30]
        pv = sum((x["h"] + x["l"] + x["c"]) / 3 * x["v"] for x in first)
        vv = sum(x["v"] for x in first)
        avg = sum(v30[x] for x in days[k - 20:k]) / 20
        if vv <= 0 or avg <= 0:
            continue
        f = [first[-1]["c"] / o0 - 1, o0 / pc["c"] - 1, dl[pp[1]]["c"] / dl[pp[0]]["c"] - 1, r20, atr / pc["c"],
             (max(x["h"] for x in first) - min(x["l"] for x in first)) / o0, vv / avg, first[-1]["c"] / (pv / vv) - 1]
        y = b[min(384, len(b) - 1)]["c"] / b[30]["o"] - 1
        rows.append((d, f, y))
    return rows


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    rows = build_rows()
    end = date(2025, 5, 31) if smoke else OOS_B
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        train = [r for r in rows if r[0] < m0]
        if len(train) < MIN_ROWS:
            continue
        n, kdim = len(train), len(train[0][1])
        mu = [sum(r[1][j] for r in train) / n for j in range(kdim)]
        sd = [math.sqrt(sum((r[1][j] - mu[j]) ** 2 for r in train) / n) or 1.0 for j in range(kdim)]
        Z = [([(r[1][j] - mu[j]) / sd[j] for j in range(kdim)], r[2]) for r in train]
        for r in rows:
            if WF.month_key(r[0]) != ym or not (OOS_A <= r[0] <= end):
                continue
            z = [(r[1][j] - mu[j]) / sd[j] for j in range(kdim)]
            nb = sorted(Z, key=lambda a: sum((a[0][j] - z[j]) ** 2 for j in range(kdim)))[:K]
            mean_y = sum(a[1] for a in nb) / K
            side = 1 if mean_y >= THR else (-1 if mean_y <= -THR else 0)
            if side:
                t = T.trade(by[r[0]], r[0], 30, side, sd=SD, hold=360, tag=FAMILY)
                if t:
                    out.append(t)
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
