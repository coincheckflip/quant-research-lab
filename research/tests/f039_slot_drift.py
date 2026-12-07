# -*- coding: utf-8 -*-
"""
f039_slot_drift — 30분 구간별 '쏠림(드리프트)'을 직전 60일 통계로 스스로 배워, 유의한 구간만 그 방향으로 30분 매매

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-SLOT-DRIFT
  구간: 정규장 m = 30, 60, 90, …, 330 (10:00~15:30 시작 30분 구간 11개). 구간 수익률 r_s(d) = (m=s+29 분봉 종가 / m=s 분봉 시가 − 1).
  학습: 날 d 의 구간 s 에서, 직전 60 거래일의 r_s 평균 μ·표준편차 σ → t = μ/(σ/√60). |t| ≥ 2.0 이면 부호(μ) 방향으로 매매.
  매매: m=s 분봉 시가 진입, 손절 1.5%(sd), 익절 없음, 보유 30분(T.trade hold=30). 구간마다 독립(30분 구간끼리 안 겹침). oos 날짜만 출력.
  왜 통할 것 같은가: 장중 특정 시각에 반복되는 주문 흐름(개장 후 모멘텀, 마감 전 매수/매도, ETF 리밸런싱)이 있으면 직전 60일 평균이 다음에도 이어진다.
  왜 안 통할 것 같은가: 60일 평균의 표준오차가 크고(30분 수익률 σ≈1% 면 SE≈0.13%) 문턱 t≥2 는 우연히도 구간 11개 중 반 개쯤 매일 나온다. 비용 0.15% 가 평균 드리프트보다 크다.
  사후 착시 위험: 낮음.

트랙 F. 실행
  sh research/py.sh research/tests/f039_slot_drift.py --smoke
  python3 research/harness.py lock research/tests/f039_slot_drift.py "설명"
  sh research/py.sh research/tests/f039_slot_drift.py
"""
import math
import statistics as st
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-SLOT-DRIFT"
SLOTS = list(range(30, 331, 30))
LOOK, T_MIN, SD, HOLD = 60, 2.0, 0.015, 30
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    end = date(2025, 5, 31) if smoke else OOS_B
    one = {d: T.bars(by[d], d, 1) for d in days}
    ret = {}
    for d in days:
        b = one[d]
        for s in SLOTS:
            if s + 29 < len(b):
                ret[(d, s)] = b[s + 29]["c"] / b[s]["o"] - 1
    out = []
    for k, d in enumerate(days):
        if d > end or d < OOS_A or k < LOOK:
            continue
        for s in SLOTS:
            xs = [ret[(x, s)] for x in days[k - LOOK:k] if (x, s) in ret]
            if len(xs) < LOOK * 0.8 or st.stdev(xs) == 0:
                continue
            tt = st.mean(xs) / (st.stdev(xs) / math.sqrt(len(xs)))
            if abs(tt) >= T_MIN:
                t = T.trade(by[d], d, s, 1 if tt > 0 else -1, sd=SD, hold=HOLD, tag=FAMILY)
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
