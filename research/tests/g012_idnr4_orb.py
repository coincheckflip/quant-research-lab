# -*- coding: utf-8 -*-
"""
g012_idnr4_orb — 크레이블 ID-NR4(전일이 인사이드 데이이면서 최근 4일 중 범위 최소)인 날의 ORB30 돌파

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-IDNR4-ORB
  규칙: 전일이 최근 4거래일(전일 포함) 중 고가−저가가 가장 작고(NR4) 동시에 그 전날의 고저 안에 들어 있는(인사이드) 날 = ID-NR4. 그런 날 다음 거래일에만,
        g011 과 같은 ORB30 매매(30분 고저 5분 종가 돌파, 손절 = 반대 끝, 1.0×R 절반·1.5×R 절반 익절, 90분 진전 없으면 청산, 15:55 청산, 하루 1회) — 단 g011 의 'R < ATR 50%' 필터는 없음(ID-NR4 가 필터).
  값의 출처: Toby Crabel (1990) 'Day Trading with Short Term Price Patterns and Opening Range Breakout' 의 ID/NR4 — 변동성 수축 다음 날 시가 범위 돌파. 4일·인사이드 정의 그대로.
  왜 통할 것 같은가: 수축 다음 날 확장(Crabel 통계).
  왜 안 통할 것 같은가: SOXL 에서 ID-NR4 날은 드물어(연 5~10일) 매매 수 110 은 구조적으로 불가능.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402
from g011_orb30_atr import orb_trade  # noqa: E402

FAMILY = "G-IDNR4-ORB"


def day_trades(by_day, d):
    nr, inside = T.nr_day(d, 4)
    if not (nr and inside):
        return []
    rng = T.opening_range(by_day[d], d, 30)
    if rng is None:
        return []
    t = orb_trade(by_day, d, rng, FAMILY)
    return [t] if t else []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
