# -*- coding: utf-8 -*-
"""
e101_streak3 — 일봉 3연속 하락/상승 후 반대 방향 시가 진입 당일 청산 (보조지표 / 일봉 연속일 평균회귀)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-STREAK3
  규칙: 전일까지 일봉 종가가 3일 연속 전일 종가보다 낮으면(하락 연속) 그날 09:30 시가 롱, 3일 연속 높으면(상승 연속) 시가 숏.
        손절 3%(고정), 익절 없음, 15:55 청산, 하루 1회.
  값의 출처: Connors '연속 하락일(down streak)' 평균회귀 관행 (3일). 일봉 지표라 전날까지.
  왜 통할 것 같은가: 단기 과매도 반등은 단기 평균회귀 효과의 대표 사례.
  왜 안 통할 것 같은가: 레버리지 ETF 는 변동성 끌림으로 추세 지속(모멘텀)이 나오기도 함. e100 과 비슷한 일봉 맥락이라 둘 다 표본 적을 것.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-STREAK3"


def day_trades(by_day, d):
    out = []
    p = T.prev_days(d, 4)
    if len(p) < 4:
        return out
    dl = T.daily()[0]
    cl = [dl[x]["c"] for x in p]
    diffs = [cl[i] - cl[i - 1] for i in range(1, 4)]
    side = 1 if all(x < 0 for x in diffs) else (-1 if all(x > 0 for x in diffs) else 0)
    if not side:
        return out
    t = T.trade(by_day[d], d, 0, side, sd=0.03, hold=400, tag=FAMILY)
    if t:
        out.append(t)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
