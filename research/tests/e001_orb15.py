# -*- coding: utf-8 -*-
"""
e001_orb15 — 오프닝 레인지 15분 돌파 추종 (지지·저항: 돌파 추종 / 레벨 = 개장 후 15분 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ORB15
  규칙: 09:45 이후 5분봉 종가가 첫 15분(09:30~09:45) 고가 위면 롱, 저가 아래면 숏. 신호 봉 시작 09:45~11:30.
        진입 = 다음 봉 시가. 손절 = 레인지 중간값, 익절 = 진입가 ± 레인지 폭(가격) ×1. 하루 1회. 보유 120분.
  값의 출처: Toby Crabel 의 ORB, 데이트레이더 표준 15분 레인지 (대기열 교과서 값)
  왜 통할 것 같은가: 개장 직후 한쪽 방향 돌파는 그날 방향이 되는 경향. 손절이 가까워 R 이 큼.
  왜 안 통할 것 같은가: 3x 레버리지 ETF 는 개장 변동이 커서 가짜 돌파가 많고, 레인지 폭 익절은 손절과 같은 거리라 승률 50% 필요.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ORB15"
OR_MIN = 15
WIN_A, WIN_B = 15, 120
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    orr = T.opening_range(c["b1"], d, OR_MIN)
    out = []
    if not orr:
        return out
    mid, width = (orr["h"] + orr["l"]) / 2, orr["h"] - orr["l"]
    for i, b in enumerate(c["b5"]):
        if out:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        side = 1 if b["c"] > orr["h"] else (-1 if b["c"] < orr["l"] else 0)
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
