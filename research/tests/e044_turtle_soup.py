# -*- coding: utf-8 -*-
"""
e044_turtle_soup — 터틀 수프 (지지·저항: 가짜 돌파 반대 / 레벨 = 20봉 고저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-TURTLE-SOUP
  규칙: 5분봉 i 의 저가가 '4봉 이상 전(i-20 ~ i-4)'의 20봉 최저가 아래로 내려갔다가 종가가 그 이전 저점 위에서 마감 → 롱
        (고가가 이전 20봉 최고가 위로 갔다가 종가가 그 아래 마감 → 숏). 다음 봉 시가 진입.
        신호 10:00~15:00(m 30~330, 전일 봉 포함 예열), 손절 = 신호 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Linda Raschke 'Street Smarts' Turtle Soup (20일 → 5분봉 20봉, 4봉 이상 전 조건 그대로).
  왜 통할 것 같은가: 돌파 추종 터틀이 만든 손절 물량을 거슬러 가짜 돌파를 먹음.
  왜 안 통할 것 같은가: 장중 20봉은 레벨이 아니라 노이즈일 수 있음 (e017·e029 −0.02~−0.28R).
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-TURTLE-SOUP"
N = 20
GAP_BARS = 4
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < N:
            continue
        w = bs[j - N:j - GAP_BARS + 1]
        lo, hi = min(x["l"] for x in w), max(x["h"] for x in w)
        if b["l"] < lo and b["c"] > lo:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif b["h"] > hi and b["c"] < hi:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
