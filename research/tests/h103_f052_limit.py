# -*- coding: utf-8 -*-
"""
h103_f052_limit — f052(변동성 비례 문턱·익절 ② 눌림)를 h101 방식 지정가로 (트랙 H, 비용 0.08%)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-F052-LIMIT   (1번째)
  규칙: f052 신호 그대로 — A = 직전 10일 일봉 ATR%(전일 종가 대비), move = 0.5A, 익절 tp = 0.75A, 신호 = ② 의 pull_at(시가 기준, 없으면 전일 종가 기준) —
        신호 봉 마감에 h101 처럼 종가 −0.2%(롱)/+0.2%(숏) 지정가, 유효 15분, 손절 = 신호 봉 저점(고점) 1.5%~3%, 보유 120분, 15:55 청산, 하루 1회.
  값의 출처: f052(잠금 전 고정된 0.5·0.75) + h101 의 지정가 값.
  왜 통할 것 같은가: f052 는 비용 0.08% 로도 oos +31.7R(152회)로 ② 보다 높았다. 지정가로 더 싸게 사면 비용·손절 모두 유리.
  왜 안 통할 것 같은가: h101 과 같은 역선택. f052 의 이익은 2025-10~ 에 몰려 있다(앞 +0.0R).
  사후 착시 위험: 중간 (f052 가 oos 에서 ② 를 이긴 것을 알고 만든 시험).
  같은 계열 몇 번째: 1번째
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
OFFSET, VALID, HOLD = 0.002, 15, 120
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
