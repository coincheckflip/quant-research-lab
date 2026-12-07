# -*- coding: utf-8 -*-
"""
h108_gap_pull — 갭 상승 출발한 날 첫 15분 고가에서 −1.5% 눌림 지정가 매수 (트랙 H B계열, 롱만)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-GAP-PULL   (1번째)
  규칙: 시가/전일 종가 − 1 ≥ +1.5% 인 날만. 첫 15분(09:30~09:45, 1분봉) 고가 H15. 09:45(m=15) 에 H15 × (1 − 1.5%) 에 롱 지정가, 11:00(m=90) 까지 유효(75분).
        체결되면 손절 2.5% 고정, 익절 = H15(첫 15분 고가, 체결가 +1.5% 근처), 15:55 청산. 하루 1회. 롱만(숏 없음).
  값의 출처: queue_h.md 사전 값(갭 +1.5% · 눌림 −1.5% · 11:00 · 손절 2.5% · 익절 첫 15분 고가).
  왜 통할 것 같은가: 상승 갭 날 초반 급등 뒤 눌림은 매수세가 다시 받는 자리 — 상승장 갭의 첫 눌림 매수.
  왜 안 통할 것 같은가: 갭 상승이 소진되는 날은 눌린 뒤 더 내려간다(손절 2.5% 에 걸림). 갭 ≥ +1.5% 인 날 자체가 적어 매매 수 110 에 못 미칠 가능성이 크다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-GAP-PULL"
GAP_MIN, PULL, SD = 0.015, 0.015, 0.025
M_PLACE, VALID = 15, 75


def day_trades(by, d):
    pc = T.prev_ohlc(d)
    if pc is None:
        return None
    b1 = by[d]
    if b1[0][1] / pc["c"] - 1 < GAP_MIN:
        return None
    xs = [b for b in T.bars(b1, d, 1) if b["m"] < M_PLACE]
    if len(xs) < 10:
        return None
    h15 = max(b["h"] for b in xs)
    cands = [dict(m_place=M_PLACE, side=1, limit=h15 * (1 - PULL), sd=SD, target=h15)]
    return C.one_per_day(b1, d, cands, tag=FAMILY, valid=VALID, hold=600, smin=SD, smax=SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
