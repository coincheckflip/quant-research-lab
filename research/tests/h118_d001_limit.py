# -*- coding: utf-8 -*-
"""
h118_d001_limit — d001(② ∪ 전일 종가 기준 ±2% 추세)을 지정가(−0.1%)로, 필터 없음 (트랙 H, 매매 수 확보)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-D001-LIMIT   (1번째)
  규칙: 신호 = ② 의 pull_at 기본 RULE 또는 anchor='pc'(전일 종가 대비 ±2%) 둘 중 하나(d001 합집합, 방향별 첫 신호). 신호 봉 마감에 종가 −0.1%(롱)/+0.1%(숏) 지정가, 유효 15분,
        손절 신호 봉 저점(고점) 1.5~3%, 익절 +3%, 보유 120분, 15:55 청산, 하루 1회. (h113 에 전일 종가 기준 신호를 더한 것 — 판정 매매 수 ≥ 110 을 위한 사전 선택.)
  값의 출처: d001(트랙 D 챔피언 계열) + h113 의 지정가 값.
  왜 통할 것 같은가: d001 은 같은 비용에서 oos +25.8R(125회/2년)·최근 1년 +38.5R 로 ② 보다 매매가 많다. 지정가가 질을 더 올린다(h101·h113 에서 같은 신호의 R 이 두 배).
  왜 안 통할 것 같은가: 추가된 pc 신호는 과거 1년(2024-10~)에서 약했다(d001 앞 −7.7R). 앞 구간 음수가 더 깊어질 수 있다.
  사후 착시 위험: 중간 (d001 이 최근 1년에 맞춰 골라진 규칙).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-D001-LIMIT"
OFFSET, VALID, TP, HOLD = 0.001, 15, 0.03, 120
SMIN, SMAX = 0.015, 0.03


def day_trades(by, d):
    b1, b5, vw = C.ctx(by, d)

    def cands():
        for i, side, ref in C.pull_cands(b5, vw, d, use_pc=True):
            b = b5[i]
            yield dict(m_place=b["m"] + 5, side=side, limit=b["c"] * (1 - side * OFFSET), stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
