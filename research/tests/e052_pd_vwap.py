# -*- coding: utf-8 -*-
"""
e052_pd_vwap — 전일 VWAP 첫 터치 (지지·저항: 첫 터치 반등 / 레벨 = 전일 VWAP)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PD-VWAP
  규칙: 레벨 = 전일 정규장 VWAP(전일 1분봉 (고+저+종)/3 × 거래량 가중). 시가가 레벨 위로 +0.5% 이상이면 롱만, 아래로 −0.5% 이하면 숏만.
        그날 처음 5분봉 저가가 레벨 ×1.002 이하로 닿고(숏은 고가가 ×0.998 이상) 종가가 레벨 위(아래)에서 같은 방향 봉으로 마감 → 다음 봉 시가 진입.
        닿았는데 지지로 마감 못 하면 그날 포기. 신호 09:35~14:30(m 5~300), 손절 = 신호 봉 반대 끝 ∓0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: 전일 VWAP 은 데이트레이더가 '어제의 공정가'로 그리는 레벨. 0.5%/0.2% 는 e047 과 같게 고정.
  왜 통할 것 같은가: 어제 가장 많이 거래된 가격대는 되돌림 지지 후보.
  왜 안 통할 것 같은가: e047 처럼 표본이 적을 것.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PD-VWAP"
GAP = 0.005
TOL = 0.002
WIN_A, WIN_B = 5, 300
HOLD = 120
BUF = 0.001


def pd_vwap(by_day, pd_):
    pv = vv = 0.0
    for t, o, h, l, c, v in by_day[pd_]:
        pv += (h + l + c) / 3 * v
        vv += v
    return pv / vv if vv else None


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["prev_d"]:
        return out
    lvl = pd_vwap(by_day, c["prev_d"])
    if not lvl:
        return out
    gap = c["open"] / lvl - 1
    if abs(gap) < GAP:
        return out
    side = 1 if gap > 0 else -1
    for i, b in enumerate(c["b5"]):
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        touched = (b["l"] <= lvl * (1 + TOL)) if side > 0 else (b["h"] >= lvl * (1 - TOL))
        if not touched:
            continue
        if side * (b["c"] - lvl) > 0 and side * (b["c"] - b["o"]) > 0:
            stop = b["l"] * (1 - BUF) if side > 0 else b["h"] * (1 + BUF)
            E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
        break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
