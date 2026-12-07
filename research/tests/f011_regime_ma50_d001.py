# -*- coding: utf-8 -*-
"""
f011_regime_ma50_d001 — d001 에 일봉 50일선 방향 필터 — 50일선 위면 롱만, 아래면 숏만

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-REGIME-50D
  무엇을 '스스로' 읽나: 전일 종가 > 직전 50 거래일 종가 평균(T.daily_sma(d, 50), 그날 미포함)이면 롱 신호만, 아니면 숏만.
  대상: d001_pc_union_tp3 매매 전체 (진입·청산 규칙은 그대로, 걸러내기만). oos 날짜만.
  왜 통할 것 같은가: 상승 추세에서는 눌림 롱만, 하락 추세에서는 되돌림 숏만 하면 역추세 매매(손실의 주범)가 사라진다.
  왜 안 통할 것 같은가: SOXL 은 추세 구간 전환이 급해 50일선이 느리다. d001 은 이미 롱·숏 양쪽 모두 양수였는데 줄이면 매매 수·합계가 줄 뿐일 수 있다.
  사후 착시 위험: d001 합계가 이미 ② 보다 높다. 필터는 줄이기만 하므로 합계 > ② 를 넘기려면 역방향 매매가 확실히 손실이어야 한다.

트랙 F. 실행
  sh research/py.sh research/tests/f011_regime_ma50_d001.py --smoke
  python3 research/harness.py lock research/tests/f011_regime_ma50_d001.py "설명"
  sh research/py.sh research/tests/f011_regime_ma50_d001.py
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
    tr = FC.load_pool()["d001_pc_union_tp3"]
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
