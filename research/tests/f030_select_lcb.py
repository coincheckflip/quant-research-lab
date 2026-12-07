# -*- coding: utf-8 -*-
"""
f030_select_lcb — 다중 비교를 의식한 보수적 선택: 직전 6개월 '평균 R − 1×표준오차'(하한) 1등만 쓰고, 하한이 0 이하면 쉰다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-SELECT-LCB
  후보: f_common.load_pool() 116개 전부. 점수 = mean(R) − 1.0 × stdev(R)/√n (n ≥ 20 일 때만, 그 외 후보 제외). 학습 창 6개월. 상위 1개. 점수 ≤ 0 이면 그 달 쉼.
  (f005~f008 의 '합계 1등' 은 운 좋은 1등을 골랐다. 여기서는 표본이 작거나 변동이 큰 규칙에 벌점을 준다 — 쉬는 달이 많으면 매매 수 110회에 못 미칠 수 있다.)
  왜 통할 것 같은가: 합계 1등의 문제가 다중 비교의 운이면, 하한(LCB) 기준은 운 좋은 규칙을 덜 뽑는다.
  왜 안 통할 것 같은가: 풀에 진짜 우위가 거의 없어(옵션 14/116 만 oos 양수) 하한이 양수인 규칙이 없거나, 있어도 운. 쉬는 달이 많아 매매 수 미달.
  사후 착시 위험: 낮음 (f005 결과를 본 뒤 만든 변형이지만 값은 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f030_select_lcb.py --smoke
  python3 research/harness.py lock research/tests/f030_select_lcb.py "설명"
  sh research/py.sh research/tests/f030_select_lcb.py
"""
import math
import statistics as st
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-SELECT-LCB"
TRAIN_MONTHS, TOP_K, MIN_TRADES, MIN_SCORE = 6, 1, 20, 0.0


def score_lcb(R):
    if len(R) < 20 or st.stdev(R) == 0:
        return float("-inf")
    return st.mean(R) - st.stdev(R) / math.sqrt(len(R))


def oos_trades(smoke=False):
    cands = FC.load_pool()
    end = date(2025, 5, 31) if smoke else None
    tr, picks = WF.walk_forward_select(cands, train_months=TRAIN_MONTHS, top_k=TOP_K, score=score_lcb,
                                       min_trades=MIN_TRADES, min_score=MIN_SCORE, end=end)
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
