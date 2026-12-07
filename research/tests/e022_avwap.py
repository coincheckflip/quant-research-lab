# -*- coding: utf-8 -*-
"""
e022_avwap — 전일 고점/저점 앵커드 VWAP 되찾기·이탈 (지지·저항: 앵커드 VWAP 이 동적 저항/지지)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-AVWAP
  규칙: 전일 정규장 고가가 나온 시각부터의 앵커드 VWAP(AVWAP_H, 오늘 봉까지 이어서 계산), 전일 저가가 나온 시각부터의 AVWAP_L.
        롱: 5분봉 종가가 AVWAP_H 를 아래→위로 되찾는 봉(직전 5분봉 종가 ≤ AVWAP_H, 이번 종가 > AVWAP_H) — 그날 처음, 양봉.
        숏: 5분봉 종가가 AVWAP_L 을 위→아래로 이탈하는 봉(직전 종가 ≥ AVWAP_L, 이번 종가 < AVWAP_L) — 그날 처음, 음봉.
        손절 = 신호 봉 저가(롱) / 고가(숏) ∓0.1%, 익절 2R, 보유 120분, 진입 = 다음 봉 시가.
        신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회(롱 1·숏 1).
  값의 출처: Brian Shannon 의 앵커드 VWAP — 고점에서 앵커한 AVWAP 은 '매도자 평균단가', 되찾으면 추세 전환 신호. (대기열 원문의 '롱은 저점 시각'은 모호해
            위처럼 고정: 롱 = 고점 앵커 되찾기 / 숏 = 저점 앵커 이탈.)
  왜 통할 것 같은가: 전일 고점 이후 매도·저점 이후 매수 평균가가 심리적 경계가 됨.
  왜 안 통할 것 같은가: 앵커가 하루 전이라 AVWAP 이 전일 종가 근처에 수렴, 잦은 교차로 휩쏘. 10:00 이전에 이미 되찾은 경우는 '그날 처음'이 개장 전에 소모.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-AVWAP"
WIN_A, WIN_B = 30, 330
HOLD = 120
BUF = 0.001


def avwap_series(b1_all, t_anchor):
    """{봉 종료 시각(UTC): avwap} — 1분봉 시작 t 의 봉이 끝나는 시각 = t+1분"""
    return {t + timedelta(minutes=1): v for t, v in T.anchored_vwap(b1_all, t_anchor) if v}


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    pv = c["prev_d"]
    if not pv:
        return out
    pb = by_day[pv]
    t_hi = max(pb, key=lambda x: x[2])[0]
    t_lo = min(pb, key=lambda x: x[3])[0]
    allb = list(pb) + list(c["b1"])
    ah, al = avwap_series(allb, t_hi), avwap_series(allb, t_lo)
    b5 = c["b5"]
    done = {1: False, -1: False}
    for i in range(1, len(b5)):
        b, p = b5[i], b5[i - 1]
        if len(out) >= 2:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        te, tp = T.t_utc(d, b["m"] + 5), T.t_utc(d, p["m"] + 5)
        if not done[1] and te in ah and tp in ah and p["c"] <= ah[tp] and b["c"] > ah[te] and b["c"] > b["o"]:
            done[1] = True
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif not done[-1] and te in al and tp in al and p["c"] >= al[tp] and b["c"] < al[te] and b["c"] < b["o"]:
            done[-1] = True
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
