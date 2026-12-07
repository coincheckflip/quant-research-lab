# -*- coding: utf-8 -*-
"""
f012_regime_vol_d001 — d001 을 변동성 큰 장에서만 — 직전 10일 일봉 ATR% 가 직전 120일 중앙값보다 높을 때만 매매

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-REGIME-VOL
  무엇을 '스스로' 읽나: atr10pct(x) = T.daily_atr(x, 10) / (x 전일 종가). 날짜 d 에서 atr10pct(d) > 직전 120 거래일(최소 60일 있을 때) atr10pct 의 중앙값 이면 그날 매매 허용.
  대상: d001_pc_union_tp3 매매 전체 (걸러내기만). 데이터가 모자란 날은 매매 안 함. oos 날짜만.
  왜 통할 것 같은가: 단타는 움직임이 클 때만 비용(0.15%)을 이기고 손절·익절이 의미를 가진다. 조용한 장은 비용에 먹힌다.
  왜 안 통할 것 같은가: 변동성 큰 장은 손절폭도 커지고 가짜 신호가 늘어난다. 변동성 군집 때문에 '직전'이 '오늘'을 예측은 하지만 방향과는 무관.
  사후 착시 위험: 중앙값·10일·120일은 고정. 숫자를 바꿔 다시 돌리지 않는다.

트랙 F. 실행
  sh research/py.sh research/tests/f012_regime_vol_d001.py --smoke
  python3 research/harness.py lock research/tests/f012_regime_vol_d001.py "설명"
  sh research/py.sh research/tests/f012_regime_vol_d001.py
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

FAMILY = "F-REGIME-VOL"
OOS_A, OOS_B = H.PERIODS["oos"]
def atr_pct(d):
    a, pc = T.daily_atr(d, 10), T.prev_ohlc(d)
    return None if a is None or pc is None else a / pc["c"]


def oos_trades(smoke=False):
    tr = FC.load_pool()["d001_pc_union_tp3"]
    end = date(2025, 5, 31) if smoke else OOS_B
    ok = {}
    out = []
    for t in tr:
        d = t["date"]
        if not (OOS_A <= d <= end):
            continue
        if d not in ok:
            cur = atr_pct(d)
            hist = [atr_pct(x) for x in T.prev_days(d, 120)]
            hist = [h for h in hist if h is not None]
            ok[d] = cur is not None and len(hist) >= 60 and cur > st.median(hist)
        if ok[d]:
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
