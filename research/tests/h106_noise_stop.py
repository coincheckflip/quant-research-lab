# -*- coding: utf-8 -*-
"""
h106_noise_stop — g001(노이즈 영역 돌파) 진입은 그대로, 청산을 '고정 손절 2.5% · 익절 없음 · 15:55' 로 (트랙 H B계열, 하루 1회)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-NOISE-STOP   (1번째)
  규칙: g001 과 같다 — σ_t = 직전 14거래일 같은 시각 t 의 |종가_t/그날 시가 −1| 평균, 상단 = max(시가, 전일 종가)×(1+σ_t), 하단 = min(시가, 전일 종가)×(1−σ_t).
        10:00 부터 30분마다(HH:00·HH:30, 15:30 까지) 직전 봉 종가 > 상단 → 롱 / < 하단 → 숏, 다음 봉 시가 진입. **하루 첫 신호 1회만.**
        바뀐 것: 손절 = 체결가의 고정 2.5%, 익절 없음, 신호 청산(VWAP·상단 재진입) 없음, 15:55 강제 청산.
  비용 0.08% (지침). 시장가 진입이라면 테이커 왕복 0.12% 가 맞지만 지침의 COST_H 로 계산 — 보고서에 차이(0.04%/0.025 = 약 0.016R)를 적는다.
  값의 출처: Zarattini·Aziz·Barbon (2024) 노이즈 영역(14일·30분), 손절 2.5% 는 queue_h.md 사전 값(사용자 방식).
  왜 통할 것 같은가: 노이즈 폭 밖으로 나가면 그날 방향이 정해진다는 논문 가설 + g001 의 큰 낙폭 원인(손절선 없음)을 고정 손절로 막는다.
  왜 안 통할 것 같은가: g001 oos 는 204회 −0.01R 합계 −1.4R 낙폭 −24R 이었다. 손절만 붙이면 −2.5% 짜리 잦은 손절이 쌓인다(돌파가 되돌리는 날).
  사후 착시 위험: 중간 (g001 결과를 본 뒤의 시험).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-NOISE-STOP"
NDAYS, SD = 14, 0.025
CHECKS = list(range(30, 361, 30))


def closes_by_m(b1, d):
    return {b["m"]: b for b in T.bars(b1, d, 1)}


def day_trades(by, d):
    pd_ = T.prev_ohlc(d)
    prev = T.prev_days(d, NDAYS)
    if pd_ is None or len(prev) < NDAYS:
        return None
    b1 = by[d]
    bm = closes_by_m(b1, d)
    if not bm:
        return None
    op = b1[0][1]
    hist = []
    for p in prev:
        h = closes_by_m(by[p], p)
        if not h:
            return None
        hist.append((h, by[p][0][1]))
    for mc in CHECKS:
        mb = mc - 1
        if mb not in bm:
            continue
        xs = []
        for h, o in hist:
            if mb not in h:
                break
            xs.append(abs(h[mb]["c"] / o - 1))
        if len(xs) < NDAYS:
            continue
        sig = sum(xs) / NDAYS
        up = max(op, pd_["c"]) * (1 + sig)
        lo = min(op, pd_["c"]) * (1 - sig)
        px = bm[mb]["c"]
        side = 1 if px > up else (-1 if px < lo else 0)
        if not side:
            continue
        t = T.trade(b1, d, mc, side, sd=SD, hold=600, cost=0.0008, smin=SD, smax=SD, tag=FAMILY)
        return [t] if t else None
    return None


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
