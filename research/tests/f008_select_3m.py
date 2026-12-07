# -*- coding: utf-8 -*-
"""
f008_select_3m — 학습 창 3개월 합계 R 1등 규칙 하나(시장 국면이 빨리 바뀐다는 가정)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-SELECT-3M
  무엇을 '스스로' 고르나: 학습 창 3개월 합계 R 1등 규칙 하나(시장 국면이 빨리 바뀐다는 가정)
  학습 창·점수·후보 목록: 창 3개월 · 점수 WF.score_sum · 상위 1개 · 최소 매매 8회 · min_score=None
                          후보 = tests/e*.py 전부 + d001_pc_union_tp3 + h012_pc_union_tp2 (f_common.pool(), 결과 보고 빼지 않음)
  왜 통할 것 같은가: 국면이 빨리 바뀌면 짧은 창이 더 빨리 따라간다.
  왜 안 통할 것 같은가: 창이 짧으면 표본이 적어(min 8회) 우연한 1등이 더 자주 뽑힌다.
  사후 착시 위험: f001 의 창만 바꾼 것 — 같은 아이디어.

트랙 F. 실행
  sh research/py.sh research/tests/f008_select_3m.py --smoke
  python3 research/harness.py lock research/tests/f008_select_3m.py "설명"
  sh research/py.sh research/tests/f008_select_3m.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-SELECT-3M"

# ── 고정 값 ────────────────────────────────────────────
TRAIN_MONTHS, TOP_K, MIN_TRADES, MIN_SCORE = 3, 1, 8, None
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
