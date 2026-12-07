# -*- coding: utf-8 -*-
"""
e088_weekly_vwap — 주간 앵커드 VWAP(월요일 시가부터, 전일 종가까지) 첫 터치 반응 (지지·저항: 첫 터치 / 레벨 = 이번 주 누적 VWAP)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-WEEKLY-VWAP
  규칙: 레벨 W = 그 ISO 주 첫 거래일부터 '전일'까지 정규장 1분봉 대표가((고+저+종)/3)×거래량 누적 / 거래량 누적 (전일 종가까지 확정, 그날 값은 쓰지 않음). 주 첫 거래일은 제외.
        직전 5분봉 종가가 W 위였고 이번 봉 저가 ≤ W×1.002, 종가 > W, 양봉 → 롱. 직전 종가가 W 아래였고 고가 ≥ W×0.998, 종가 < W, 음봉 → 숏. 그날 첫 터치 하나만.
        신호 10:00~14:30(m 30~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: 앵커드 VWAP(Brian Shannon) — 주 시작을 앵커로 쓰는 관행. e022(전일 고저 시점 앵커)와 달리 주간 앵커.
  왜 통할 것 같은가: 주 평균 매수 단가는 한 주 참여자의 손익분기선.
  왜 안 통할 것 같은가: e022(앵커드 VWAP) −0.05R, 주 4일만 해당이라 표본 적음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-WEEKLY-VWAP"
WIN_A, WIN_B = 30, 300
HOLD = 120
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    _, ds = T.daily()
    wk = d.isocalendar()[:2]
    wd = [x for x in ds if x.isocalendar()[:2] == wk and x < d and x in by_day]
    if not wd:
        return out
    pv = v = 0.0
    for x in wd:
        for t, o, h, l, cl, vol in by_day[x]:
            pv += (h + l + cl) / 3 * vol
            v += vol
    if v <= 0:
        return out
    W = pv / v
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
