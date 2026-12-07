# -*- coding: utf-8 -*-
"""
f041_select_am — 오전(진입 12:00 전) 신호만 후보로 놓고, 직전 6개월 하한(평균−표준오차) 1등을 쓴다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-SELECT-AM
  후보: f_common.load_pool() 116개의 매매 중 진입 시각이 정규장 시작 후 150분(12:00 ET) 미만인 매매만(규칙 이름은 그대로, 오후 매매는 제거).
  선택: f030 과 같다 — 점수 = 평균 R − 표준오차(n ≥ 20), 창 6개월, 상위 1개, 점수 ≤ 0 이면 쉼.
  왜 통할 것 같은가: 오후 신호는 여러 가설(f014~f039)에서 일관되게 나빴다. 오전만 후보로 두면 '선택'이 덜 나쁜 매매를 고를 수 있다.
  왜 안 통할 것 같은가: 오후 제외는 f035·f026 등 결과를 본 뒤의 사후 관찰이라 이 시험 자체가 과적합일 수 있다. 오전 매매도 평균이 음수면 의미 없음.
  사후 착시 위험: **높음** — 오전/오후 구분은 이미 본 결과에서 나온 것.

트랙 F. 실행
  sh research/py.sh research/tests/f041_select_am.py --smoke
  python3 research/harness.py lock research/tests/f041_select_am.py "설명"
  sh research/py.sh research/tests/f041_select_am.py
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

FAMILY = "F-SELECT-AM"
import lib_ta as T  # noqa: E402
TRAIN_MONTHS, TOP_K, MIN_TRADES, MIN_SCORE = 6, 1, 20, 0.0


def score_lcb(R):
    if len(R) < 20 or st.stdev(R) == 0:
        return float("-inf")
    return st.mean(R) - st.stdev(R) / math.sqrt(len(R))


def oos_trades(smoke=False):
    pool = FC.load_pool()
    cands = {}
    for n, tr in pool.items():
        cands[n] = [t for t in tr if (t["t_in"] - T.t_utc(t["date"], 0)).total_seconds() / 60 < 150]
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
