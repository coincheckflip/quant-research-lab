# -*- coding: utf-8 -*-
"""
e087_pm_level_reject — 프리마켓 고가/저가 첫 터치 반등·거부 (지지·저항: 첫 터치 반등/거부 / 레벨 = 프리마켓 고·저, 시가가 그 안에서 열린 날)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PM-REJECT
  규칙: 프리마켓 고가 PMH·저가 PML (04:00~09:29 ET, 개장 전 확정). 시가가 PML 와 PMH 사이에서 열린 날만. 그날 각 레벨 첫 터치만:
        5분봉 고가 ≥ PMH×0.998 이고 종가 < PMH + 음봉 → 숏(저항 거부). 저가 ≤ PML×1.002 이고 종가 > PML + 양봉 → 롱(지지 반등).
        신호 09:35~14:30(m 5~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 프리마켓 고저는 데이트레이더가 가장 먼저 긋는 수평선(Ross Cameron 등). e041 은 '갭 + 돌파 추종' 이었고 이건 '범위 안 개장 + 거부'.
  왜 통할 것 같은가: 프리마켓 극값은 전날 저녁~아침 사이 거래된 한계 가격이라 정규장 초반 거부 반응이 잦음.
  왜 안 통할 것 같은가: SOXL 프리마켓 거래량이 얇아 극값이 우연한 스파이크일 수 있음. 일반 레벨 첫 터치 반응(e002·e006·e009·e016)은 표본 작거나 0.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PM-REJECT"
WIN_A, WIN_B = 5, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    pm = c["pm"]
    if not pm:
        return out
    hi, lo, o = pm["h"], pm["l"], c["open"]
    if not (lo < o < hi):
        return out
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if "H" not in used and b["h"] >= hi * (1 - TOL) and b["c"] < hi and b["c"] < b["o"]:
            used.add("H")
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif "L" not in used and b["l"] <= lo * (1 + TOL) and b["c"] > lo and b["c"] > b["o"]:
            used.add("L")
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
