# -*- coding: utf-8 -*-
"""
e059_clv_cont — 전일 종가 위치(일봉 맥락) 지속 (일봉 맥락 + 개장 15분 확인)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CLV-CONT
  규칙: 전일 종가 위치 CLV = (종가−저가)/(고가−저가). CLV ≥ 0.75(강하게 마감)이고 오늘 시가 ≥ 전일 종가이고 개장 15분(09:30~09:45) 종가가 시가 위 → 09:45 롱.
        CLV ≤ 0.25 이고 시가 ≤ 전일 종가이고 개장 15분 종가가 시가 아래 → 09:45 숏. 손절 = 개장 15분 반대 끝 ∓0.1%(4% 넘으면 패스), 익절 없음, 15:55 강제 청산(보유 최대). 하루 1회.
  값의 출처: Crabel/Connors 류 '종가 위치(close location value) 지속' 일봉 통계. 0.75/0.25 는 시험 전 고정.
  왜 통할 것 같은가: 강한 마감 + 갭 방향 + 개장 확인이 같은 쪽이면 추세일 확률↑.
  왜 안 통할 것 같은가: 익절이 없어 종일 변동에 노출. ② 와 같은 '추세일' 개념의 느슨한 판.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CLV-CONT"
HI, LO = 0.75, 0.25
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    pdv = c["pd"]
    if not pdv or pdv["h"] <= pdv["l"]:
        return out
    clv = (pdv["c"] - pdv["l"]) / (pdv["h"] - pdv["l"])
    xs = [b for b in T.bars(c["b1"], d, 1) if 0 <= b["m"] < 15]
    if len(xs) < 10:
        return out
    o, cl = xs[0]["o"], xs[-1]["c"]
    H, L = max(b["h"] for b in xs), min(b["l"] for b in xs)
    if clv >= HI and o >= pdv["c"] and cl > o:
        side, stop = 1, L * (1 - BUF)
    elif clv <= LO and o <= pdv["c"] and cl < o:
        side, stop = -1, H * (1 + BUF)
    else:
        return out
    t = T.trade(c["b1"], d, 15, side, stop=stop, hold=400, tag=FAMILY)
    if t:
        out.append(t)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
