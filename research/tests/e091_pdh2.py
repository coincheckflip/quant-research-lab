# -*- coding: utf-8 -*-
"""
e091_pdh2 — 2일 전(전전일) 고가·저가 첫 터치 거부/반등 (지지·저항: 첫 터치 반등/거부 / 레벨 = 전전일 고·저, 전일 범위 밖에 있을 때만)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PDH2
  규칙: 레벨 = 전전일 정규장 고가 H2·저가 L2 (전날까지 확정). 전일 고가보다 높은 H2, 전일 저가보다 낮은 L2 만 레벨로 씀(전일 선과 겹치지 않는 독립 선).
        그날 각 레벨 첫 터치만: 5분봉 고가 ≥ H2×0.998, 종가 < H2, 음봉 → 숏. 저가 ≤ L2×1.002, 종가 > L2, 양봉 → 롱.
        신호 10:00~14:30(m 30~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 멀티데이 고저 = 'swing high/low' 지지·저항 교과서(Murphy). 전일 고저(e002 계열)와 다른 독립 레벨.
  왜 통할 것 같은가: 전일 선은 모두가 보지만 전전일 선은 덜 닳아 처음 닿을 때 반응이 남아 있을 수 있음.
  왜 안 통할 것 같은가: PDH/PDL 거부(e002·e016)가 이미 마이너스. 범위 밖에 있는 날은 드물어 표본 적음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PDH2"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    p2 = T.prev_days(d, 2)
    if len(p2) < 2 or not c["pd"]:
        return out
    dl = T.daily()[0]
    x2 = dl[p2[0]]
    lv = []
    if x2["h"] > c["pd"]["h"]:
        lv.append(("H", x2["h"]))
    if x2["l"] < c["pd"]["l"]:
        lv.append(("L", x2["l"]))
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        for k, L in lv:
            if k in used:
                continue
            if k == "H" and b["h"] >= L * (1 - TOL) and b["c"] < L and b["c"] < b["o"]:
                used.add(k)
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            elif k == "L" and b["l"] <= L * (1 + TOL) and b["c"] > L and b["c"] > b["o"]:
                used.add(k)
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
