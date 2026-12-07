# -*- coding: utf-8 -*-
"""
e090_daily_ma — 일봉 20일·50일 이동평균선을 장중 지지·저항으로 (지지·저항: 첫 터치 반등/거부 / 레벨 = 일봉 SMA20·SMA50)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-DAILY-MA
  규칙: 레벨 = 전일까지의 일봉 종가 SMA(20), SMA(50) (고정 값, 그날 안 변함). 그날 각 레벨 첫 터치만:
        직전 5분봉 종가가 레벨 위였고 이번 봉 저가 ≤ 레벨×1.002, 종가 > 레벨, 양봉 → 롱(지지). 직전 종가가 레벨 아래였고 고가 ≥ 레벨×0.998, 종가 < 레벨, 음봉 → 숏(저항).
        신호 10:00~14:30(m 30~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 미국 트레이더가 가장 많이 보는 일봉 20·50 DMA(Minervini·O'Neil 등).
  왜 통할 것 같은가: 가장 널리 보는 수평선이라 자기실현 가능성이 큼.
  왜 안 통할 것 같은가: e065(5분 EMA200)·e046 모두 마이너스. 일봉선이 SOXL 하루 변동폭(5~10%) 안에 있는 날만 터치 → 표본 적음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-DAILY-MA"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    lvls = [x for x in (T.daily_sma(d, 20), T.daily_sma(d, 50)) if x]
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        pc = c["b5"][i - 1]["c"]
        for k, L in enumerate(lvls):
            if k in used:
                continue
            if pc > L and b["l"] <= L * (1 + TOL) and b["c"] > L and b["c"] > b["o"]:
                used.add(k)
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
            if pc < L and b["h"] >= L * (1 - TOL) and b["c"] < L and b["c"] < b["o"]:
                used.add(k)
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
