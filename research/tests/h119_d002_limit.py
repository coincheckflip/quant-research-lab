# -*- coding: utf-8 -*-
"""
h119_d002_limit — d002(② ∪ 전일 종가 ±2% ∪ 당일 고점 기준 peak)를 지정가(−0.1%)로 (트랙 H, 매매 수 확보)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-D002-LIMIT   (1번째)
  규칙: 신호 = ② 기본 RULE ∪ anchor='pc'(전일 종가 대비 ±2%) ∪ anchor='peak'(그날 한 번이라도 시가 대비 ±2% 갔으면) 합집합 — 앞에서부터 먼저 성립하는 것의 기준가(눌림 봉 저점/고점)를 쓴다, 방향별 첫 신호.
        신호 봉 마감에 종가 −0.1%(롱)/+0.1%(숏) 지정가, 유효 15분, 손절 신호 봉 저점(고점) 1.5~3%, 익절 +3%, 120분, 15:55 청산, 하루 1회.
  값의 출처: d002(트랙 D) + h113 지정가 값.
  왜 통할 것 같은가: 진입 신호원이 가장 많아(②·pc·peak) 매매 수 문턱 110 을 가장 쉽게 넘고, 지정가로 질을 올린다.
  왜 안 통할 것 같은가: peak 추가분은 질이 낮았다(h011 확인 기간 승률 54%). 신호가 겹쳐 같은 날 중복이라 늘어나는 매매는 적을 수 있다.
  사후 착시 위험: 중간 (d002 결과를 본 뒤).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

M = H.M
FAMILY = "H-D002-LIMIT"
OFFSET, VALID, TP, HOLD = 0.001, 15, 0.03, 120
SMIN, SMAX = 0.015, 0.03


def day_trades(by, d):
    b1, b5, vw = C.ctx(by, d)
    pc = T.prev_ohlc(d)
    rules = [M.RULE]
    if pc:
        rules.append(dict(M.RULE, anchor="pc", pc=pc["c"]))
    rules.append(dict(M.RULE, anchor="peak"))

    def cands():
        done = {1: False, -1: False}
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = None
                for r in rules:
                    ref = M.pull_at(b5, vw, i, side, r)
                    if ref is not None:
                        break
                if ref is None:
                    continue
                done[side] = True
                b = b5[i]
                yield dict(m_place=b["m"] + 5, side=side, limit=b["c"] * (1 - side * OFFSET), stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
