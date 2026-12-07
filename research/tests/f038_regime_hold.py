# -*- coding: utf-8 -*-
"""
f038_regime_hold — 국면 읽기만으로 하루 한 번: 일봉 50일선 위면 10:00 에 롱, 아래면 숏, 손절 3% 로 15:55 까지 들고 간다 (학습·선택 없는 기준선)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-REGIME-HOLD
  규칙: 매 거래일 m=30(10:00) 시가에 전일 종가 > 직전 50 거래일 종가 평균(T.daily_sma(d, 50))이면 롱, 아니면 숏. 손절 3.0%(sd), 익절 없음, 15:55 청산(T.trade hold=360). 하루 1회.
  의미: 'SOXL 의 추세(베타)만으로도 단타 우위가 있나' 를 재는 기준선. 이것이 ② 를 이기면 단타 신호가 아니라 방향성 베타를 먹은 것.
  왜 통할 것 같은가: 3x ETF 는 추세 구간에서 같은 방향으로 계속 오래 간다(변동성 끌림이 오히려 추세 지속을 뒷받침).
  왜 안 통할 것 같은가: 일중 방향은 거의 랜덤이라 평균 R 이 0 근처이고, 큰 손절(3%)에 자주 걸려 낙폭이 −10R 를 쉽게 넘는다.
  사후 착시 위험: 낮음 (값 사전 고정, 비교 기준선).

트랙 F. 실행
  sh research/py.sh research/tests/f038_regime_hold.py --smoke
  python3 research/harness.py lock research/tests/f038_regime_hold.py "설명"
  sh research/py.sh research/tests/f038_regime_hold.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-REGIME-HOLD"
SD, M_IN = 0.03, 30
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    by, days = H.data("oos")
    if smoke:
        days = [d for d in days if d <= date(2025, 4, 30)]
    out = []
    for d in days:
        sma, pc = T.daily_sma(d, 50), T.prev_ohlc(d)
        if sma is None or pc is None:
            continue
        t = T.trade(by[d], d, M_IN, 1 if pc["c"] > sma else -1, sd=SD, hold=360, tag=FAMILY)
        if t:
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
