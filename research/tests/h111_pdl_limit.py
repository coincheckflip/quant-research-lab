# -*- coding: utf-8 -*-
"""
h111_pdl_limit — 50일선 추세 방향으로 전일 저점(고점)에 미리 건 지정가 (트랙 H 새 계열: 일봉 지지·저항 지정가)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-PDL-LIMIT   (1번째)
  규칙: 전일 종가가 50일 평균 위인 날은 롱만 — 전일 저점 PDL 바로 위 PDL×(1+0.1%) 에 지정가 매수. 아래인 날은 숏만 — 전일 고점 PDH×(1−0.1%) 에 지정가 매도.
        주문은 09:35(m=5)에 낸다. 단 첫 5분봉 종가가 롱은 PDL×(1+0.4%) 위, 숏은 PDH×(1−0.4%) 아래일 때만(가격이 이미 레벨 근처/너머면 건너뜀 → 체결이 '내려오는 시험' 일 때만).
        유효 14:00(m=270)까지. 체결되면 손절 2.5% 고정, 익절 +2%, 15:55 강제 청산(장중 청산). 하루 1회.
  값의 출처: 일봉 전일 고저(피벗 계열 지지·저항의 기본), 사용자 조건(손절 2~3% · 익절 1~2% · 지정가 · 하루 1회). 0.1%·0.4% 는 호가 여유로 사전 고정.
  왜 통할 것 같은가: 상승 추세에서 전일 저점은 눈에 가장 잘 띄는 일봉 지지 — 하루 변동폭이 5% 인 SOXL 에서 전일 저점 근처까지 내려오면 2% 반등은 흔하다.
  왜 안 통할 것 같은가: E 트랙 e002·e005·e006(전일 고저 반응·재시험)은 모두 불통과. 전일 저점이 깨지는 날은 추세가 꺾이는 날이다(역선택: 닿는 날 = 약한 날).
  사후 착시 위험: 낮음 (E 트랙의 같은 레벨 결과는 시장가·비용 0.15% 였음 — 지정가·0.08% 는 새 조건).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-PDL-LIMIT"
OFF, FAR, M_PLACE, VALID = 0.001, 0.004, 5, 265
SD, TP = 0.025, 0.02


def day_trades(by, d):
    tr = C.trend50(d)
    pc = T.prev_ohlc(d)
    if tr == 0 or pc is None:
        return None
    b1, b5, vw = C.ctx(by, d)
    c0 = b5[0]["c"]
    if tr > 0:
        lvl = pc["l"]
        if c0 <= lvl * (1 + FAR):
            return None
        lim = lvl * (1 + OFF)
    else:
        lvl = pc["h"]
        if c0 >= lvl * (1 - FAR):
            return None
        lim = lvl * (1 - OFF)
    cands = [dict(m_place=M_PLACE, side=tr, limit=lim)]
    return C.one_per_day(b1, d, cands, tag=FAMILY, valid=VALID, sd=SD, tp=TP, hold=600, smin=SD, smax=SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
