# -*- coding: utf-8 -*-
"""
e073_aroon — 아룬(25) 강한 추세 진입 (보조지표: Tushar Chande Aroon)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-AROON
  규칙: 5분봉 Aroon Up = 100×(25 − 최근 25봉 안 최고가 이후 지난 봉 수)/25, Aroon Down 은 최저가 기준 (직전 3일 봉으로 예열).
        Up > 70 이고 Down < 30 이 '새로' 성립(직전 봉은 아님) → 롱, Down > 70 이고 Up < 30 새로 성립 → 숏.
        다음 봉 시가 진입, 10:00~15:00(m 30~330), 손절 = 최근 10봉 극값, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Chande 표준 25 기간, 70/30 은 교과서 강한 추세 기준.
  왜 통할 것 같은가: 새 고점이 최근에 나왔음을 직접 재는 추세 지표(신고가 추종).
  왜 안 통할 것 같은가: e032(HOD 돌파)·e029(도치안) −0.2~−0.02R. 신고가 추종은 SOXL 5분에서 되돌림이 큼.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-AROON"
N = 25
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2


def aroon(bs):
    up, dn = [None] * len(bs), [None] * len(bs)
    for j in range(N, len(bs)):
        w = bs[j - N:j + 1]
        hi = max(range(N + 1), key=lambda k: (w[k]["h"], k))
        lo = max(range(N + 1), key=lambda k: (-w[k]["l"], k))
        up[j] = 100 * hi / N
        dn[j] = 100 * lo / N
    return up, dn


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    up, dn = aroon(bs)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < N + 1 or up[j - 1] is None:
            continue
        bull = up[j] > 70 and dn[j] < 30
        bull0 = up[j - 1] > 70 and dn[j - 1] < 30
        bear = dn[j] > 70 and up[j] < 30
        bear0 = dn[j - 1] > 70 and up[j - 1] < 30
        if bull and not bull0:
            side, stop = 1, min(x["l"] for x in bs[j - 9:j + 1])
        elif bear and not bear0:
            side, stop = -1, max(x["h"] for x in bs[j - 9:j + 1])
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
