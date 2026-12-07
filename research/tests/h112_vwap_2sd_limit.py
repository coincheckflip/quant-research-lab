# -*- coding: utf-8 -*-
"""
h112_vwap_2sd_limit — 추세 방향으로 VWAP ∓2σ 밴드에 지정가, 목표는 VWAP 복귀 (트랙 H 새 계열: 평균회귀 지정가)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-VWAP-2SD-LIMIT   (1번째)
  규칙: 전일 종가가 50일 평균 위인 날은 롱만(아래인 날은 숏만, 대칭). 5분봉이 마감할 때마다(마감 시각 10:00~14:00, m_place 30~240)
        VWAP_i − 2σ_i(롱) / VWAP_i + 2σ_i(숏) (σ = lib_ta.vwap_bands 거래량 가중 표준편차, 개장부터 누적, 완성된 봉까지)에 지정가를 낸다 — 유효 5분(다음 봉 마감에 새 값으로 다시).
        단 (VWAP−주문가)/주문가 ≥ 1.0% 일 때만(밴드가 너무 좁으면 건너뜀), 그리고 신호 봉 종가가 주문가 위(롱)/아래(숏)일 때만(이미 밴드 밖이면 건너뜀).
        체결되면 손절 2.5% 고정, 익절 = 주문 시점의 VWAP 가격, 15:55 청산. 하루 1회 체결.
  값의 출처: VWAP ±2σ 밴드(표준 값, e004 와 같음), 사용자 조건(지정가 · 손절 2~3%). 1.0%·5분은 사전 고정.
  왜 통할 것 같은가: 추세 날 −2σ 는 과도한 눌림 — 지정가로 깊이 받고 VWAP 복귀를 노리면 손익비가 좋다. e004(시장가 · 밴드 밖 마감 후 복귀 확인)가 아니라 미리 건다.
  왜 안 통할 것 같은가: 추세 반대로 −2σ 까지 오는 날은 추세 전환일(역선택). 목표가 VWAP 이면 손익비 ~1:1 이라 승률이 높아야 한다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-VWAP-2SD-LIMIT"
K, MIN_DIST, VALID, SD = 2.0, 0.01, 5, 0.025
M_FIRST, M_LAST_PLACE = 30, 240


def day_trades(by, d):
    tr = C.trend50(d)
    if tr == 0:
        return None
    b1 = by[d]
    b5 = T.bars(b1, d, 5)
    vw, sd = T.vwap_bands(b5)

    def cands():
        for i in range(len(b5) - 1):
            b = b5[i]
            mp = b["m"] + 5
            if mp < M_FIRST or mp > M_LAST_PLACE or vw[i] is None or sd[i] is None:
                continue
            lim = vw[i] - tr * K * sd[i]
            if (b["c"] - lim) * tr <= 0:
                continue
            if (vw[i] - lim) * tr / lim < MIN_DIST:
                continue
            yield dict(m_place=mp, side=tr, limit=lim, target=vw[i])
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, sd=SD, hold=600, smin=SD, smax=SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
