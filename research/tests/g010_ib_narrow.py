# -*- coding: utf-8 -*-
"""
g010_ib_narrow — 마켓 프로파일 '좁은 IB(Initial Balance) 는 확장한다' 규칙

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-IB-NARROW
  규칙: IB = 개장 후 첫 60분(m 0~59) 고가·저가. 그날 IB 폭이 직전 20거래일 평균 IB 폭의 0.6배 미만인 날만.
        10:30 이후(5분봉 시작 m ≥ 60) 5분봉 종가가 IB 고가 위면 롱·IB 저가 아래면 숏(먼저 나온 방향), 다음 봉 시가 진입, 신호는 m ≤ 330(15:00) 까지.
        손절 = IB 중간값, 익절 = 진입가 ± IB 폭×1.5, 15:55 강제 청산. 하루 1회.
  값의 출처: Dalton 'Mind Over Markets' / 선물 트레이더 공통 — 좁은 IB(평균의 절반 안팎)는 일중 범위 확장·추세일 확률이 높다. 0.6배·IB 중간 손절·1.5배 익절은 대기열 값 그대로. (e036 은 IB 폭 조건 없음)
  왜 통할 것 같은가: 에너지가 압축된 날 IB 이탈은 추세로 이어진다(프로파일 이론).
  왜 안 통할 것 같은가: SOXL 첫 60분은 대개 넓어 0.6배 미만인 날이 적고, 손절이 IB 중간(폭의 절반)이라 짧아 비용·노이즈에 잘 걸린다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-IB-NARROW"
NDAYS = 20
RATIO = 0.6
TP_K = 1.5
WIN_B = 330


def ib(by_day, d):
    r = T.opening_range(by_day[d], d, 60)
    return r


def day_trades(by_day, d):
    p = T.prev_days(d, NDAYS)
    if len(p) < NDAYS:
        return []
    widths = []
    for x in p:
        r = ib(by_day, x)
        if r is None:
            return []
        widths.append(r["h"] - r["l"])
    cur = ib(by_day, d)
    if cur is None:
        return []
    w = cur["h"] - cur["l"]
    if w <= 0 or w >= RATIO * sum(widths) / NDAYS:
        return []
    mid = (cur["h"] + cur["l"]) / 2
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    for i in range(len(b5) - 1):
        b = b5[i]
        if b["m"] < 60 or b["m"] > WIN_B:
            continue
        side = 1 if b["c"] > cur["h"] else (-1 if b["c"] < cur["l"] else 0)
        if not side:
            continue
        e = b5[i + 1]["o"]
        tgt = e + side * TP_K * w
        t = T.trade(b1, d, b["m"] + 5, side, stop=mid, target=tgt, hold=400, tag=FAMILY)
        return [t] if t else []
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
