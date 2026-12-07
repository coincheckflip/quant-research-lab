# -*- coding: utf-8 -*-
"""
e016_poc_bounce — 전일 POC(거래량 최대 가격) 첫 터치 반등 (지지·저항: 첫 터치 반등 / 레벨 = 전일 POC)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-POC-BOUNCE
  규칙: 전일 정규장 1분봉 거래량 프로파일의 POC(lib_ta.volume_profile, 기본 칸 0.2%). 시가가 POC 위이면 롱만, 아래면 숏만.
        그날 처음 POC ±0.3% 구간에 닿은 5분봉(롱: 저가 ≤ POC×1.003 / 숏: 고가 ≥ POC×0.997)이
        롱: 종가 > POC 이고 양봉 / 숏: 종가 < POC 이고 음봉이면 진입(다음 봉 시가). 첫 터치 봉이 이 조건을 못 채우면 그날은 신호 없음.
        손절 = 터치 봉 저가(고가) ∓0.1%, 익절 2R, 보유 120분, 터치 봉 시작 10:00~15:00(m 30~330) 안의 첫 터치만, 하루 1회.
  값의 출처: Market Profile 에서 POC 는 '공정가치' 자석/지지·저항으로 쓰임. ±0.3%·2R 은 대기열 값.
  왜 통할 것 같은가: 전일 가장 많이 거래된 가격은 되돌아올 때 매수·매도가 몰리는 자리.
  왜 안 통할 것 같은가: SOXL 은 ±0.3% 가 몇 분 폭이라 '터치'가 너무 흔하고 반응이 약함. 10:00 전에 소모되는 터치는 버려짐.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-POC-BOUNCE"
TOL = 0.003
WIN_A, WIN_B = 30, 330
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["prev_d"]:
        return out
    vp = T.volume_profile(by_day[c["prev_d"]])
    if not vp:
        return out
    poc = vp["poc"]
    g = 1 if c["open"] > poc else -1
    for i, b in enumerate(c["b5"]):
        touch = b["l"] <= poc * (1 + TOL) if g > 0 else b["h"] >= poc * (1 - TOL)
        if not touch:
            continue
        # 처음 닿은 봉. 창(10:00~15:00) 밖이면 그날은 신호 없음.
        if not (WIN_A <= b["m"] <= WIN_B):
            return out
        if g > 0 and b["c"] > poc and b["c"] > b["o"]:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif g < 0 and b["c"] < poc and b["c"] < b["o"]:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        return out
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
