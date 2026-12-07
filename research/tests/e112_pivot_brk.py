# -*- coding: utf-8 -*-
"""
e112_pivot_brk — 플로어 피벗 R1/S1 종가 돌파 추종 (지지·저항: 돌파 추종 / 레벨 = 전일 피벗 R1·S1)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PIVOT-BRK
  규칙: 전일 고·저·종가로 플로어 피벗 P·R1·S1 (전날까지 확정). 5분봉 종가가 R1 위로 처음 마감(직전 봉 종가는 R1 이하) → 롱, S1 아래로 처음 마감 → 숏. 그날 각 방향 첫 돌파만.
        다음 봉 시가 진입, 손절 = P(피벗, 손절폭 0.5~4% 밖이면 패스), 익절 2R, 보유 120분, 신호 09:45~13:30(m 15~240), 하루 최대 2회.
  값의 출처: 플로어 트레이더 피벗(Pivot Boss 등) — R1/S1 돌파는 추세일 신호, 피벗 P 가 돌파 실패선. e008 E-PIVOT 은 P·S1 첫 터치 반등이었고 이건 R1/S1 '돌파 추종'.
  왜 통할 것 같은가: 많은 트레이더가 보는 선이라 돌파가 확인되면 추격 매수가 따라붙음.
  왜 안 통할 것 같은가: e008 피벗 반등·e015 카마릴라 H4 돌파 추종 모두 마이너스. SOXL 일변동이 커서 R1 이 장 초반에 이미 지나가는 날이 많음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PIVOT-BRK"
WIN_A, WIN_B = 15, 240
HOLD = 120
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    pv = T.floor_pivots(c["pd"]["h"], c["pd"]["l"], c["pd"]["c"])
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        pc = c["b5"][i - 1]["c"]
        if "U" not in used and pc <= pv["R1"] < b["c"]:
            used.add("U")
            E.enter(out, c, i, 1, stop=pv["P"], tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif "D" not in used and pc >= pv["S1"] > b["c"]:
            used.add("D")
            E.enter(out, c, i, -1, stop=pv["P"], tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
