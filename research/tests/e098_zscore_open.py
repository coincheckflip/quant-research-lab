# -*- coding: utf-8 -*-
"""
e098_zscore_open — 시가 대비 수익률 z-점수(과거 20일 같은 시각 분포) ±2 과열 역추세 (보조지표 / 통계적 과열)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ZSCORE-OPEN
  규칙: 5분봉 i 가 끝난 시점의 '시가 대비 수익률' r = 종가/그날 시가 − 1. 같은 i 의 직전 20거래일 r 의 표준편차 s (평균 0 가정, 과거 값만).
        z = r/s. 그날 처음 z ≥ +2 이고 음봉 마감 → 숏, 처음 z ≤ −2 이고 양봉 마감 → 롱. 손절 = 신호 봉 극값 ∓0.1%, 익절 2R, 보유 120분.
        신호 10:00~14:00(m 30~270), 하루 1회.
  값의 출처: 볼린저·z-score 평균회귀의 일반 관행(±2σ). 분포는 직전 20일(문턱을 전체 기간으로 정하지 않음).
  왜 통할 것 같은가: 시간대별로 정규화한 과열은 변동성 레짐과 무관하게 '평소보다 비정상' 만 잡아낸다.
  왜 안 통할 것 같은가: SOXL 은 이벤트일에 하루 종일 한쪽으로 간다. 평균회귀 계열(e028·e094)이 모두 마이너스.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ZSCORE-OPEN"
WIN_A, WIN_B = 30, 270
HOLD = 120
BUF = 0.001
N = 20
Z = 2.0
_cache = {}


def rets(by_day, dd):
    if dd not in _cache:
        bb = T.bars(by_day[dd], dd, 5)
        o = by_day[dd][0][1]
        _cache[dd] = {b["m"]: b["c"] / o - 1 for b in bb}
    return _cache[dd]


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    days_all = sorted(by_day)
    k = days_all.index(d)
    if k < N:
        return out
    past = [rets(by_day, dd) for dd in days_all[k - N:k]]
    o = c["open"]
    for i, b in enumerate(c["b5"]):
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        xs = [p[b["m"]] for p in past if b["m"] in p]
        if len(xs) < 15:
            continue
        s = math.sqrt(sum(x * x for x in xs) / len(xs))
        if s <= 0:
            continue
        z = (b["c"] / o - 1) / s
        if z >= Z and b["c"] < b["o"]:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
        if z <= -Z and b["c"] > b["o"]:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
