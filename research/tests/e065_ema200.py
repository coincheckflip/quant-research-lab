# -*- coding: utf-8 -*-
"""
e065_ema200 — 5분봉 200 EMA 지지/저항 첫 반응 (지지·저항: 동적 레벨 반등/거부 / 레벨 = 5분 200 EMA)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-EMA200
  규칙: 5분봉 EMA(200)(직전 5일 봉으로 예열). 봉 i 의 고가가 EMA200 의 0.1% 안까지 올라왔거나 넘었는데(고가 ≥ EMA×0.999) 종가는 EMA 아래이고 직전 봉 종가도 EMA 아래, 음봉 → 숏(저항 거부).
        봉 i 의 저가가 EMA×1.001 이하로 내려왔는데 종가는 EMA 위이고 직전 봉 종가도 EMA 위, 양봉 → 롱(지지 반등). 다음 봉 시가 진입,
        신호 10:00~15:00(m 30~330), 손절 = 신호 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 미국 데이트레이더가 가장 많이 그리는 이동평균 지지·저항(200 EMA). 0.1% 터치폭은 시험 전 고정.
  왜 통할 것 같은가: 많은 사람이 보는 레벨은 반응이 모임.
  왜 안 통할 것 같은가: 5분 200 EMA 는 약 3일 평균 — 가격이 멀리 있는 날이 대부분이라 표본이 적고, SOXL 변동성에 묻힘.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-EMA200"
TOUCH = 0.001
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=5)
    e = T.ema([x["c"] for x in bs], 200)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < 1 or e[j] is None:
            continue
        pc = bs[j - 1]["c"]
        if b["h"] >= e[j] * (1 - TOUCH) and b["c"] < e[j] and pc < e[j] and b["c"] < b["o"]:
            side, stop = -1, b["h"] * (1 + BUF)
        elif b["l"] <= e[j] * (1 + TOUCH) and b["c"] > e[j] and pc > e[j] and b["c"] > b["o"]:
            side, stop = 1, b["l"] * (1 - BUF)
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
