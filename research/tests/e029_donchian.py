# -*- coding: utf-8 -*-
"""
e029_donchian — 도치안 20봉 돌파 (터틀 시스템 1 의 장중판) (보조지표: 채널 돌파 추세추종)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-DONCHIAN
  규칙: 5분봉 종가가 '그날 직전 20개 5분봉의 최고 고가'를 넘으면 롱 (직전 20개 최저 저가 아래면 숏). 그날 봉만 사용(최소 20개 → 신호 봉 시작 11:10~15:00, m 100~330).
        손절 = 2N (N = 5분봉 ATR(20) 단순 평균, 진입가 ∓ 2N, 터틀 규칙), 청산 = 5분봉 종가가 직전 10개 5분봉의 반대 극값(롱: 최저 저가 / 숏: 최고 고가)을 돌파하면
        그 봉 종가 청산(지표 청산), 최대 보유 120분. 진입 = 다음 봉 시가. 하루 최대 2회.
  값의 출처: Richard Dennis / Curtis Faith 터틀 시스템 1 (진입 20일 돌파, 청산 10일 반대 돌파, 손절 2N) — 일 → 5분봉으로 단위만 바꿈.
  왜 통할 것 같은가: 고전 추세추종, 손익비가 큰 추세 한두 번이 전체를 만든다는 설계.
  왜 안 통할 것 같은가: 장중 20봉(100분) 돌파는 노이즈가 많아 승률 30~40% — 손익비가 이를 못 메우면 비용만.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-DONCHIAN"
N_IN, N_OUT = 20, 10
WIN_A, WIN_B = 100, 330
HOLD = 120
MAX_PER_DAY = 2
ONE = timedelta(minutes=1)


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    b5 = c["b5"]
    atr = T.atr(b5, 20)
    n = len(b5)
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if i < N_IN or not (WIN_A <= b["m"] <= WIN_B) or atr[i] is None:
            continue
        hh = max(x["h"] for x in b5[i - N_IN:i])
        ll = min(x["l"] for x in b5[i - N_IN:i])
        side = 1 if b["c"] > hh else (-1 if b["c"] < ll else 0)
        if not side:
            continue
        e = E.next_open(c, i)
        if e is None:
            continue
        stop = e - side * 2 * atr[i]
        ends = set()
        for k in range(i + 1, n):
            w = b5[max(0, k - N_OUT):k]
            if not w:
                continue
            if side > 0 and b5[k]["c"] < min(x["l"] for x in w):
                ends.add(T.t_utc(d, b5[k]["m"] + 5))
            elif side < 0 and b5[k]["c"] > max(x["h"] for x in w):
                ends.add(T.t_utc(d, b5[k]["m"] + 5))
        E.enter(out, c, i, side, stop=stop, hold=HOLD, tag=FAMILY,
                exit_fn=lambda k, x, ends=ends: (x[0] + ONE) in ends)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
