# -*- coding: utf-8 -*-
"""
e081_open_level — 당일 시가선 복귀 첫 터치 반응 (지지·저항: 첫 터치 반등 / 레벨 = 그날 시가)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-OPEN-LEVEL
  규칙: 레벨 O = 그날 정규장 시가. 5분봉 종가가 O 에서 +0.7% 이상 벗어난 적이 있으면 '위로 떠났음', −0.7% 이하면 '아래로 떠났음'(신호 봉 이전 완성 봉 기준).
        위로 떠난 뒤: 5분봉 저가 ≤ O×1.002 이고 종가 > O + 양봉 → 롱(시가선 지지). 아래로 떠난 뒤: 고가 ≥ O×0.998 이고 종가 < O + 음봉 → 숏(시가선 저항).
        신호 10:00~14:30(m 30~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 데이트레이더가 '오픈 프라이스 선'을 지지·저항으로 쓰는 관행(오늘의 매수/매도 우위 경계). 0.7% 는 결과 보기 전 고정(정규장 5분 변동의 대략 2배 수준 가정).
  왜 통할 것 같은가: 시가는 그날 누구에게나 보이는 기준가이고 손익분기선.
  왜 안 통할 것 같은가: 기준선이 하루 종일 유효한지 불분명, 시가 근처 반복 횡보에서 손절 잦음. e060(오픈 드라이브) 0.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-OPEN-LEVEL"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
AWAY = 0.007
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    O = c["open"]
    up = dn = False
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if WIN_A <= b["m"] <= WIN_B:
            if up and not dn and b["l"] <= O * (1 + TOL) and b["c"] > O and b["c"] > b["o"]:
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            elif dn and not up and b["h"] >= O * (1 - TOL) and b["c"] < O and b["c"] < b["o"]:
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        # 이 봉이 끝난 뒤의 '떠남' 상태 (다음 봉 판단용)
        if b["c"] >= O * (1 + AWAY):
            up, dn = True, False
        elif b["c"] <= O * (1 - AWAY):
            dn, up = True, False
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
