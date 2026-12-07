# -*- coding: utf-8 -*-
"""
e105_3soldiers — 적삼병·흑삼병 (3연속 장대 양봉/음봉) 추세 지속 + VWAP 같은 쪽 (캔들 패턴 / 추세 지속)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-3SOLDIERS
  규칙: 5분봉 3개 연속, 각 봉 몸통 ≥ 봉 범위의 60%, 모두 양봉이고 종가가 연속 상승, 각 시가가 직전 봉 몸통 안(≥ 직전 시가) → 적삼병. 마지막 봉 종가 > VWAP 이면 다음 봉 시가 롱.
        흑삼병(대칭)이고 종가 < VWAP 이면 숏. 손절 = 첫 번째 봉 저가(숏은 고가) ∓0.1%(4% 넘으면 패스), 익절 2R, 보유 120분, 신호 10:00~14:30, 하루 최대 2회.
  값의 출처: Steve Nison 'Japanese Candlestick Charting Techniques' — 삼병은 추세 지속(소진 형태 아님 조건: 몸통 큼).
  왜 통할 것 같은가: 연속 장대봉은 한 방향 주문이 꾸준히 들어오는 흔적.
  왜 안 통할 것 같은가: 신호가 이미 3봉 진행한 뒤라 손절폭이 크고 R 이 작다. e033 거래량 스파이크·e059 CLV 지속 마이너스.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-3SOLDIERS"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def big(b, side):
    rng = b["h"] - b["l"]
    return rng > 0 and abs(b["c"] - b["o"]) >= 0.6 * rng and (b["c"] - b["o"]) * side > 0


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < 2:
            continue
        a, m, z = b5[i - 2], b5[i - 1], b
        vw = c["vw"][i]
        if vw is None:
            continue
        if all(big(x, 1) for x in (a, m, z)) and m["c"] > a["c"] and z["c"] > m["c"] \
                and m["o"] >= a["o"] and z["o"] >= m["o"] and z["c"] > vw:
            E.enter(out, c, i, 1, stop=a["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif all(big(x, -1) for x in (a, m, z)) and m["c"] < a["c"] and z["c"] < m["c"] \
                and m["o"] <= a["o"] and z["o"] <= m["o"] and z["c"] < vw:
            E.enter(out, c, i, -1, stop=a["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
