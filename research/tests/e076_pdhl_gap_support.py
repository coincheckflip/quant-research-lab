# -*- coding: utf-8 -*-
"""
e076_pdhl_gap_support — 전일 고가/저가 '갭 돌파' 뒤 첫 되돌림 지지·저항 전환 (지지·저항: 돌파 후 되돌림 / 레벨 = PDH·PDL, 갭으로 넘은 경우만)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PDHL-GAPRETEST
  규칙: 시가 > 전일 고가(PDH) 로 열린 날: 5분봉 저가 ≤ PDH×1.002 이고 종가 > PDH + 양봉(첫 터치 한 번) → 롱. 시가 < 전일 저가(PDL) 로 열린 날: 고가 ≥ PDL×0.998 이고 종가 < PDL + 음봉 → 숏.
        신호 09:35~14:30(m 5~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 1회.
  값의 출처: '갭이 전일 고가를 넘으면 그 가격이 지지로 바뀐다'는 역할 전환(role reversal) 관행. 0.2%·0.1% 는 e005 와 동일.
  왜 통할 것 같은가: 갭 돌파 뒤 레벨로 돌아오면 밀린 매수 대기와 이전 저항 매도자 손절이 만나는 자리.
  왜 안 통할 것 같은가: 갭 날은 표본이 적고(갭 ±>전일 고저는 드묾), 갭 메우기(e013)가 되레 잘 맞는 날도 많음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PDHL-GAPRETEST"
WIN_A, WIN_B = 5, 300
HOLD = 120
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    pdv = c["pd"]
    if not pdv:
        return out
    o = c["open"]
    if o > pdv["h"]:
        side, L = 1, pdv["h"]
    elif o < pdv["l"]:
        side, L = -1, pdv["l"]
    else:
        return out
    for i, b in enumerate(c["b5"]):
        if out or not (WIN_A <= b["m"] <= WIN_B):
            continue
        if side > 0 and b["l"] <= L * (1 + TOL) and b["c"] > L and b["c"] > b["o"]:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
        if side < 0 and b["h"] >= L * (1 - TOL) and b["c"] < L and b["c"] < b["o"]:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
