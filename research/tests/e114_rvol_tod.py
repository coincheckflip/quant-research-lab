# -*- coding: utf-8 -*-
"""
e114_rvol_tod — 시간대 보정 상대거래량(같은 시각 20일 평균의 3배) 장대봉 추종 (보조지표: 거래량 / 시간대 정규화)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-RVOL-TOD
  규칙: 5분봉 i 의 거래량이 직전 20거래일 '같은 시각(m)' 5분봉 거래량 평균의 3배 이상, 몸통 ≥ 봉 범위의 60% → 몸통 방향(양봉 롱 / 음봉 숏)으로 다음 봉 시가 진입.
        손절 = 신호 봉 반대 끝 ∓0.1%(4% 넘으면 패스), 익절 2R, 보유 120분, 신호 10:00~14:30, 하루 최대 2회.
  값의 출처: 'Relative Volume (RVOL)' — 데이트레이더가 가장 많이 보는 거래량 지표(Ross Cameron·Warrior Trading). 같은 시각 대비로 정규화(개장 직후 거래량이 항상 큰 효과 제거). e033 은 직전 20봉 평균 기준이었음.
  왜 통할 것 같은가: 평소 그 시간보다 3배 거래는 새 정보·기관 참여 신호이고 방향이 있는 봉이면 지속.
  왜 안 통할 것 같은가: e033·e059 거래량·CLV 지속 마이너스. 거래량 급증 봉은 이미 손절폭이 큰 봉.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-RVOL-TOD"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001
N = 20
MULT = 3.0
_cache = {}


def vols(by_day, dd):
    if dd not in _cache:
        _cache[dd] = {b["m"]: b["v"] for b in T.bars(by_day[dd], dd, 5)}
    return _cache[dd]


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    days_all = sorted(by_day)
    k = days_all.index(d)
    if k < N:
        return out
    past = [vols(by_day, dd) for dd in days_all[k - N:k]]
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        xs = [p[b["m"]] for p in past if b["m"] in p]
        if len(xs) < 15:
            continue
        avg = sum(xs) / len(xs)
        rng = b["h"] - b["l"]
        if avg <= 0 or rng <= 0 or b["v"] < MULT * avg or abs(b["c"] - b["o"]) < 0.6 * rng:
            continue
        if b["c"] > b["o"]:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        else:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
