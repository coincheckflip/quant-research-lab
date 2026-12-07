# -*- coding: utf-8 -*-
"""
e012_cam_brk — 카마릴라 H4/L4 돌파 추종 (지지·저항: 돌파 추종 / 레벨 = 카마릴라 H4·L4)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CAM-BRK
  규칙: 카마릴라 피벗(전일 고·저·종가)의 H4(= 종가 + 0.55×범위), L4(= 종가 − 0.55×범위), H3, L3.
        5분봉 종가가 H4 위 → 롱, L4 아래 → 숏. 손절 = H3(롱) / L3(숏), 익절 2R, 보유 120분.
        신호 봉 시작 09:45~13:00(m 15~210), 진입 = 다음 봉 시가. 하루 1회.
  값의 출처: 카마릴라 피벗 표준(H4/L4 돌파 = 추세 시작). 손절·익절은 대기열 값.
  왜 통할 것 같은가: 전일 범위의 55% 를 넘는 움직임은 변동성 확장 신호, 추세일이 이어짐.
  왜 안 통할 것 같은가: SOXL 은 전일 범위가 이미 커서 H4 가 먼 곳 — 신호가 드물고 늦음. 갭으로 시작부터 H4 밖이면 추격 진입.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CAM-BRK"
WIN_A, WIN_B = 15, 210
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    cam = T.camarilla(c["pd"]["h"], c["pd"]["l"], c["pd"]["c"])
    for i, b in enumerate(c["b5"]):
        if out:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if b["c"] > cam["H4"]:
            E.enter(out, c, i, 1, stop=cam["H3"], tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif b["c"] < cam["L4"]:
            E.enter(out, c, i, -1, stop=cam["L3"], tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
