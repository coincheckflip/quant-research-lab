# -*- coding: utf-8 -*-
"""
f026_regime_ma50_d005 — (F-REGIME-50D 2번째) d005(d001 의 눌림 시간대를 10:00~15:00 로 넓힌 것)에 50일선 방향 필터

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-REGIME-50D  (2번째 — 1번째 f011 평균 +0.24R > 0 이었음)
  무엇을 바꾸나·왜: 필터(전일 종가 > 직전 50 거래일 종가 평균이면 롱만, 아니면 숏만)는 f011 과 100% 같고, **대상 규칙만 d001 → d005_pc_union_allday**.
    이유: f011 은 104회로 매매 수 기준(110회)에만 6회 모자랐다. d005 는 같은 진입 방식에 신호 시간을 넓혀 매매가 더 많다.
  대상: d005_pc_union_allday 매매 전체(전 기간 run 한 결과, 걸러내기만). oos 날짜만.
  왜 통할 것 같은가: f011 에서 방향 필터가 평균 R 을 올렸고(+0.165→+0.24), 매매 수가 모자랐던 것만 늘린다.
  왜 안 통할 것 같은가: 오후(12~15시) 신호는 예전 시험에서 성적이 나빴다 — d005 의 추가 매매가 질이 낮으면 평균·합계가 희석된다.
  사후 착시 위험: 높음 — f011 의 탈락 사유(매매 수)를 보고 대상을 고른 것이다.

트랙 F. 실행
  sh research/py.sh research/tests/f026_regime_ma50_d005.py --smoke
  python3 research/harness.py lock research/tests/f026_regime_ma50_d005.py "설명"
  sh research/py.sh research/tests/f026_regime_ma50_d005.py
"""
import math
import statistics as st
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-REGIME-50D"
OOS_A, OOS_B = H.PERIODS["oos"]
def oos_trades(smoke=False):
    tr = WF.load_candidates(["d005_pc_union_allday"], verbose=False)["d005_pc_union_allday"]
    end = date(2025, 5, 31) if smoke else OOS_B
    out = []
    for t in tr:
        if not (OOS_A <= t["date"] <= end):
            continue
        sma = T.daily_sma(t["date"], 50)
        pc = T.prev_ohlc(t["date"])
        if sma is None or pc is None:
            continue
        up = pc["c"] > sma
        if (t["side"] > 0) == up:
            out.append(t)
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
