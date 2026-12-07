# -*- coding: utf-8 -*-
"""
e093_engulf_level — 전일 고·저·종가 레벨에서 인걸핑 캔들 반전 (지지·저항: 첫 터치 반등/거부 + 캔들 패턴 / 레벨 = PDH·PDL·PDC)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ENGULF-LEVEL
  규칙: 레벨 = 전일 고가·저가·종가. 5분봉에서 강세 인걸핑(직전 봉 음봉, 이번 봉 양봉이며 시가 ≤ 직전 종가, 종가 ≥ 직전 시가) 이고
        두 봉의 최저가가 어떤 레벨 ±0.3% 안 → 롱. 약세 인걸핑(대칭)이고 두 봉 최고가가 레벨 ±0.3% 안 → 숏.
        신호 10:00~14:30, 다음 봉 시가 진입, 손절 = 두 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Nison 캔들차트 — 인걸핑은 지지·저항에서 나올 때만 의미 있다는 교과서 조건.
  왜 통할 것 같은가: 레벨에서 나온 반전 캔들은 '레벨 + 확인' 이중 조건이라 단순 터치보다 가짜 신호가 적을 것.
  왜 안 통할 것 같은가: 5분봉 인걸핑은 흔하고 SOXL 변동에서 노이즈. 레벨 첫 터치 계열이 전부 0 이하.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ENGULF-LEVEL"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.003
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    pd_ = c["pd"]
    if not pd_:
        return out
    lv = [pd_["h"], pd_["l"], pd_["c"]]
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        a = c["b5"][i - 1]
        lo, hi = min(a["l"], b["l"]), max(a["h"], b["h"])
        if a["c"] < a["o"] and b["c"] > b["o"] and b["o"] <= a["c"] and b["c"] >= a["o"]:
            if any(abs(lo - L) <= L * TOL for L in lv):
                E.enter(out, c, i, 1, stop=lo * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif a["c"] > a["o"] and b["c"] < b["o"] and b["o"] >= a["c"] and b["c"] <= a["o"]:
            if any(abs(hi - L) <= L * TOL for L in lv):
                E.enter(out, c, i, -1, stop=hi * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
