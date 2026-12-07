# -*- coding: utf-8 -*-
"""
f007_select_rest — TOP1 과 같되 1등의 직전 6개월 합계가 0 이하면 그 달은 쉰다(min_score=0)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-SELECT-REST
  무엇을 '스스로' 고르나: TOP1 과 같되 1등의 직전 6개월 합계가 0 이하면 그 달은 쉰다(min_score=0)
  학습 창·점수·후보 목록: 창 6개월 · 점수 WF.score_sum · 상위 1개 · 최소 매매 10회 · min_score=0
                          후보 = tests/e*.py 전부 + d001_pc_union_tp3 + h012_pc_union_tp2 (f_common.pool(), 결과 보고 빼지 않음)
  왜 통할 것 같은가: 이기던 규칙이 없는 달은 쉬면 큰 손실을 피한다.
  왜 안 통할 것 같은가: 쉬는 달이 많으면 매매 110회에 못 미친다. 1등이 계속 양수라서 사실상 f001 과 같을 수 있다.
  사후 착시 위험: f001 과 거의 같은 구조 — 같은 아이디어의 변형이라 별도 계열(F-SELECT-REST)로 쓰되 독립 증거로 치지 않는다.

트랙 F. 실행
  sh research/py.sh research/tests/f007_select_rest.py --smoke
  python3 research/harness.py lock research/tests/f007_select_rest.py "설명"
  sh research/py.sh research/tests/f007_select_rest.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-SELECT-REST"

# ── 고정 값 ────────────────────────────────────────────
TRAIN_MONTHS, TOP_K, MIN_TRADES, MIN_SCORE = 6, 1, 10, 0
SCORE = WF.score_sum
# ─────────────────────────────────────────────────────


def oos_trades(smoke=False):
    cands = FC.load_pool()
    end = date(2025, 5, 31) if smoke else None
    tr, picks = WF.walk_forward_select(cands, train_months=TRAIN_MONTHS, top_k=TOP_K, score=SCORE,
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
