# -*- coding: utf-8 -*-
"""
e045_ichimoku — 일목균형표 구름 돌파 (보조지표: Ichimoku 9/26/52)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ICHIMOKU
  규칙: 5분봉. 전환선 = (9봉 고+저)/2, 기준선 = (26봉 고+저)/2, 선행스팬 A = (전환+기준)/2 를 26봉 뒤에 표시, B = 52봉 중간값을 26봉 뒤에 표시
        (= 지금 구름은 26봉 전에 계산된 값 → 미래 정보 없음). 종가가 구름 위로 처음 올라서고(직전 종가는 구름 위가 아님) 전환선 > 기준선 → 롱,
        종가가 구름 아래로 내려서고 전환선 < 기준선 → 숏. 다음 봉 시가 진입. 신호 10:00~15:00(m 30~330, 직전 3일 봉으로 예열),
        손절 = 구름 반대편 가장자리(롱은 구름 아래 끝) ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Hosoda 표준 9·26·52. 손절 = 구름 반대편은 표준 해석.
  왜 통할 것 같은가: 구름 = 다층 지지·저항 + 추세 필터.
  왜 안 통할 것 같은가: 구름 두께에 따라 손절이 넓어 시간 청산 위주, 5분봉에선 휩쏘.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ICHIMOKU"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def mid(bs, j, n):
    w = bs[j - n + 1:j + 1]
    return (max(x["h"] for x in w) + min(x["l"] for x in w)) / 2


def cloud(bs, j):
    """봉 j 시점의 구름 (top, bottom): 26봉 전에 계산된 선행스팬. 계산 못 하면 None"""
    k = j - 26
    if k < 51:
        return None
    a = (mid(bs, k, 9) + mid(bs, k, 26)) / 2
    b = mid(bs, k, 52)
    return max(a, b), min(a, b)


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < 80:
            continue
        cl, cl0 = cloud(bs, j), cloud(bs, j - 1)
        if cl is None or cl0 is None:
            continue
        ten, kij = mid(bs, j, 9), mid(bs, j, 26)
        if b["c"] > cl[0] and bs[j - 1]["c"] <= cl0[0] and ten > kij:
            side, stop = 1, cl[1] * (1 - BUF)
        elif b["c"] < cl[1] and bs[j - 1]["c"] >= cl0[1] and ten < kij:
            side, stop = -1, cl[0] * (1 + BUF)
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
