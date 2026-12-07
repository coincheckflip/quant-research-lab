# -*- coding: utf-8 -*-
"""
e100_daily_rsi2 — 일봉 RSI(2) 극단 + 50일선 방향, 다음날 시가 진입 당일 청산 (보조지표 / 일봉)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-DAILY-RSI2
  규칙: 전일까지의 일봉 종가로 RSI(2) 계산(와일더). RSI(2) < 10 이고 전일 종가 > 50일 단순평균 → 그날 09:30 시가 롱. RSI(2) > 90 이고 전일 종가 < 50일평균 → 시가 숏.
        손절 3%(고정), 익절 없음, 15:55 청산(보유 400분). 하루 1회. (일봉 레벨은 전날까지)
  값의 출처: Larry Connors 'Short Term Trading Strategies That Work' RSI(2) 10/90 + 추세 필터(원래 200일 → 데이터 2년이라 50일).
  왜 통할 것 같은가: 단기 과매도 후 반등 경향은 지수 ETF 에서 문서화된 관행.
  왜 안 통할 것 같은가: SOXL 은 3배라 하루 변동이 크고 3% 손절에 자주 걸림. 원래는 며칠 보유(당일 청산으로 바꿈). 신호 횟수가 적음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-DAILY-RSI2"


def day_trades(by_day, d):
    out = []
    p = T.prev_days(d, 60)
    if len(p) < 60:
        return out
    dl = T.daily()[0]
    cl = [dl[x]["c"] for x in p]
    r = T.rsi(cl, 2)[-1]
    sma50 = sum(cl[-50:]) / 50
    side = 0
    if r is not None and r < 10 and cl[-1] > sma50:
        side = 1
    elif r is not None and r > 90 and cl[-1] < sma50:
        side = -1
    if not side:
        return out
    t = T.trade(by_day[d], d, 0, side, sd=0.03, hold=400, tag=FAMILY)
    if t:
        out.append(t)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
