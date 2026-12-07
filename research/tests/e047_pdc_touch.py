# -*- coding: utf-8 -*-
"""
e047_pdc_touch — 전일 종가 첫 터치 지지/저항 (지지·저항: 첫 터치 반등 / 레벨 = 전일 종가)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PDC-TOUCH
  규칙: 시가가 전일 종가(PDC) 위로 +0.5% 이상 갭업이면 롱만: PDC 가 지지. 그날 처음으로 5분봉 저가가 PDC ×1.002 이하로 내려와 닿고
        종가가 PDC 위에서 양봉 마감 → 롱. 시가가 PDC 아래 −0.5% 이하 갭다운이면 숏만: 고가가 PDC ×0.998 이상으로 올라와 닿고 종가가 PDC 아래 음봉 → 숏.
        (닿은 뒤 PDC 를 반대로 마감하면 그 날은 그 레벨 포기.) 신호 09:35~14:30(m 5~300), 다음 봉 시가 진입, 손절 = 신호 봉 반대 끝 ∓0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: 'Previous close = 갭 메우기 자석/지지' 트레이더 관행. 0.5% 갭, 0.2% 터치폭은 시험 전 고정.
  왜 통할 것 같은가: 갭이 메워지다 멈추는 첫 지점은 가장 많이 보는 레벨.
  왜 안 통할 것 같은가: 갭 메움이 완성되면 반등이 아니라 하락 지속 (e013 갭 메우기는 반대 방향으로 표본 14회).
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PDC-TOUCH"
GAP = 0.005
TOL = 0.002
WIN_A, WIN_B = 5, 300
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    pdc = c["pd"]["c"]
    gap = c["open"] / pdc - 1
    if abs(gap) < GAP:
        return out
    side = 1 if gap > 0 else -1
    for i, b in enumerate(c["b5"]):
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        touched = (b["l"] <= pdc * (1 + TOL)) if side > 0 else (b["h"] >= pdc * (1 - TOL))
        if not touched:
            continue
        # 처음 닿은 봉: 지지로 마감했으면 진입, 아니면 포기
        ok = side * (b["c"] - pdc) > 0 and side * (b["c"] - b["o"]) > 0
        if ok:
            stop = b["l"] * (1 - BUF) if side > 0 else b["h"] * (1 + BUF)
            E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
        break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
