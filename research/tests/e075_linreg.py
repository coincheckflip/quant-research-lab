# -*- coding: utf-8 -*-
"""
e075_linreg — 선형회귀 채널(50봉, ±2σ) 추세 속 하단/상단 터치 반등 (보조지표: Raff Regression Channel)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-LINREG
  규칙: 5분봉 종가 최근 50봉(직전 3일 봉으로 예열)의 최소제곱 직선, 끝점 값 ± 2×잔차 표준편차 = 채널. 기울기 > 0(상승 채널) 이고 봉 저가 ≤ 채널 하단 + 종가 > 하단 + 양봉 → 롱.
        기울기 < 0 이고 봉 고가 ≥ 상단 + 종가 < 상단 + 음봉 → 숏. 다음 봉 시가 진입, 10:00~15:00(m 30~330), 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Gilbert Raff 회귀 채널 관행(±2σ), 50봉은 흔한 기본값.
  왜 통할 것 같은가: 추세 채널 하단은 '동적 지지' — 추세 속 눌림 매수.
  왜 안 통할 것 같은가: e028(VWAP 1σ)·e065(EMA200) 동적 레벨 반응이 모두 마이너스. 채널은 매 봉 이동.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-LINREG"
N = 50
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def linreg(ys):
    n = len(ys)
    xm, ym = (n - 1) / 2, sum(ys) / n
    sxx = sum((i - xm) ** 2 for i in range(n))
    slope = sum((i - xm) * (y - ym) for i, y in enumerate(ys)) / sxx
    icpt = ym - slope * xm
    res = [y - (icpt + slope * i) for i, y in enumerate(ys)]
    sd = (sum(r * r for r in res) / n) ** 0.5
    return slope, icpt + slope * (n - 1), sd


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < N:
            continue
        slope, end, sd = linreg([x["c"] for x in bs[j - N + 1:j + 1]])
        lo, hi = end - 2 * sd, end + 2 * sd
        if slope > 0 and b["l"] <= lo and b["c"] > lo and b["c"] > b["o"]:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif slope < 0 and b["h"] >= hi and b["c"] < hi and b["c"] < b["o"]:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
