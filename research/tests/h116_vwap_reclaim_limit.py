# -*- coding: utf-8 -*-
"""
h116_vwap_reclaim_limit — 추세 방향으로 VWAP 을 되찾은 뒤 VWAP 재시험 지정가 (트랙 H 새 계열)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-VWAP-RECLAIM-LIMIT   (1번째)
  규칙: 전일 종가가 50일 평균 위인 날은 롱만(아래인 날은 숏만, 대칭). 5분봉 i 가 마감할 때(주문 시각 m_place = 봉 시작+5, 10:00~12:30 = 30~180):
        롱 조건 = i−2·i−1 봉 종가가 VWAP 아래, i 봉 종가가 VWAP 위(되찾음). 숏 = 반대.
        조건이 서면 VWAP_i ×(1+0.1%)(롱)/×(1−0.1%)(숏)에 지정가(되돌림 재시험), 유효 30분. 체결되면 손절 2.5% 고정, 익절 +2%, 15:55 청산. 하루 1회.
  값의 출처: 'VWAP reclaim' (Raschke · Warrior Trading 의 VWAP 되찾기 후 재시험 진입), 사용자 조건. 2봉·0.1%·30분은 사전 고정.
  왜 통할 것 같은가: 추세 방향 날 VWAP 아래로 밀렸다가 되찾은 것은 매도세 소진 — 재시험 지지에서 사면 손절이 가깝다.
  왜 안 통할 것 같은가: E 트랙 e043 VWAP 재탈환(시장가)은 불통과. 되찾은 뒤 바로 오르면 안 닿고(놓침), 되돌리면 다시 깨는 날(역선택).
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-VWAP-RECLAIM-LIMIT"
OFF, VALID, SD, TP = 0.001, 30, 0.025, 0.02
M_FIRST, M_LAST_PLACE = 30, 180


def day_trades(by, d):
    tr = C.trend50(d)
    if tr == 0:
        return None
    b1, b5, vw = C.ctx(by, d)

    def cands():
        for i in range(2, len(b5) - 1):
            b = b5[i]
            mp = b["m"] + 5
            if mp < M_FIRST or mp > M_LAST_PLACE or vw[i] != vw[i]:
                continue
            if (b["c"] - vw[i]) * tr <= 0:
                continue
            if not all((b5[k]["c"] - vw[k]) * tr < 0 for k in (i - 2, i - 1)):
                continue
            yield dict(m_place=mp, side=tr, limit=vw[i] * (1 + tr * OFF))
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, sd=SD, tp=TP, hold=600, smin=SD, smax=SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
