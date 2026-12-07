# -*- coding: utf-8 -*-
"""
e005_pdhl_retest — 전일 고가/저가 돌파 후 되돌림 확인 (지지·저항: 돌파 후 되돌림 / 레벨 = 전일 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PDHL-RETEST
  규칙: 5분봉 종가가 전일 고가(PDH) 위로 마감하면 '돌파' 상태. 이후 어느 봉 j 의 저가가 PDH ±0.3% 안으로 되돌아오고
        (PDH×0.997 ≤ 저가 ≤ PDH×1.003) 종가 > PDH 이며 양봉이면 롱. 돌파 뒤 5분봉 종가가 PDH 아래로 내려가면 돌파 상태 해제.
        PDL 은 대칭(종가가 PDL 아래 → 이후 고가가 PDL ±0.3% 안 + 종가 < PDL + 음봉 → 숏).
        신호 봉 시작 10:00~14:30, 진입 = 다음 봉 시가. 손절 = 되돌림 봉 저가(고가) ∓0.1%, 익절 2R, 보유 120분. 하루 최대 2회.
  값의 출처: '돌파 후 되돌림(break & retest)' 의 표준형. 0.3% 는 대기열 값.
  왜 통할 것 같은가: 저항이 지지로 바뀌는 자리에서 사는 것이라 가짜 돌파를 한 번 걸러 냄.
  왜 안 통할 것 같은가: 신호가 드묾(전일 고가를 넘는 날 + 되돌림 + 양봉). 레버리지 ETF 는 ±0.3% 가 몇 분 안에 지나가는 폭.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PDHL-RETEST"
TOL = 0.003
WIN_A, WIN_B = 30, 300
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    pdh, pdl = c["pd"]["h"], c["pd"]["l"]
    broke = {1: False, -1: False}
    for i, b in enumerate(c["b5"]):
        if len(out) >= 2:
            break
        # 되돌림 확인(이 봉이 돌파 봉이 아닌 경우만: 돌파 상태는 이전 봉까지의 값)
        sig = 0
        if broke[1] and WIN_A <= b["m"] <= WIN_B and pdh * (1 - TOL) <= b["l"] <= pdh * (1 + TOL) \
                and b["c"] > pdh and b["c"] > b["o"]:
            sig = 1
        elif broke[-1] and WIN_A <= b["m"] <= WIN_B and pdl * (1 - TOL) <= b["h"] <= pdl * (1 + TOL) \
                and b["c"] < pdl and b["c"] < b["o"]:
            sig = -1
        # 돌파 상태 갱신 (이 봉 종가까지)
        if b["c"] > pdh:
            broke[1] = True
        elif b["c"] < pdh:
            broke[1] = False
        if b["c"] < pdl:
            broke[-1] = True
        elif b["c"] > pdl:
            broke[-1] = False
        if not sig:
            continue
        stop = b["l"] * (1 - BUF) if sig > 0 else b["h"] * (1 + BUF)
        E.enter(out, c, i, sig, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
