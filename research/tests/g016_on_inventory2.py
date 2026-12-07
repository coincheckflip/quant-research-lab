# -*- coding: utf-8 -*-
"""
g016_on_inventory2 — g008 의 2번째: 눌림 신호 시간을 '첫 15분' 에서 '개장 후 11:00 까지 전체' 로

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ON-INVENTORY   (2번째)
  바꾼 것 하나: 신호 5분봉 시작 m 이 {5, 10} → 5~85(11:00 까지). 나머지(인벤토리 정의·VAH/VAL 조건·②식 눌림·손절 = 눌림 봉 극값·11:00 청산·하루 1회)는 g008 과 같다.
  이유: g008(평균 +0.05R > 0, 126회) 이 대기열 문장 '첫 15분 안 VWAP 눌림 … 11:00 까지만' 을 '신호 = 첫 15분' 으로 읽었다. 문장의 다른 해석('11:00 까지 신호를 받는다')을 시험 —
        출처 설명이 '우위는 11시면 대부분 사라진다' 이므로 두 해석 모두 출처와 맞는다. 결과를 보고 값을 고른 것이 아니라 해석 모호성의 나머지 한 쪽.
  값의 출처·왜 통할/안 통할: g008 과 같음. 신호 창이 넓어져 매매 수가 늘고 눌림 이전의 연장이 길어져(오래 오른 뒤의 눌림) 반전 위험도 커진다.
  사후 착시 위험: 중간 (g008 결과 — 앞 +14.7R 뒤 −7.8R, 상위 3일 의존 — 를 본 뒤의 시험).
  같은 계열 몇 번째: 2번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402
from g008_on_inventory import pm_vwap  # noqa: E402

FAMILY = "G-ON-INVENTORY"
TOUCH = 0.003
SIG_A, SIG_B = 5, 85
EXIT_M = 90


def day_trades(by_day, d):
    pm = T.premarket(d)
    pd_ = T.prev_ohlc(d)
    prev = T.prev_days(d, 1)
    if pm is None or pm["n"] < 30 or pd_ is None or not prev:
        return []
    pvw = pm_vwap(d)
    vp = T.volume_profile(by_day[prev[0]])
    if pvw is None or vp is None:
        return []
    b1 = by_day[d]
    op = b1[0][1]
    P, C = pm["last"], pd_["c"]
    if P > pvw and P > C and op > vp["vah"]:
        side = 1
    elif P < pvw and P < C and op < vp["val"]:
        side = -1
    else:
        return []
    b5 = T.bars(b1, d, 5)
    vw, _ = T.vwap_bands(b5)
    for i in range(len(b5) - 1):
        b = b5[i]
        if not (SIG_A <= b["m"] <= SIG_B) or vw[i] is None:
            continue
        if side > 0:
            ok = b["l"] <= vw[i] * (1 + TOUCH) and b["c"] > vw[i] and b["c"] > b["o"]
            stop = b["l"]
        else:
            ok = b["h"] >= vw[i] * (1 - TOUCH) and b["c"] < vw[i] and b["c"] < b["o"]
            stop = b["h"]
        if not ok:
            continue
        m_in = b["m"] + 5
        t = T.trade(b1, d, m_in, side, stop=stop, hold=EXIT_M - m_in, tag=FAMILY)
        return [t] if t else []
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
