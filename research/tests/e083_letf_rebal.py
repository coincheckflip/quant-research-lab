# -*- coding: utf-8 -*-
"""
e083_letf_rebal — 레버리지 ETF 마감 리밸런싱 흐름: 그날 크게 움직였으면 마지막 55분을 같은 방향으로 (시간대 모멘텀)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-LETF-REBAL
  규칙: 15:00 ET (m=330) 에 '전일 종가 → 15:00 직전 1분봉 종가' 수익률 r (15:00 에 아는 값). r ≥ +3% → 롱, r ≤ −3% → 숏, 그 외 패스.
        m_in=330 진입, 손절 2.0% 고정, 익절 없음, 15:55 청산(hold 55), 하루 1회.
  값의 출처: Cheng & Madhavan 2009 'The Dynamics of Leveraged and Inverse ETFs', Tuzun 2013 — 3배 ETF 는 마감 직전 L(L−1)×수익률 만큼 같은 방향으로 리밸런싱 매매. 3% 는 하루 ±1% 기초지수 이동(레버리지 3배)에 해당하는 값으로 결과 보기 전 고정.
  왜 통할 것 같은가: 기계적 리밸런싱 수요가 마감 직전 같은 방향 압력을 만듦(학술).
  왜 안 통할 것 같은가: 효과가 마감 15~30분 안에 끝나고 개별 ETF 한 종목 규모로는 가격을 못 밀 수도. e025(Gao 장중 모멘텀)·e070 마이너스.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-LETF-REBAL"
M_IN = 330
HOLD = 55
STOP = 0.02
THR = 0.03


def day_trades(by_day, d):
    pdv = T.prev_ohlc(d)
    if not pdv:
        return []
    b1 = [x for x in T.bars(by_day[d], d, 1) if x["m"] < M_IN]
    if len(b1) < 300:
        return []
    r = b1[-1]["c"] / pdv["c"] - 1
    if abs(r) < THR:
        return []
    t = T.trade(by_day[d], d, M_IN, 1 if r > 0 else -1, sd=STOP, hold=HOLD, tag=FAMILY)
    return [t] if t else []


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
