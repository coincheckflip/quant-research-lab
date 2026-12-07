# -*- coding: utf-8 -*-
"""
e051_orb5_retest — 첫 5분봉 고저 돌파 후 되돌림 (지지·저항: 돌파 후 되돌림 / 레벨 = 개장 5분 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ORB5-RETEST
  규칙: 레벨 = 첫 5분봉(09:30~09:35) 고가 H0 / 저가 L0. 5분봉 종가가 H0 위로 마감하면 '돌파' 상태(저가 L0 아래 마감 → 하향 돌파 상태). 돌파 상태에서
        이후 봉의 저가가 H0×1.001 이하로 되돌아오고 종가는 H0 위 양봉 → 롱 (하향은 대칭: 고가가 L0×0.999 이상 되돌아오고 종가 L0 아래 음봉 → 숏).
        종가가 레벨 반대편으로 되돌아가면 돌파 상태 해제. 신호 09:40~11:30(m 10~120), 다음 봉 시가 진입, 손절 = 되돌림 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Crabel/Zarattini 류 5분 ORB 에 'retest' 를 붙인 표준형. 0.1% 터치폭 고정.
  왜 통할 것 같은가: 가짜 돌파를 한 번 거르고 지지로 바뀐 자리에서 진입.
  왜 안 통할 것 같은가: 개장 15분 돌파(e001) 가 −0.06R, 되돌림 매수는 대개 표본이 적음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ORB5-RETEST"
WIN_A, WIN_B = 10, 120
HOLD = 120
MAX_PER_DAY = 2
TOUCH = 0.001
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    if len(b5) < 3 or b5[0]["m"] != 0:
        return out
    H0, L0 = b5[0]["h"], b5[0]["l"]
    up = dn = False
    for i in range(1, len(b5)):
        b = b5[i]
        if len(out) >= MAX_PER_DAY or b["m"] > WIN_B:
            break
        sig = 0
        if WIN_A <= b["m"]:
            if up and b["l"] <= H0 * (1 + TOUCH) and b["c"] > H0 and b["c"] > b["o"]:
                sig = 1
            elif dn and b["h"] >= L0 * (1 - TOUCH) and b["c"] < L0 and b["c"] < b["o"]:
                sig = -1
        if b["c"] > H0:
            up = True
        elif b["c"] < H0:
            up = False
        if b["c"] < L0:
            dn = True
        elif b["c"] > L0:
            dn = False
        if sig:
            stop = b["l"] * (1 - BUF) if sig > 0 else b["h"] * (1 + BUF)
            E.enter(out, c, i, sig, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
