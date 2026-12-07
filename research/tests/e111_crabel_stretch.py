# -*- coding: utf-8 -*-
"""
e111_crabel_stretch — 크레이블 'Stretch' 시가 ± 신축폭 돌파 (지지·저항: 변동성 레벨 돌파 추종 / 레벨 = 시가 ± 10일 평균 stretch)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CRABEL-STRETCH
  규칙: stretch = 직전 10거래일 각각 min(고가−시가, 시가−저가) 의 평균(일봉 정규장, 전날까지). 5분봉 종가가 (그날 시가 + stretch) 위 → 롱, (시가 − stretch) 아래 → 숏.
        다음 봉 시가 진입, 손절 = 그날 시가(손절폭 0.5~4% 밖이면 패스), 익절 2R, 보유 120분, 신호 09:35~13:30(m 5~240), 하루 1회.
  값의 출처: Toby Crabel 'Day Trading with Short Term Price Patterns and Opening Range Breakout' — Stretch(10일 평균), 시가 ± stretch 돌파 진입. 값 10·1.0배 교과서.
  왜 통할 것 같은가: 변동성으로 정규화한 시가 기준 레벨이라 고정 % 보다 날마다 맞는 거리. 시가가 중립 지점이므로 손절이 명확.
  왜 안 통할 것 같은가: ORB 계열(e001·e058) 마이너스, SOXL 은 갭이 커서 시가 기준 레벨이 의미 없는 날이 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CRABEL-STRETCH"
WIN_A, WIN_B = 5, 240
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    p = T.prev_days(d, 10)
    if len(p) < 10:
        return out
    dl = T.daily()[0]
    st = sum(min(dl[x]["h"] - dl[x]["o"], dl[x]["o"] - dl[x]["l"]) for x in p) / 10
    o = c["open"]
    if st <= 0:
        return out
    for i, b in enumerate(c["b5"]):
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if b["c"] > o + st:
            E.enter(out, c, i, 1, stop=o, tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
        if b["c"] < o - st:
            E.enter(out, c, i, -1, stop=o, tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
