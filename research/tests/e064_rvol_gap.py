# -*- coding: utf-8 -*-
"""
e064_rvol_gap — 상대거래량 갭 종목(Stock in Play) 방식 (지지·저항: 돌파 추종 / 레벨 = 첫 5분봉 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-RVOL-GAP
  규칙: 갭 = 시가/전일 종가 − 1. |갭| ≥ 2% 이고 개장 5분 거래량이 직전 20일 같은 시간 평균의 2배 이상인 날만. 갭업이면 롱만: 이후 5분봉 종가가 첫 5분봉 고가 위로
        마감 → 다음 봉 시가 진입. 갭다운이면 숏만(첫 5분봉 저가 아래 마감). 신호 09:40~11:00(m 10~90), 손절 = 첫 5분봉 반대 끝 ∓0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: Ross Cameron·Warrior Trading 'relative volume gappers' / Zarattini 'stocks in play'. 2%·2배는 대기열 값.
  왜 통할 것 같은가: 갭 + 거래량 폭발 = 그날의 이슈 → 방향 지속.
  왜 안 통할 것 같은가: e041(갭앤고) 표본 19회·−0.02R. 필터가 더 엄격해 표본이 더 적을 것.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-RVOL-GAP"
GAP = 0.02
RV = 2.0
WIN_A, WIN_B = 10, 90
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"] or not c["b5"] or c["b5"][0]["m"] != 0:
        return out
    gap = c["open"] / c["pd"]["c"] - 1
    if abs(gap) < GAP:
        return out
    rv = T.rvol_open(by_day, d, 5, 20)
    if rv is None or rv < RV:
        return out
    side = 1 if gap > 0 else -1
    f = c["b5"][0]
    lvl = f["h"] if side > 0 else f["l"]
    stop = f["l"] * (1 - BUF) if side > 0 else f["h"] * (1 + BUF)
    for i, b in enumerate(c["b5"]):
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if side * (b["c"] - lvl) > 0:
            E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
