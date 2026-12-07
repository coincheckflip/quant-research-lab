# -*- coding: utf-8 -*-
"""
e041_pm_gapgo — 프리마켓 고가/저가 돌파 갭 앤 고 (지지·저항: 돌파 추종 / 레벨 = 프리마켓 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PM-GAPGO
  규칙: 시가가 전일 종가 대비 +2% 이상(갭업)이면 롱만, −2% 이하(갭다운)이면 숏만. 5분봉 종가가 프리마켓 고가(갭업)/저가(갭다운)를 넘어 마감하고
        그 봉 거래량 ≥ 직전 최대 6봉(그날) 평균 ×1.5 → 다음 봉 시가 진입. 신호 09:35~11:00(m 5~90), 손절 = 돌파 봉 반대 끝 ∓0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: Ross Cameron·Warrior Trading 류 'gap & go' 교과서 값 (갭 2%, 거래량 1.5배는 대기열 값).
  왜 통할 것 같은가: 갭 방향 + 프리마켓 저항 돌파 + 거래량 확인.
  왜 안 통할 것 같은가: 신호가 드물어 매매 수 75 미달 가능, 갭 후 되돌림 많음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PM-GAPGO"
GAP = 0.02
VOLX = 1.5
WIN_A, WIN_B = 5, 90
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"] or not c["pm"]:
        return out
    gap = c["open"] / c["pd"]["c"] - 1
    if abs(gap) < GAP:
        return out
    side = 1 if gap > 0 else -1
    lvl = c["pm"]["h"] if side > 0 else c["pm"]["l"]
    b5 = c["b5"]
    for i, b in enumerate(b5):
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        if side * (b["c"] - lvl) <= 0:
            continue
        prev = b5[max(0, i - 6):i]
        if b["v"] < VOLX * sum(x["v"] for x in prev) / len(prev):
            continue
        stop = b["l"] * (1 - BUF) if side > 0 else b["h"] * (1 + BUF)
        if E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY):
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
