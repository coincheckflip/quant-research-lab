# -*- coding: utf-8 -*-
"""
g003_orb_inplay — 'Stocks in Play' ORB (Zarattini·Barbon·Aziz 2024, 'A Profitable Day Trading Strategy For The U.S. Equity Market') 의 핵심 조건

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ORB-INPLAY
  규칙: 첫 5분봉(09:30~09:35) 거래량 ÷ 직전 14거래일 같은 봉 평균 거래량(Relative Volume) ≥ 2 인 날만. 첫 5분봉 양봉이면 롱·음봉이면 숏(도지 패스),
        09:35 봉 시가 진입, 손절 = 진입가 ∓ 일봉 ATR(14)의 10% (가격 단위; 0.5%~4% 규칙은 T.trade 기본), 익절 없음, 15:55 강제 청산. 하루 1회.
  값의 출처: 논문 원문 값 (RelVol ≥ 100%·상위 20종목 중 SOXL 은 단일 종목이라 '≥ 2배' 로 옮김 — 원문 'Stocks in Play' 표본의 중앙값이 약 +100%/ATR 10% 손절). e063 은 거래량 조건 없이 했음.
  왜 통할 것 같은가: 거래량이 평소 2배인 날은 뉴스·수급이 있는 날이라 첫 5분 방향이 이어진다는 논문 결과.
  왜 안 통할 것 같은가: SOXL 은 ETF 라 개별 종목의 실적·뉴스 촉매가 없고, 거래량 2배는 변동성 확대일(양방향 흔들림)일 수 있다. 조건을 만족하는 날이 적어 매매 ≥ 110 이 어려울 수 있음.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-ORB-INPLAY"
RVOL_MIN = 2.0
ATR_FRAC = 0.10


def day_trades(by_day, d):
    atr = T.daily_atr(d, 14)
    rv = T.rvol_open(by_day, d, 5, 14)
    if atr is None or rv is None or rv < RVOL_MIN:
        return []
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    if len(b5) < 3 or b5[0]["m"] != 0:
        return []
    f = b5[0]
    side = 1 if f["c"] > f["o"] else (-1 if f["c"] < f["o"] else 0)
    if not side:
        return []
    e = b5[1]["o"]
    t = T.trade(b1, d, 5, side, sd=ATR_FRAC * atr / e, hold=400, tag=FAMILY)
    return [t] if t else []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
