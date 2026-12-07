# -*- coding: utf-8 -*-
"""
g009_small_gap_fill — 작은 갭 메우기 통계(갭 < 0.25% 는 80~90% 메움, > 2% 는 30% 미만)를 SOXL 변동성에 맞춰 옮긴 규칙

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-SMALL-GAP-FILL
  규칙: 갭 = 개장 시가 − 전일 정규장 종가(가격 단위). |갭| 이 0 보다 크고 < 직전 20일 일봉 ATR 의 10% 인 날만.
        개장 5분 뒤(09:35 봉 시가) 전일 종가 방향으로 진입(갭업이면 숏, 갭다운이면 롱). 익절 = 전일 종가(이미 지났으면 그날 매매 없음), 손절 = 진입가에서 갭 크기만큼 반대(0.5%~4% 규칙은 T.trade 기본),
        12:00(정규장 m 150) 시간 청산. 하루 1회.
  값의 출처: 갭 메우기 통계(갭 < 0.25%: 80~90%, > 2%: < 30%, 지수 선물 단타 공통) — SOXL 은 변동성이 3배라 갭 크기 기준을 '직전 20일 일봉 ATR 의 10%'(= 지수의 0.25%/지수 일 ATR 2.5%)로 환산(결과 보기 전에 정함).
  왜 통할 것 같은가: 작은 갭은 대개 메워진다(통계), 목표가 가까워 승률이 높다.
  왜 안 통할 것 같은가: 목표(전일 종가)가 가깝고 손절(갭 크기)도 같은 크기라 비용 0.15% 가 R 에 크게 반영된다. 갭이 작을수록 sd 가 0.5% 로 올려져 손익비가 1:1 미만으로 틀어진다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-SMALL-GAP-FILL"
ATR_FRAC = 0.10
EXIT_M = 150
ENTRY_M = 5


def day_trades(by_day, d):
    pd_ = T.prev_ohlc(d)
    atr = T.daily_atr(d, 20)
    if pd_ is None or atr is None:
        return []
    b1 = by_day[d]
    gap = b1[0][1] - pd_["c"]
    if gap == 0 or abs(gap) >= ATR_FRAC * atr:
        return []
    side = -1 if gap > 0 else 1
    bm = {b["m"]: b for b in T.bars(b1, d, 1)}
    if ENTRY_M not in bm:
        return []
    e = bm[ENTRY_M]["o"]
    stop = e - side * abs(gap)
    t = T.trade(b1, d, ENTRY_M, side, stop=stop, target=pd_["c"], hold=EXIT_M - ENTRY_M, tag=FAMILY)
    return [t] if t else []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
