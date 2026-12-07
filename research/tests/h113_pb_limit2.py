# -*- coding: utf-8 -*-
"""
h113_pb_limit2 — h101 의 2번째: 지정가 거리 −0.2% → −0.1% 하나만 바꿈 (트랙 H)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-PB-LIMIT   (2번째)
  바꾼 것 하나: 지정가 거리 0.2% → 0.1% (신호 봉 종가 −0.1%(롱)/+0.1%(숏)). 나머지(② 신호·유효 15분·손절 신호 봉 저점 1.5~3%·익절 +3%·120분·하루 1회)는 h101 과 같다.
  이유: h101 에서 ② 가 매매했지만 지정가가 안 닿은 14일은 ② 로는 승률 86% +12.5R 이었다(가장 강한 반등이 안 닿는 역선택). 거리를 반으로 줄이면 놓침이 줄고 체결가가 시장가에 가까워진다.
  반대 근거: h101 이 ② 보다 좋아진 이유가 더 싼 체결가 자체였다면 거리를 줄일수록 그 이득이 사라진다(+0.30R → +0.24R 쪽으로).
  사후 착시 위험: 중간 (h101 결과: 111회 +32.9R, 앞 −1.7R 를 본 뒤의 시험).
  같은 계열 몇 번째: 2번째 (1번째 평균 R > 0 이라 허용)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-PB-LIMIT"
OFFSET, VALID, TP, HOLD = 0.001, 15, 0.03, 120
SMIN, SMAX = 0.015, 0.03


def day_trades(by, d):
    b1, b5, vw = C.ctx(by, d)

    def cands():
        for i, side, ref in C.pull_cands(b5, vw, d):
            b = b5[i]
            yield dict(m_place=b["m"] + 5, side=side, limit=b["c"] * (1 - side * OFFSET), stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
