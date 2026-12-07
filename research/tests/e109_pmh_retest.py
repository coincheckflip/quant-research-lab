# -*- coding: utf-8 -*-
"""
e109_pmh_retest — 프리마켓 고가(저가) 위(아래)에서 개장 후 레벨까지 되돌림 → 지지(저항) 확인 (지지·저항: 개장 돌파 후 되돌림 / 레벨 = 프리마켓 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PMH-RETEST
  규칙: 시가(09:30)가 프리마켓 고가 PMH 보다 위에서 열린 날: 5분봉 저가 ≤ PMH×1.001, 종가 > PMH, 양봉 → 롱(옛 저항이 지지). 시가가 프리마켓 저가 PML 아래에서 열린 날: 고가 ≥ PML×0.999, 종가 < PML, 음봉 → 숏.
        신호 09:35~11:30(m 5~120), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: 프리마켓 고·저 = Ross Cameron 류 데이트레이더의 기본 수평선. 개장 갭으로 레벨 밖에서 시작하면 그 레벨은 '이미 돌파된' 선 → 되돌림 지지 확인(Murphy 역할 전환).
  왜 통할 것 같은가: 레벨 밖에서 열린 것 자체가 돌파 확인이고 되돌림 지지는 손절폭이 작음.
  왜 안 통할 것 같은가: e087(범위 안 개장 거부)·e041(갭 앤 고) 마이너스. 해당 날이 적어 표본 작음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PMH-RETEST"
WIN_A, WIN_B = 5, 120
HOLD = 120
BUF = 0.001
TOUCH = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    pm = c["pm"]
    if not pm:
        return out
    o = c["open"]
    mode = 1 if o > pm["h"] else (-1 if o < pm["l"] else 0)
    if not mode:
        return out
    for i, b in enumerate(c["b5"]):
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if mode == 1 and b["l"] <= pm["h"] * (1 + TOUCH) and b["c"] > pm["h"] and b["c"] > b["o"]:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
        if mode == -1 and b["h"] >= pm["l"] * (1 - TOUCH) and b["c"] < pm["l"] and b["c"] < b["o"]:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
