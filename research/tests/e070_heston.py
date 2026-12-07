# -*- coding: utf-8 -*-
"""
e070_heston — 시간대 반복(Heston·Korajczyk·Sadka 2010): 전일 마지막 30분 방향을 오늘 마지막 30분에 (보조: 시간대 모멘텀)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-TOD-HESTON
  규칙: 전일 15:25→15:55 ET 수익률(15:25 1분봉 시가 → 15:54 1분봉 종가) 부호 = 방향. 오늘 15:25 에 그 방향으로 진입(m_in=355), 손절 2.0% 고정, 익절 없음, 15:55 청산(hold 30).
        하루 1회. 전일 수익률 0 이면 패스.
  값의 출처: Heston et al. 2010 'Intraday patterns in the cross-section of stock returns' — 같은 30분 구간이 며칠 뒤까지 같은 방향. 손절 2% 는 안전망(대부분 시간 청산).
  왜 통할 것 같은가: 학술 효과(정기 거래·기관 리밸런싱 흐름).
  왜 안 통할 것 같은가: 개별주 횡단면 효과이고 시계열·레버리지 ETF 에는 약함. e025(Gao 2018 장중 모멘텀) −0.20R.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-TOD-HESTON"
M_IN = 355
HOLD = 30
STOP = 0.02


def day_trades(by_day, d):
    p = T.prev_days(d, 1)
    if not p:
        return []
    b0 = [x for x in T.bars(by_day[p[0]], p[0], 1) if x["m"] >= M_IN]
    if len(b0) < 10:
        return []
    r = b0[-1]["c"] / b0[0]["o"] - 1
    if r == 0:
        return []
    side = 1 if r > 0 else -1
    t = T.trade(by_day[d], d, M_IN, side, sd=STOP, hold=HOLD, tag=FAMILY)
    return [t] if t else []


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
