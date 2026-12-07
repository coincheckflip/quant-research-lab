# -*- coding: utf-8 -*-
"""
e046_5d_hl — 직전 5거래일(주간) 고가/저가 돌파 (지지·저항: 돌파 추종 / 레벨 = 5일 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-5D-HL
  규칙: 레벨 = 직전 5거래일 정규장 최고가(H5)/최저가(L5) (그날 미포함). 그날 시가가 H5 아래이고 5분봉 종가가 처음 H5 위로 마감 → 롱
        (시가가 L5 위이고 종가가 L5 아래로 처음 마감 → 숏). 신호 09:45~14:30(m 15~300), 다음 봉 시가 진입, 손절 = 레벨 ∓0.3%(깨진 저항=지지),
        익절 2R, 보유 120분, 하루 최대 2회(롱·숏 각 1).
  값의 출처: 주간 고저 = 트레이더가 흔히 그리는 멀티데이 수평선. 0.3% 는 대기열 관행값.
  왜 통할 것 같은가: 멀티데이 레벨 돌파는 손절 물량·신규 추세 진입이 겹침.
  왜 안 통할 것 같은가: SOXL 은 5일 범위가 넓어 돌파가 드물고, 돌파 직후 되돌림이 잦음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-5D-HL"
WIN_A, WIN_B = 15, 300
HOLD = 120
MAX_PER_DAY = 2
STOPBUF = 0.003


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    p = T.prev_days(d, 5)
    if len(p) < 5:
        return out
    dl = T.daily()[0]
    H5, L5 = max(dl[x]["h"] for x in p), min(dl[x]["l"] for x in p)
    done = {1: False, -1: False}
    o = c["open"]
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if not done[1] and o < H5 and b["c"] > H5:
            done[1] = True
            E.enter(out, c, i, 1, stop=H5 * (1 - STOPBUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif not done[-1] and o > L5 and b["c"] < L5:
            done[-1] = True
            E.enter(out, c, i, -1, stop=L5 * (1 + STOPBUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
