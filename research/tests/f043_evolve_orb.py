# -*- coding: utf-8 -*-
"""
f043_evolve_orb — 오프닝 레인지 돌파 32조합(길이·추종/역추세·손절·익절)을 전부 가상 운영하고 매달 직전 6개월 하한 1등을 쓴다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-EVOLVE-ORB
  규칙 틀: 개장 후 OR 분 동안의 고·저(T.opening_range). 신호 = OR 이후 첫 5분봉 중 종가가 OR 고가 위(+1)/저가 아래(−1)인 봉(신호 봉 시작 m = OR ~ 120), 하루 첫 신호만. 진입 = 다음 봉 시가.
    방향 = 신호 방향(추종) 또는 반대(역추세). 손절 = sd(1.5% 또는 2.5%), 익절 = 손절폭의 r 배(1 또는 2), 보유 120분(T.trade).
  격자: OR ∈ {5, 15, 30, 60} × 방향 ∈ {추종, 역추세} × sd ∈ {1.5%, 2.5%} × r ∈ {1, 2} = 32 조합.
  선택: 달 m 은 [m−6개월, m) 에서 평균 R − 표준오차(n ≥ 20) 가 가장 큰 조합 1개(쉬지 않음). 후보 매매는 전 기간 가상 운영. oos 날짜만 출력.
  왜 통할 것 같은가: 돌파가 진짜인 국면(추종)과 가짜인 국면(역추세)·위험 폭이 시기에 따라 바뀌면 재선택이 따라간다.
  왜 안 통할 것 같은가: f036 에서 추종/역추세 갈아타기는 −0.09R 였고, ORB 계열 E 가설 12+개가 모두 불통과였다.
  사후 착시 위험: 낮음.

트랙 F. 실행
  sh research/py.sh research/tests/f043_evolve_orb.py --smoke
  python3 research/harness.py lock research/tests/f043_evolve_orb.py "설명"
  sh research/py.sh research/tests/f043_evolve_orb.py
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

FAMILY = "F-EVOLVE-ORB"
ORS, DIRS, SDS, RS = [5, 15, 30, 60], [1, -1], [0.015, 0.025], [1.0, 2.0]
WIN_B, HOLD = 120, 120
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
    combos = list(product(ORS, DIRS, SDS, RS))
    res = {c: [] for c in combos}
    for d in days:
        b5 = T.bars(by[d], d, 5)
        for orm in ORS:
            orr = T.opening_range(by[d], d, orm)
            if not orr:
                continue
            sig = None
            for i, b in enumerate(b5):
                if not (orm <= b["m"] <= WIN_B) or i + 1 >= len(b5):
                    continue
                s = 1 if b["c"] > orr["h"] else (-1 if b["c"] < orr["l"] else 0)
                if s:
                    sig = (s, b["m"] + 5)
                    break
            if sig is None:
                continue
            for dr, sd, r in product(DIRS, SDS, RS):
                t = T.trade(by[d], d, sig[1], sig[0] * dr, sd=sd, tp_R=r, hold=HOLD, tag=FAMILY)
                if t:
                    res[(orm, dr, sd, r)].append(t)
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
