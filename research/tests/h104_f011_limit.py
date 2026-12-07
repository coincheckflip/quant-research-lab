# -*- coding: utf-8 -*-
"""
h104_f011_limit — d001 + 일봉 50일선 방향 필터(f011)를 h101 방식 지정가로 (트랙 H, 비용 0.08%)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-F011-LIMIT   (1번째)
  규칙: 신호 = ② ∪ 전일 종가 기준 ±2% 추세(d001: pull_at 기본 + anchor='pc'), 방향 = 전일 종가가 직전 50일 종가 평균 위면 롱만, 아래면 숏만(f011).
        신호 봉 마감에 종가 −0.2%(롱)/+0.2%(숏) 지정가, 유효 15분, 손절 = 신호 봉 저점(고점) 1.5%~3%, 익절 +3%, 보유 120분, 15:55 청산, 하루 1회.
  값의 출처: d001·f011 고정 값 + h101 지정가 값.
  왜 통할 것 같은가: 추세 방향 필터는 역추세 매매를 없앤다(f011 은 oos 에서 비용 0.08% +22.5R, 승률이 높음). 지정가로 비용·손절이 유리.
  왜 안 통할 것 같은가: f011 합계(+22.5R)는 ② 보다 낮았다. 지정가는 매매를 줄이고 매매 수 ≥110 에 못 미칠 수 있다.
  사후 착시 위험: 중간 (f011 의 oos 결과를 알고 만든 시험).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-F011-LIMIT"
OFFSET, VALID, TP, HOLD = 0.002, 15, 0.03, 120
SMIN, SMAX = 0.015, 0.03


def day_trades(by, d):
    tr = C.trend50(d)
    if tr == 0:
        return None
    b1, b5, vw = C.ctx(by, d)

    def cands():
        for i, side, ref in C.pull_cands(b5, vw, d, use_pc=True, sides=(tr,)):
            b = b5[i]
            yield dict(m_place=b["m"] + 5, side=side, limit=b["c"] * (1 - side * OFFSET), stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
