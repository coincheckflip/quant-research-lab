# -*- coding: utf-8 -*-
"""
e036_ib_break — Initial Balance(첫 60분) 이탈 연장 (지지·저항: 마켓 프로파일 IB 고저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-IB-BREAK
  규칙: IB = 개장 후 첫 60분(09:30~10:30)의 고가·저가. 11:00 이후(신호 봉 시작 m 60~270 = 10:30~14:00) 5분봉 종가가 IB 고가 위이고 양봉이면 롱,
        IB 저가 아래이고 음봉이면 숏. 손절 = IB 중간값, 익절 = 진입가 ± IB 폭(가격) ×1, 보유 120분, 진입 = 다음 봉 시가. 하루 1회.
  값의 출처: James Dalton 'Mind Over Markets' — 첫 60분 균형(IB) 이탈은 '연장(range extension)' 으로 추세일 신호. 폭 ×1 목표는 IB 연장 관행(e001 과 같은 형식).
  왜 통할 것 같은가: 60분 균형이 한쪽으로 깨지면 불균형이 길게 이어짐.
  왜 안 통할 것 같은가: e001(15분 레인지)·e007(30분 레인지)이 이미 ≈0 — 60분 레인지로 바꿔도 같은 결과일 수 있음. IB 폭이 커서 손절(중간값)이 멀고 목표가 멀면 시간 청산이 많아짐.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-IB-BREAK"
IB_MIN = 60
WIN_A, WIN_B = 60, 270
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    ib = T.opening_range(c["b1"], d, IB_MIN)
    out = []
    if not ib:
        return out
    mid, width = (ib["h"] + ib["l"]) / 2, ib["h"] - ib["l"]
    for i, b in enumerate(c["b5"]):
        if out:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        side = 0
        if b["c"] > ib["h"] and b["c"] > b["o"]:
            side = 1
        elif b["c"] < ib["l"] and b["c"] < b["o"]:
            side = -1
        if not side:
            continue
        e = E.next_open(c, i)
        if e is None:
            continue
        E.enter(out, c, i, side, stop=mid, target=e + side * width, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
