# -*- coding: utf-8 -*-
"""
h114_f052_limit2 — h103 의 2번째: 지정가 거리 −0.2% → −0.1% 하나만 바꿈 (트랙 H)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-F052-LIMIT   (2번째)
  바꾼 것 하나: 지정가 거리 0.2% → 0.1%. 나머지(f052 신호: move 0.5A · 익절 0.75A, ② 눌림 신호 시가/전일 종가 기준, 유효 15분, 손절 신호 봉 저점 1.5~3%, 120분, 하루 1회)는 h103 과 같다.
  이유: h103 은 88회 < 110 (f052 시장가 152회에서 지정가 미체결로 줄었다). 거리를 줄이면 체결이 늘어 매매 수 문턱에 다가간다. h113 과 같은 이유·같은 변경.
  반대 근거: 매매 수가 늘어도 늘어난 매매는 '강한 반등' 쪽이라 질이 같다는 보장 없음.
  사후 착시 위험: 중간 (h103 결과 88회 +37.8R, 앞 −3.0R 를 본 뒤의 시험).
  같은 계열 몇 번째: 2번째 (1번째 평균 R > 0 이라 허용)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

M = H.M
FAMILY = "H-F052-LIMIT"
K_MOVE, K_TP = 0.5, 0.75
OFFSET, VALID, HOLD = 0.001, 15, 120
SMIN, SMAX = 0.015, 0.03


def day_trades(by, d):
    pcl = T.prev_ohlc(d)
    atr = T.daily_atr(d, 10)
    if pcl is None or atr is None:
        return None
    A = atr / pcl["c"]
    b1, b5, vw = C.ctx(by, d)
    rule = dict(M.RULE, move=K_MOVE * A)

    def cands():
        for i, side, ref in C.pull_cands(b5, vw, d, use_pc=True, rule=rule):
            b = b5[i]
            yield dict(m_place=b["m"] + 5, side=side, limit=b["c"] * (1 - side * OFFSET), stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=K_TP * A, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
