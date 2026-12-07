# -*- coding: utf-8 -*-
"""
f046_tsmom_select — 가격 모멘텀/반전 16조합(되돌아보는 길이·방향·손절)을 전부 가상 운영하고 매달 직전 6개월 하한 1등을 쓴다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-TSMOM-SELECT
  규칙 틀: 30분 간격 결정 시각 m = 30, 60, …, 300. 결정 시각에 직전 L 개 5분봉 수익률 r = c[m−5]/c[m−5−5L] − 1 (m−5 시작 봉이 마지막 완성 봉; 오늘 봉만으로 모자라면 건너뜀).
    |r| ≥ 0.5% 이면 신호. 방향 = r 부호(모멘텀 +1) 또는 반대(반전 −1). 진입 = m 분 시가, 손절 sd, 익절 sd(1:1), 보유 60분(T.trade). 앞 매매 청산 뒤에만 다음 진입(포지션 하나).
  격자: L ∈ {6, 12, 24, 36}(30·60·120·180분) × 방향 ∈ {모멘텀, 반전} × sd ∈ {1.5%, 2.5%} = 16 조합.
  선택: 달 m 은 [m−6개월, m) 에서 평균 R − 표준오차(n ≥ 20) 가 가장 큰 조합 1개(쉬지 않음). 후보 가상 운영은 전 기간, oos 날짜만 출력.
  왜 통할 것 같은가: 모멘텀과 반전이 번갈아 우세한 국면을 월별 재선택이 쫓는다(시계열 모멘텀 연구).
  왜 안 통할 것 같은가: 16개 중 6개월 1등은 운이고 f021·f036 에서 추종/역추세 갈아타기가 모두 약했다.
  사후 착시 위험: 낮음.

트랙 F. 실행
  sh research/py.sh research/tests/f046_tsmom_select.py --smoke
  python3 research/harness.py lock research/tests/f046_tsmom_select.py "설명"
  sh research/py.sh research/tests/f046_tsmom_select.py
"""
import math
import statistics as st
import sys
from datetime import date
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-TSMOM-SELECT"
LS, DIRS, SDS = [6, 12, 24, 36], [1, -1], [0.015, 0.025]
SLOTS, THR, HOLD = list(range(30, 301, 30)), 0.005, 60
TRAIN_MONTHS, MIN_TRADES = 6, 20
OOS_A, OOS_B = H.PERIODS["oos"]


def score_lcb(R):
    if len(R) < 20 or st.stdev(R) == 0:
        return float("-inf")
    return st.mean(R) - st.stdev(R) / math.sqrt(len(R))


def all_combo_trades(smoke=False):
    by, days = WF.all_period_days()
    if smoke:
        days = [d for d in days if d <= date(2025, 5, 31)]
    combos = list(product(LS, DIRS, SDS))
    res = {c: [] for c in combos}
    for d in days:
        b5 = T.bars(by[d], d, 5)
        pos = {b["m"]: i for i, b in enumerate(b5)}
        busy = {c: None for c in combos}
        for m in SLOTS:
            i = pos.get(m - 5)
            if i is None:
                continue
            for c in combos:
                L, dr, sd = c
                if i - L < 0:
                    continue
                r = b5[i]["c"] / b5[i - L]["c"] - 1
                if abs(r) < THR:
                    continue
                if busy[c] is not None and T.t_utc(d, m) < busy[c]:
                    continue
                t = T.trade(by[d], d, m, (1 if r > 0 else -1) * dr, sd=sd, tp=sd, hold=HOLD, tag=FAMILY)
                if t:
                    res[c].append(t)
                    busy[c] = t["t_out"]
    return res


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    res = all_combo_trades(smoke)
    cands = {"_".join(map(str, c)): v for c, v in res.items()}
    end = date(2025, 5, 31) if smoke else None
    tr, picks = WF.walk_forward_select(cands, train_months=TRAIN_MONTHS, top_k=1, score=score_lcb,
                                       min_trades=MIN_TRADES, min_score=None, end=end)
    if smoke:
        for p in picks:
            print("  ", p)
    return tr


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
