# -*- coding: utf-8 -*-
"""
f037_select_lcb_top3 — (F-SELECT-LCB 2번째) 하한(평균−표준오차) 상위 3개를 한 계좌로

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-SELECT-LCB  (2번째 — 1번째 f030 평균 +0.06R > 0 이었음)
  무엇을 바꾸나·왜: f030 과 점수·창·최소 매매 수·'점수 ≤ 0 이면 쉼' 모두 같고 **상위 1개 → 상위 3개(H.combine, 점수 순 우선)** 만 바꾼다.
    이유: 1개만 쓰면 그 달 선택이 틀릴 때 변동이 크고(f030 낙폭 −11.5R) 쉬는 달도 많아 매매가 117회로 얇다. 3개로 분산하고 매매 수를 늘린다.
  왜 통할 것 같은가: 하한 기준 상위 3개는 서로 다른 규칙이라 한 선택의 운을 평균하고, f030 에서 합계 1등 선택(−29R)보다 나았던 보수성을 유지한다.
  왜 안 통할 것 같은가: 3위는 하한이 낮아 사실상 노이즈이고, 같은 방향 신호가 겹치면 한 계좌 규칙(앞 진입 우선)이 분산 효과를 지운다.
  사후 착시 위험: 중간 (f030 결과의 얇은 매매·낙폭을 보고 만든 변형).

트랙 F. 실행
  sh research/py.sh research/tests/f037_select_lcb_top3.py --smoke
  python3 research/harness.py lock research/tests/f037_select_lcb_top3.py "설명"
  sh research/py.sh research/tests/f037_select_lcb_top3.py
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
TRAIN_MONTHS, TOP_K, MIN_TRADES, MIN_SCORE = 6, 3, 20, 0.0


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
