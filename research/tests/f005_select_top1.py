# -*- coding: utf-8 -*-
"""
f005_select_top1 — 매달 직전 6개월 합계 R 1등 규칙 하나만 그 달에 쓴다(전략 모멘텀)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-SELECT-TOP1
  무엇을 '스스로' 고르나: 매달 직전 6개월 합계 R 1등 규칙 하나만 그 달에 쓴다(전략 모멘텀)
  학습 창·점수·후보 목록: 창 6개월 · 점수 WF.score_sum · 상위 1개 · 최소 매매 10회 · min_score=None
                          후보 = tests/e*.py 전부 + d001_pc_union_tp3 + h012_pc_union_tp2 (f_common.pool(), 결과 보고 빼지 않음)
  왜 통할 것 같은가: 최근 반년 이긴 규칙이 다음 달에도 이긴다면(국면 지속) 114개 풀에서 알아서 뽑힌다.
  왜 안 통할 것 같은가: 114개 중 1등은 대부분 운 좋은 규칙(다중비교) — 다음 달엔 평균으로 돌아간다. 1개만 쓰므로 변동 큼.
  사후 착시 위험: 후보 규칙 자체는 2025-10~ 전체를 보고 만든 것이라 후보 풀에 후견 편향이 있다(고르는 방법만 워크포워드).

트랙 F. 실행
  sh research/py.sh research/tests/f005_select_top1.py --smoke
  python3 research/harness.py lock research/tests/f005_select_top1.py "설명"
  sh research/py.sh research/tests/f005_select_top1.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-SELECT-TOP1"

# ── 고정 값 ────────────────────────────────────────────
TRAIN_MONTHS, TOP_K, MIN_TRADES, MIN_SCORE = 6, 1, 10, None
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
