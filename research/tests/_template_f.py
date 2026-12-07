# -*- coding: utf-8 -*-
"""
fNNN_name — (한 줄 설명)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): (queue_f.md 의 계열 이름)
  무엇을 '스스로' 고르거나 배우나: (예: 매달 직전 6개월 합계 R 1등 규칙 / 직전 6개월로 학습한 모델 확률 상위 20% 진입)
  학습 창·점수·후보 목록·특징 목록: (전부 여기에 고정. 결과 보고 바꾸지 않음)
  왜 통할 것 같은가:
  왜 안 통할 것 같은가:
  사후 착시 위험:

트랙 F. 실행
  sh research/py.sh research/tests/fNNN_name.py --smoke          # 잠그기 전 오류 확인 (판정 없음, 짧은 기간)
  python3 research/harness.py lock research/tests/fNNN_name.py "설명"
  sh research/py.sh research/tests/fNNN_name.py                  # 판정 (한 번만): oos 2025-04-01 ~ 2026-09-22
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "계열 이름"

# ── 고정 값 ────────────────────────────────────────────
CANDIDATES = ["d001_pc_union_tp3", "h012_pc_union_tp2"]   # 예시
TRAIN_MONTHS, TOP_K, MIN_TRADES = 6, 1, 10
# ─────────────────────────────────────────────────────


def oos_trades(smoke=False):
    cands = WF.load_candidates(CANDIDATES, verbose=smoke)
    end = date(2025, 5, 31) if smoke else None
    tr, picks = WF.walk_forward_select(cands, train_months=TRAIN_MONTHS, top_k=TOP_K, score=WF.score_sum,
                                       min_trades=MIN_TRADES, end=end)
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
