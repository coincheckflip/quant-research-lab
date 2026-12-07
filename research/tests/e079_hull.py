# -*- coding: utf-8 -*-
"""
e079_hull — 헐 이동평균(21) 방향 전환 + VWAP 같은 쪽 (보조지표: Alan Hull HMA)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-HULL
  규칙: 5분봉 HMA(21) = WMA( 2×WMA(종가, 10) − WMA(종가, 21), 4 ) (직전 3일 봉으로 예열). HMA 가 하락/횡보 → 상승으로 바뀌는 봉(h[j] > h[j-1] 이고 h[j-1] ≤ h[j-2]) 에서 종가 > VWAP → 롱.
        반대(상승 → 하락 전환, 종가 < VWAP) → 숏. 다음 봉 시가 진입, 10:00~15:00(m 30~330), 손절 = 최근 5봉 극값, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Hull 표준 기간 21(√21≈4).
  왜 통할 것 같은가: 지연이 적은 이동평균이라 방향 전환을 빨리 잡음.
  왜 안 통할 것 같은가: 지연을 줄인 만큼 잡음 신호가 늘어 e003·e020 처럼 손절 반복.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-HULL"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2


def wma(x, n):
    out = [None] * len(x)
    den = n * (n + 1) / 2
    for i in range(len(x)):
        w = x[max(0, i - n + 1):i + 1]
        if i >= n - 1 and None not in w:
            out[i] = sum((k + 1) * v for k, v in enumerate(w)) / den
    return out


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    cl = [x["c"] for x in bs]
    w1, w2 = wma(cl, 10), wma(cl, 21)
    diff = [(2 * a - b) if a is not None and b is not None else None for a, b in zip(w1, w2)]
    h = wma(diff, 4)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < 3 or None in (h[j], h[j - 1], h[j - 2]):
            continue
        vw = c["vw"][i]
        if h[j] > h[j - 1] and h[j - 1] <= h[j - 2] and b["c"] > vw:
            side, stop = 1, min(x["l"] for x in bs[j - 4:j + 1])
        elif h[j] < h[j - 1] and h[j - 1] >= h[j - 2] and b["c"] < vw:
            side, stop = -1, max(x["h"] for x in bs[j - 4:j + 1])
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
