# -*- coding: utf-8 -*-
"""
e078_week_open — 주간 시가(그 주 첫 거래일 시가) 첫 터치 반응 (지지·저항: 첫 터치 반등 / 레벨 = 주간 시가)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-WEEK-OPEN
  규칙: 레벨 W = 그 ISO 주 첫 거래일 정규장 시가 (월요일 당일은 제외 — 그날 시가는 레벨이 아니라 시가). 화~금:
        직전 5분봉 종가가 W 위였고 이번 봉 저가 ≤ W×1.002, 종가 > W, 양봉 → 롱. 직전 종가가 W 아래였고 고가 ≥ W×0.998, 종가 < W, 음봉 → 숏. 그날 첫 터치 하나만.
        신호 10:00~14:30(m 30~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: 'weekly open' 은 FX·지수 데이트레이더가 흔히 긋는 주간 수평선.
  왜 통할 것 같은가: 한 주의 방향(주 시가 위/아래)을 가르는 심리적 기준선.
  왜 안 통할 것 같은가: 레벨 하나라 표본이 적고(주 4일), SOXL 주간 변동이 커서 주 시가에서 멀어지기 쉬움. 일간 시가 레벨 계열 e060(오픈 드라이브)도 0.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-WEEK-OPEN"
WIN_A, WIN_B = 30, 300
HOLD = 120
TOL = 0.002
BUF = 0.001


def week_open(d):
    dl, ds = T.daily()
    wk = d.isocalendar()[:2]
    wd = [x for x in ds if x.isocalendar()[:2] == wk and x <= d]
    if not wd or wd[0] == d:
        return None
    return dl[wd[0]]["o"]


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    W = week_open(d)
    if W is None:
        return out
    for i, b in enumerate(c["b5"]):
        if out or not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        pc = c["b5"][i - 1]["c"]
        if pc > W and b["l"] <= W * (1 + TOL) and b["c"] > W and b["c"] > b["o"]:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
        if pc < W and b["h"] >= W * (1 - TOL) and b["c"] < W and b["c"] < b["o"]:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
