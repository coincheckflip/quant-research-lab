# -*- coding: utf-8 -*-
"""
e097_td9 — 드마크 TD 셋업 9 (5분봉 9연속 종가 < 4봉 전 종가) 반전 (보조지표 / 소진 신호)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-TD9
  규칙: 5분봉(3일 예열). 매수 셋업 = 연속 9봉이 각각 '4봉 전 종가보다 낮게' 마감. 9번째 봉 저가가 6번째 또는 7번째 봉 저가 이하(완성도 조건)일 때 → 다음 봉 시가 롱.
        매도 셋업은 대칭(높게 마감, 고가 ≥ 6·7번째 봉 고가) → 숏. 손절 = 9개 봉의 극값 ∓0.1%, 익절 2R, 보유 120분. 신호 10:00~14:30, 하루 최대 2회.
  값의 출처: Tom DeMark 'Sequential' TD Setup 9 (미국 트레이더 광범위, 값 9·4 고정).
  왜 통할 것 같은가: 4봉 전보다 계속 낮은 종가가 9번이면 단기 소진으로 되돌림이 나온다는 논리.
  왜 안 통할 것 같은가: 소진이 아니라 추세일 수 있음(SOXL 레버리지). 반전 계열(e062 클라이맥스·e061)이 마이너스. 손절폭이 9봉 극값이라 큼.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-TD9"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    n = len(bs)
    buy = [0] * n
    sell = [0] * n
    for k in range(4, n):
        buy[k] = buy[k - 1] + 1 if bs[k]["c"] < bs[k - 4]["c"] else 0
        sell[k] = sell[k - 1] + 1 if bs[k]["c"] > bs[k - 4]["c"] else 0
    for j, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        k = i0 + j
        if buy[k] == 9:
            w = bs[k - 8:k + 1]
            if b["l"] <= min(w[5]["l"], w[6]["l"]):
                E.enter(out, c, j, 1, stop=min(x["l"] for x in w) * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif sell[k] == 9:
            w = bs[k - 8:k + 1]
            if b["h"] >= max(w[5]["h"], w[6]["h"]):
                E.enter(out, c, j, -1, stop=max(x["h"] for x in w) * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
