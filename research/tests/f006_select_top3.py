# -*- coding: utf-8 -*-
"""
f006_select_top3 — 매달 직전 6개월 t값 상위 3개 규칙을 한 계좌(H.combine)로 쓴다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-SELECT-TOP3
  무엇을 '스스로' 고르나: 매달 직전 6개월 t값 상위 3개 규칙을 한 계좌(H.combine)로 쓴다
  학습 창·점수·후보 목록: 창 6개월 · 점수 WF.score_t · 상위 3개 · 최소 매매 10회 · min_score=None
                          후보 = tests/e*.py 전부 + d001_pc_union_tp3 + h012_pc_union_tp2 (f_common.pool(), 결과 보고 빼지 않음)
  왜 통할 것 같은가: 한 개 대신 3개를 섞으면 운 좋은 1등 의존이 줄고 매매 수가 늘어 110회 이상이 쉽다.
  왜 안 통할 것 같은가: 3개가 같은 날 같은 방향으로 몰리면 분산이 안 되고, t값이 큰 규칙도 표본 적은 운일 수 있다.
  사후 착시 위험: 위와 같음. 한 계좌 합치기 때문에 우선순위(먼저 진입)가 결과를 좌우.

트랙 F. 실행
  sh research/py.sh research/tests/f006_select_top3.py --smoke
  python3 research/harness.py lock research/tests/f006_select_top3.py "설명"
  sh research/py.sh research/tests/f006_select_top3.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-SELECT-TOP3"

# ── 고정 값 ────────────────────────────────────────────
TRAIN_MONTHS, TOP_K, MIN_TRADES, MIN_SCORE = 6, 3, 10, None
SCORE = WF.score_t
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
