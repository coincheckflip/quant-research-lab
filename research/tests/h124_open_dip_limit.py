# -*- coding: utf-8 -*-
"""
h124_open_dip_limit — 50일선 추세 방향으로 시가 −1.5%(롱)/+1.5%(숏) 지정가, 목표 시가 복귀 (트랙 H 새 계열: 시가 대비 눌림)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-OPEN-DIP-LIMIT   (1번째)
  규칙: 전일 종가가 50일 평균 위인 날은 롱만 — 그날 시가 ×(1−1.5%) 에 지정가 매수. 아래인 날은 숏만 — 시가 ×(1+1.5%) 에 지정가 매도.
        주문은 09:35(m=5)에 낸다. 단 첫 5분봉 종가가 주문가보다 0.3% 이상 유리하지 않은(롱: 종가 ≤ 주문가×1.003) 날은 건너뜀. 유효 11:30(m=120)까지.
        체결되면 손절 2.5% 고정, 익절 = 그날 시가(체결가 +1.5% 근처), 15:55 강제 청산. 하루 1회.
  값의 출처: 사용자 조건(손절 2~3% · 익절 1~2% · 지정가 · 하루 1회) 그대로의 가장 단순한 형태 — 시가 대비 1.5% 눌림은 SOXL 일 변동폭(약 5%) 안의 흔한 움직임. 1.5% 는 사용자 말한 1~2% 구간 중앙값으로 사전 고정.
  왜 통할 것 같은가: 상승 추세 날 장 초반 시가 아래로의 눌림은 되돌림 매수가 들어오는 자리, 시가 복귀는 가까운 목표.
  왜 안 통할 것 같은가: 시가 −1.5% 까지 내려오는 날은 하락 추세 날(역선택), 손절 2.5% : 익절 1.5% 라 승률 62% 이상이어야 평균 > 0. h108 갭 눌림 지정가는 −0.17R 였다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-OPEN-DIP-LIMIT"
DIP, FAR, M_PLACE, VALID, SD = 0.015, 0.003, 5, 115, 0.025


def day_trades(by, d):
    tr = C.trend50(d)
    if tr == 0:
        return None
    b1, b5, vw = C.ctx(by, d)
    op = b5[0]["o"]
    lim = op * (1 - tr * DIP)
    if (b5[0]["c"] - lim) * tr <= lim * FAR:
        return None
    cands = [dict(m_place=M_PLACE, side=tr, limit=lim, target=op)]
    return C.one_per_day(b1, d, cands, tag=FAMILY, valid=VALID, sd=SD, hold=600, smin=SD, smax=SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
