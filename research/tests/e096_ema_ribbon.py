# -*- coding: utf-8 -*-
"""
e096_ema_ribbon — 5분봉 EMA 리본(5·8·13·21) 정렬 전환 + VWAP 같은 쪽 (보조지표 / 추세)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-EMA-RIBBON
  규칙: 5분봉(3일 예열) EMA 5·8·13·21. '정렬' = 5>8>13>21 (롱) 또는 5<8<13<21 (숏). 직전 봉은 정렬이 아니었고 이번 봉이 정렬이 되며 종가가 EMA5 같은 쪽,
        종가가 VWAP 같은 쪽 → 다음 봉 시가 진입. 손절 = EMA21 값 ∓0.1%, 익절 2R, 보유 120분. 신호 10:00~14:30, 하루 최대 2회.
  값의 출처: 데이트레이더 'EMA ribbon' 관행(Fibonacci 계열 5·8·13·21). 리본이 부채꼴로 정렬되면 추세 시작.
  왜 통할 것 같은가: 여러 이평이 한꺼번에 정렬 = 단기~중기 방향 합의.
  왜 안 통할 것 같은가: 크로스 계열(e004 EMA9-20·e065 EMA200)이 모두 마이너스. 정렬 시점이 이미 늦어 손절폭이 큼.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-EMA-RIBBON"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def aligned(e5, e8, e13, e21):
    if None in (e5, e8, e13, e21):
        return 0
    if e5 > e8 > e13 > e21:
        return 1
    if e5 < e8 < e13 < e21:
        return -1
    return 0


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    cl = [x["c"] for x in bs]
    e5, e8, e13, e21 = (T.ema(cl, n) for n in (5, 8, 13, 21))
    for j, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or j < 1:
            continue
        k = i0 + j
        a1 = aligned(e5[k], e8[k], e13[k], e21[k])
        a0 = aligned(e5[k - 1], e8[k - 1], e13[k - 1], e21[k - 1])
        vw = c["vw"][j]
        if a1 == 0 or a0 == a1 or vw is None:
            continue
        if a1 == 1 and b["c"] > e5[k] and b["c"] > vw:
            E.enter(out, c, j, 1, stop=e21[k] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif a1 == -1 and b["c"] < e5[k] and b["c"] < vw:
            E.enter(out, c, j, -1, stop=e21[k] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
