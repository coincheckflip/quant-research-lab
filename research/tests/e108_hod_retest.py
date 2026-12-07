# -*- coding: utf-8 -*-
"""
e108_hod_retest — 장중 고점(저점) 돌파 후 옛 고점 되돌림 지지 확인 (지지·저항: 돌파 후 되돌림 / 레벨 = 그날 돌파된 직전 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-HOD-RETEST
  규칙: 5분봉 i (m ≥ 30). 직전 봉까지의 그날 최고가 L 을 이번 봉 종가가 넘으면 '돌파(롱)', 기록 L·위치 i. (종가가 L 아래로 마감하면 해제.)
        돌파 후 2봉 이상 ~ 12봉 이내에 봉 저가 ≤ L×1.001, 종가 > L, 양봉 → 롱. 최저가 돌파·되돌림(고가 ≥ L×0.999, 종가 < L, 음봉)은 대칭 숏.
        다음 봉 시가 진입, 손절 = 되돌림 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 신호 10:05~14:30, 하루 최대 2회.
  값의 출처: Wyckoff·Murphy '돌파한 저항선은 지지로 바뀐다'(역할 전환), 장중판 'HOD break & retest'. e032 는 돌파 추종, 이건 되돌림 확인.
  왜 통할 것 같은가: 돌파 직후 되돌림을 기다리면 가짜 돌파를 걸러내고 손절폭도 작아짐.
  왜 안 통할 것 같은가: e051·e099 돌파 후 되돌림 계열이 마이너스. 강한 돌파는 되돌림 없이 달아남.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-HOD-RETEST"
WIN_A, WIN_B = 35, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001
TOUCH = 0.001
MAXWAIT = 12


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    up = dn = None  # (level, index)
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if i < 1:
            continue
        sig = 0
        if b["m"] >= WIN_A:
            if up and 2 <= i - up[1] <= MAXWAIT and b["l"] <= up[0] * (1 + TOUCH) and b["c"] > up[0] and b["c"] > b["o"]:
                sig = 1
            elif dn and 2 <= i - dn[1] <= MAXWAIT and b["h"] >= dn[0] * (1 - TOUCH) and b["c"] < dn[0] and b["c"] < b["o"]:
                sig = -1
        if b["m"] >= 30:
            hod = max(x["h"] for x in b5[:i])
            lod = min(x["l"] for x in b5[:i])
            if b["c"] > hod:
                up = (hod, i)
            elif up and b["c"] < up[0]:
                up = None
            if b["c"] < lod:
                dn = (lod, i)
            elif dn and b["c"] > dn[0]:
                dn = None
        if sig and b["m"] <= WIN_B:
            stop = b["l"] * (1 - BUF) if sig > 0 else b["h"] * (1 + BUF)
            if sig > 0:
                up = None
            else:
                dn = None
            E.enter(out, c, i, sig, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
