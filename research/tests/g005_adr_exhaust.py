# -*- coding: utf-8 -*-
"""
g005_adr_exhaust — 금(XAUUSD) 단타 트레이더의 'ADR 소진 후 반전' 규칙: 오늘 범위가 평균 일 범위의 130% 를 넘은 뒤 극값 방향의 첫 5분봉 반전에서 반대로 진입

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ADR-EXHAUST
  규칙: 연료(g004 와 같은 정의, 신호 봉이 끝난 시점까지 범위 ÷ 직전 20일 평균 범위) > 1.3 이 된 뒤,
        그날 시가 대비 현재(직전 5분봉 종가) 위치로 '극값 방향' 결정: 종가 > 시가 → 위쪽 극값(그날 고가), 아니면 아래쪽(그날 저가).
        위쪽 극값일 때 5분봉이 음봉(c<o)이고 종가가 직전 5분봉 저가 아래면 → 숏, 다음 봉 시가 진입. 아래쪽 극값은 대칭(양봉 + 종가가 직전 봉 고가 위 → 롱).
        손절 = 그날 극값(신호 봉 포함) ±0.1%, 익절 = 신호 봉 종료 시점 VWAP(진입 방향으로 진입가보다 멀 때만), 15:55 강제 청산, 신호 시각 11:00~15:00(봉 시작 m 90~330). 하루 1회.
  값의 출처: 금 FX 트레이더 'ADR 소진' 규칙(ADR 100~130% 도달 시 추격 금지·반전 노림). 130%·VWAP 목표·0.1% 여유 그대로(SOXL 에 맞게 바꾼 것 없음).
  왜 통할 것 같은가: 평균 범위를 넘게 달린 날은 추가 연장 확률이 낮아 극값에서 평균(VWAP)으로 돌아온다.
  왜 안 통할 것 같은가: SOXL 의 큰 추세일(범위 130%+) 은 바로 그 날이 종가까지 이어지는 날이라 역추세가 손절 직격. 극값 손절이 4% 넘으면 매매 건너뜀.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402
from g004_adr_fuel import adr_pct  # noqa: E402

FAMILY = "G-ADR-EXHAUST"
FUEL_MIN = 1.3
WIN_A, WIN_B = 90, 330


def day_trades(by_day, d):
    adr = adr_pct(by_day, d)
    if adr is None:
        return []
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    vw, _ = T.vwap_bands(b5)
    for i in range(1, len(b5) - 1):
        b = b5[i]
        if not (WIN_A <= b["m"] <= WIN_B) or vw[i] is None:
            continue
        hi = max(x["h"] for x in b5[:i + 1])
        lo = min(x["l"] for x in b5[:i + 1])
        if ((hi - lo) / b5[0]["o"]) / adr <= FUEL_MIN:
            continue
        up = b["c"] > b5[0]["o"]
        if up and b["c"] < b["o"] and b["c"] < b5[i - 1]["l"]:
            side, stop = -1, hi * 1.001
        elif (not up) and b["c"] > b["o"] and b["c"] > b5[i - 1]["h"]:
            side, stop = 1, lo * 0.999
        else:
            continue
        t = T.trade(b1, d, b["m"] + 5, side, stop=stop, target=vw[i], hold=400, tag=FAMILY)
        if t:
            return [t]
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
