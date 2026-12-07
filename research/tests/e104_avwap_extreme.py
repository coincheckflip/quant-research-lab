# -*- coding: utf-8 -*-
"""
e104_avwap_extreme — 그날 저점·고점에서 시작한 앵커드 VWAP 첫 눌림 (보조지표·지지: Brian Shannon 방식)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-AVWAP-EXTREME
  규칙: 5분봉 i (m ≥ 60). 직전 완성 봉까지의 그날 최저가 봉(LOD)이 6봉(30분) 이상 전이면 그 봉부터 직전 봉까지 대표가(h+l+c)/3×거래량 누적 AVWAP.
        이번 봉 저가 ≤ AVWAP×1.001, 종가 > AVWAP, 양봉 → 롱(LOD 앵커). 최고가 봉(HOD)이 6봉 이상 전이면 같은 방식으로 고가 ≥ AVWAP×0.999, 종가 < AVWAP, 음봉 → 숏.
        다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 신호 10:30~14:30(m 60~300), 하루 최대 2회, 앵커별 첫 터치만(앵커가 바뀌면 새로).
  값의 출처: Brian Shannon 'Technical Analysis Using Multiple Timeframes' — 중요한 저점·고점에서 앵커한 VWAP 이 그 스윙의 평균 매수·매도 단가라 지지·저항.
  왜 통할 것 같은가: 저점 매수자의 평균 단가 위에서는 눌림이 지지받는다는 논리.
  왜 안 통할 것 같은가: e043 VWAP 재진입·e045 AVWAP(전일 극값 앵커) 마이너스. 그날 극값 앵커는 눌림 조건이 ② 와 비슷해 새로움이 적음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-AVWAP-EXTREME"
WIN_A, WIN_B = 60, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001
TOL = 0.001
GAP = 6


def avwap(bs, a, z):
    pv = vv = 0.0
    for x in bs[a:z + 1]:
        pv += (x["h"] + x["l"] + x["c"]) / 3 * x["v"]
        vv += x["v"]
    return pv / vv if vv else None


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    used = set()
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < GAP + 1:
            continue
        prior = b5[:i]
        ia = min(range(len(prior)), key=lambda k: prior[k]["l"])
        ib = max(range(len(prior)), key=lambda k: prior[k]["h"])
        if i - ia >= GAP and ("L", ia) not in used:
            av = avwap(b5, ia, i - 1)
            if av and b["l"] <= av * (1 + TOL) and b["c"] > av and b["c"] > b["o"]:
                used.add(("L", ia))
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                continue
        if i - ib >= GAP and ("H", ib) not in used:
            av = avwap(b5, ib, i - 1)
            if av and b["h"] >= av * (1 - TOL) and b["c"] < av and b["c"] < b["o"]:
                used.add(("H", ib))
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
