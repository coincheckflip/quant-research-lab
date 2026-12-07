# -*- coding: utf-8 -*-
"""
e099_orb30_retest — 30분 오프닝 레인지 돌파 후 되돌림 확인 (지지·저항: 돌파 후 되돌림 / 레벨 = 첫 30분 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ORB30-RETEST
  규칙: 레인지 = 첫 30분(09:30~09:59) 고가 H·저가 L. 10:00 이후 5분봉 종가가 H 위로 마감하면 '돌파 상태'(종가가 H 아래로 내려오면 해제).
        돌파 상태에서 저가 ≤ H×1.001 이고 종가 > H, 양봉 → 롱. L 아래 돌파 후 고가 ≥ L×0.999, 종가 < L, 음봉 → 숏.
        신호 10:05~12:30(m 35~180), 다음 봉 시가 진입, 손절 = 되돌림 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 'break & retest' — 돌파 후 옛 저항이 지지로 바뀌는 교과서(Murphy 역할 전환). e051 은 5분 레인지였고 이건 30분 레인지(더 의미 있는 선).
  왜 통할 것 같은가: 30분 레인지는 시장 합의가 어느 정도 형성된 선이라 역할 전환이 뚜렷할 것.
  왜 안 통할 것 같은가: e051(ORB5 되돌림 −0.08R)·ORB 돌파 계열 대부분 마이너스. 되돌림 없이 달아난 날은 놓침.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ORB30-RETEST"
WIN_A, WIN_B = 35, 180
HOLD = 120
MAX_PER_DAY = 2
TOUCH = 0.001
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    first = [b for b in b5 if b["m"] < 30]
    if len(first) < 6:
        return out
    H0, L0 = max(b["h"] for b in first), min(b["l"] for b in first)
    up = dn = False
    for i, b in enumerate(b5):
        if b["m"] < 30:
            continue
        if len(out) >= MAX_PER_DAY or b["m"] > WIN_B:
            break
        sig = 0
        if WIN_A <= b["m"]:
            if up and b["l"] <= H0 * (1 + TOUCH) and b["c"] > H0 and b["c"] > b["o"]:
                sig = 1
            elif dn and b["h"] >= L0 * (1 - TOUCH) and b["c"] < L0 and b["c"] < b["o"]:
                sig = -1
        up = b["c"] > H0
        dn = b["c"] < L0
        if sig:
            stop = b["l"] * (1 - BUF) if sig > 0 else b["h"] * (1 + BUF)
            E.enter(out, c, i, sig, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
