# -*- coding: utf-8 -*-
"""
h117_f011_limit2 — h104 의 2번째: 지정가 거리 −0.2% → −0.1% 하나만 바꿈 (트랙 H)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-F011-LIMIT   (2번째)
  바꾼 것 하나: 지정가 거리 0.2% → 0.1% (h113·h114 와 같은 변경·같은 이유). 나머지(d001 신호 + 50일선 방향 필터, 유효 15분, 손절 신호 봉 저점 1.5~3%, 익절 +3%, 120분, 하루 1회)는 h104 와 같다.
  이유: h104 는 85회 < 110 — 앞·뒤 구간이 모두 플러스인 유일한 가설이라 매매 수 문턱에 다가갈 수 있는지 본다(체결 증가).
  반대 근거: 50일선 필터가 줄인 매매는 필터 때문이라 거리를 줄여도 110회에는 못 미칠 수 있다.
  사후 착시 위험: 중간 (h104 결과 85회 +24.8R, 앞 +4.0R 를 본 뒤의 시험).
  같은 계열 몇 번째: 2번째 (1번째 평균 R > 0 이라 허용)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-F011-LIMIT"
OFFSET, VALID, TP, HOLD = 0.001, 15, 0.03, 120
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
