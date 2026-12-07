# -*- coding: utf-8 -*-
"""
h123_pivot_limit — 플로어 피벗 S1(롱)/R1(숏) 지정가 반전, 50일선 방향만, 목표 피벗 P (트랙 H 새 계열)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-PIVOT-LIMIT   (1번째)
  규칙: 전일 고가·저가·종가로 고전 플로어 피벗(lib_ta.floor_pivots) P·S1·R1. 전일 종가가 50일 평균 위인 날은 롱만 — S1 에 지정가 매수, 아래인 날은 숏만 — R1 에 지정가 매도.
        주문은 09:35(m=5)에 낸다. 단 첫 5분봉 종가가 S1×(1+0.3%) 위(숏은 R1×(1−0.3%) 아래)일 때만. 유효 14:00(m=270)까지.
        체결되면 손절 2.5% 고정, 익절 = 피벗 P (주문가 대비 +1.0% 이상 유리한 쪽일 때만 주문 — 목표가 너무 가까우면 건너뜀), 15:55 강제 청산. 하루 1회.
  값의 출처: 고전 플로어 피벗(S1/R1 반전, P 목표 — 거래소 플로어 트레이더 전통 규칙). 손절 2.5% 는 사용자 조건.
  왜 통할 것 같은가: 전일 범위 기반 가장 널리 알려진 일봉 레벨. 추세 방향에서 S1 눌림은 전통적 매수 자리.
  왜 안 통할 것 같은가: E 트랙 e009(피벗)·e077 주간 피벗이 불통과. S1 이 전일 저점 근처(h111 PDL 지정가 실패)라 같은 결론일 가능성이 높다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-PIVOT-LIMIT"
FAR, M_PLACE, VALID, SD = 0.003, 5, 265, 0.025
MIN_TGT = 0.01


def day_trades(by, d):
    tr = C.trend50(d)
    pc = T.prev_ohlc(d)
    if tr == 0 or pc is None:
        return None
    fp = T.floor_pivots(pc["h"], pc["l"], pc["c"])
    b1, b5, vw = C.ctx(by, d)
    c0 = b5[0]["c"]
    if tr > 0:
        lim = fp["S1"]
        if c0 <= lim * (1 + FAR):
            return None
    else:
        lim = fp["R1"]
        if c0 >= lim * (1 - FAR):
            return None
    if (fp["P"] - lim) * tr / lim < MIN_TGT:
        return None
    cands = [dict(m_place=M_PLACE, side=tr, limit=lim, target=fp["P"])]
    return C.one_per_day(b1, d, cands, tag=FAMILY, valid=VALID, sd=SD, hold=600, smin=SD, smax=SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
