# -*- coding: utf-8 -*-
"""
e063_orb5_zarattini — 5분 ORB 방향 추종, ATR 10% 손절, 장 마감 청산 (Zarattini·Aziz 2023/2024)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ORB5-ZARATTINI
  규칙: 첫 5분봉(09:30~09:35) 종가 > 시가이면 롱, < 시가이면 숏(도지는 패스). 09:35 봉 시가에 진입, 손절 = 진입가 ∓ 0.10 × 일봉 ATR(14) (가격 단위; 4% 넘거나 0.5% 미만이면 harness 규칙),
        익절 없음, 15:55 강제 청산. 하루 1회.
  값의 출처: Zarattini & Aziz (2023) 'Can Day Trading Really Be Profitable?' / Zarattini, Barbon, Aziz (2024) — 5분 ORB, 10% ATR 손절, 종가 청산 (QQQ·주식). 교과서 값 그대로.
  왜 통할 것 같은가: 학술 논문에서 QQQ·TQQQ 에 양의 기대값 보고.
  왜 안 통할 것 같은가: 비용 0.15% 가 손절폭(0.5%)의 30% 이고, 논문은 'stocks in play' 필터가 핵심이었음(이 시험은 필터 없음).
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ORB5-ZARATTINI"
ATR_FRAC = 0.10


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    atr = T.daily_atr(d, 14)
    if len(b5) < 3 or b5[0]["m"] != 0 or atr is None:
        return out
    f = b5[0]
    side = 1 if f["c"] > f["o"] else (-1 if f["c"] < f["o"] else 0)
    if not side:
        return out
    e = b5[1]["o"]
    t = T.trade(c["b1"], d, 5, side, sd=ATR_FRAC * atr / e, hold=400, tag=FAMILY)
    if t:
        out.append(t)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
