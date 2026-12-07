# -*- coding: utf-8 -*-
"""
e074_atr_exhaust — 일봉 ATR 소진: 시가 대비 이동이 ATR(14)의 75% 에 이르면 반대로 (보조: 변동성 소진 / 레벨 = 시가 ± 0.75 ATR)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ATR-EXHAUST
  규칙: 일봉 ATR(14) (전날까지, 가격 단위). 5분봉 종가가 시가 + 0.75×ATR 이상(위) → 숏, 시가 − 0.75×ATR 이하 → 롱 (그날 첫 번째 신호만).
        신호 10:00~14:30(m 30~300), 다음 봉 시가 진입, 손절 = 그날 신호 봉까지의 고점(저점) ±0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: '일평균 변동폭(ATR)의 3/4 소진 시 추격 금지·역추세 주의' 데이트레이더 관행. 0.75 는 결과 보기 전에 고정(분포에서 고르지 않음).
  왜 통할 것 같은가: 하루 이동이 평균 범위에 근접하면 추가 연장 확률이 낮아짐.
  왜 안 통할 것 같은가: SOXL 은 추세일에 ATR 을 몇 배 넘기기도 함. 역추세 규칙 e061(IB 페이드)·e062(클라이맥스) 모두 크게 마이너스.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ATR-EXHAUST"
WIN_A, WIN_B = 30, 300
HOLD = 120
FRAC = 0.75
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    atr = T.daily_atr(d, 14)
    if atr is None:
        return out
    o = c["open"]
    hi, lo = -1e18, 1e18
    for i, b in enumerate(c["b5"]):
        hi, lo = max(hi, b["h"]), min(lo, b["l"])
        if out or not (WIN_A <= b["m"] <= WIN_B):
            continue
        if b["c"] >= o + FRAC * atr:
            E.enter(out, c, i, -1, stop=hi * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
        if b["c"] <= o - FRAC * atr:
            E.enter(out, c, i, 1, stop=lo * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
