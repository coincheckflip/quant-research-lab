# -*- coding: utf-8 -*-
"""
e067_willr — 윌리엄스 %R(14) 과매도/과매수 복귀 (보조지표)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-WILLR
  규칙: 5분봉 %R(14) = (14봉 최고 − 종가)/(14봉 최고 − 14봉 최저) × −100 (직전 3일 봉으로 예열). %R 이 −80 아래에서 −80 위로 복귀 → 롱,
        −20 위에서 −20 아래로 복귀 → 숏. 다음 봉 시가 진입, 10:00~15:00(m 30~330), 손절 = 최근 5봉 극값, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Larry Williams 표준 (14, −80/−20).
  왜 통할 것 같은가: 과매도 복귀는 단기 반등 신호로 널리 쓰임.
  왜 안 통할 것 같은가: 오실레이터 계열(e014 RSI2, e030, e035, e040)이 모두 마이너스.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-WILLR"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    wr = [None] * len(bs)
    for j in range(13, len(bs)):
        hh = max(x["h"] for x in bs[j - 13:j + 1])
        ll = min(x["l"] for x in bs[j - 13:j + 1])
        wr[j] = -100 * (hh - bs[j]["c"]) / (hh - ll) if hh > ll else -50
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < 14 or wr[j - 1] is None:
            continue
        if wr[j - 1] <= -80 < wr[j]:
            side, stop = 1, min(x["l"] for x in bs[j - 4:j + 1])
        elif wr[j - 1] >= -20 > wr[j]:
            side, stop = -1, max(x["h"] for x in bs[j - 4:j + 1])
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
