# -*- coding: utf-8 -*-
"""
e055_nr7_5m — 장중 NR7 (5분봉) 돌파 (보조: Toby Crabel 변동성 수축 → 확장)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-NR7-5M
  규칙: 5분봉 i 의 범위(고−저)가 직전 7봉(자기 포함) 중 가장 작으면 NR7 봉. 바로 다음 봉 i+1 의 종가가 NR7 봉 고가 위로 마감 → 롱,
        저가 아래로 마감 → 숏 (그 봉에서 안 나오면 셋업 소멸). 다음 봉 시가 진입, 신호 10:00~15:00(m 30~330, 직전 3일 봉 예열),
        손절 = NR7 봉 반대 끝 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Crabel 'Day Trading with Short Term Price Patterns and Opening Range Breakout' NR7(일봉)을 5분봉에 적용. 7봉은 교과서 값.
  왜 통할 것 같은가: 수축 뒤 확장.
  왜 안 통할 것 같은가: 5분봉 NR7 은 자주 나타나 노이즈. 손절이 NR 봉 폭이라 최소 폭(0.5%)으로 고정됨.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-NR7-5M"
N = 7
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
        if not (WIN_A <= b["m"] <= WIN_B) or j < N + 1:
            continue
        nr = bs[j - 1]
        rg = [x["h"] - x["l"] for x in bs[j - N:j]]
        if nr["h"] - nr["l"] > min(rg):
            continue
        if b["c"] > nr["h"]:
            side, stop = 1, nr["l"] * (1 - BUF)
        elif b["c"] < nr["l"]:
            side, stop = -1, nr["h"] * (1 + BUF)
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
