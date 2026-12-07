# -*- coding: utf-8 -*-
"""
g018_ibs — Internal Bar Strength(IBS) 단기 평균회귀: 전일이 저가 근처로 마감하면 그날 롱 (대칭으로 고가 근처 마감이면 숏)

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-IBS
  규칙: 전일 정규장 IBS = (종가 − 저가)/(고가 − 저가). IBS < 0.2 이면 그날 09:30 봉 시가에 롱, IBS > 0.8 이면 숏(대칭 확장 — 출처는 롱 위주), 15:55 강제 청산. 하루 1회.
        출처에 손절이 없어 R 단위·보호 손절 = 직전 14일 일봉 ATR 의 0.5배(가격 단위, 0.5%~4% 규칙은 T.trade 기본).
  값의 출처: Alvarez·Connors 와 QuantifiedStrategies 공개 IBS 규칙(IBS < 0.2 매수, > 0.8 청산/매도 — 주가지수 ETF 평균회귀). 임계 0.2·0.8 그대로, 보유 기간만 '다음 날 종가 → 그날 개장~종가 단타' 로 옮김(밤샘 금지).
  왜 통할 것 같은가: 전일 약하게 마감한 지수 ETF 는 다음 날 되돌린다는 단기 평균회귀(ETF 에서 오래 보고).
  왜 안 통할 것 같은가: SOXL 은 레버리지라 추세 지속·갭 변동이 커 평균회귀 근거가 약하고, 개장 직후 갭이 신호의 이익을 이미 가져갔을 수 있다. 숏 쪽은 상승장에서 불리.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-IBS"
LO, HI = 0.2, 0.8
ATR_FRAC = 0.5


def day_trades(by_day, d):
    pd_ = T.prev_ohlc(d)
    atr = T.daily_atr(d, 14)
    if pd_ is None or atr is None or pd_["h"] <= pd_["l"]:
        return []
    ibs = (pd_["c"] - pd_["l"]) / (pd_["h"] - pd_["l"])
    side = 1 if ibs < LO else (-1 if ibs > HI else 0)
    if not side:
        return []
    b1 = by_day[d]
    e = b1[0][1]
    t = T.trade(b1, d, 0, side, sd=ATR_FRAC * atr / e, hold=400, tag=FAMILY)
    return [t] if t else []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
