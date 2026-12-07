# -*- coding: utf-8 -*-
"""
e030_stoch — 스토캐스틱(14,3,3) 과매도/과매수 교차 (보조지표: 오실레이터 반전)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-STOCH
  규칙: 5분봉 슬로우 스토캐스틱 — %K 원값 = (종가 − 14봉 최저)/(14봉 최고 − 14봉 최저)×100 → 3봉 단순평균 = 슬로우 %K → 다시 3봉 평균 = %D.
        롱: 슬로우 %K 가 %D 를 아래→위로 교차하는 봉에서 %K < 20 (과매도 구간에서의 교차). 숏: %K 가 %D 를 위→아래로 교차하는 봉에서 %K > 80.
        손절 = 최근 5개 5분봉 극값(롱 저가 / 숏 고가), 익절 2R, 보유 120분, 진입 = 다음 봉 시가, 신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회.
        14봉 계산은 직전 3거래일 5분봉으로 예열(그날 신호는 완성 봉까지).
  값의 출처: George Lane 스토캐스틱 표준 파라미터 (14,3,3), 20/80 구간.
  왜 통할 것 같은가: 과매도에서 %K 상향 교차는 단기 바닥 신호로 널리 쓰임.
  왜 안 통할 것 같은가: 추세 필터가 없어 하락 추세에서 연속 롱 → 손절 누적(e014 RSI(2) 와 같은 구조).
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-STOCH"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2


def stoch(bs, n=14, k=3, dd=3):
    raw = [None] * len(bs)
    for i in range(n - 1, len(bs)):
        hh = max(x["h"] for x in bs[i - n + 1:i + 1])
        ll = min(x["l"] for x in bs[i - n + 1:i + 1])
        raw[i] = 100 * (bs[i]["c"] - ll) / (hh - ll) if hh > ll else 50.0
    first = n - 1
    sk = [None] * len(bs)
    sk[first:] = T.sma(raw[first:], k)
    f2 = first + k - 1
    sd = [None] * len(bs)
    sd[f2:] = T.sma(sk[f2:], dd)
    return sk, sd


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    sk, sd = stoch(bs)
    b5 = c["b5"]
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        j = i0 + i
        if j < 1 or None in (sk[j], sd[j], sk[j - 1], sd[j - 1]):
            continue
        side = 0
        if sk[j - 1] <= sd[j - 1] and sk[j] > sd[j] and sk[j] < 20:
            side = 1
        elif sk[j - 1] >= sd[j - 1] and sk[j] < sd[j] and sk[j] > 80:
            side = -1
        if not side:
            continue
        w = b5[max(0, i - 4):i + 1]
        stop = min(x["l"] for x in w) if side > 0 else max(x["h"] for x in w)
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
