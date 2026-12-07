# -*- coding: utf-8 -*-
"""
e039_open_test — 개장 'Test Drive' 반전 (지지·저항: 개장 15분 극단 테스트 후 반대쪽 마감)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-OPEN-TEST
  규칙: 개장 후 첫 15분(09:30~09:45) 1분봉으로 고가 H·저가 L·마지막 종가 C. 범위 (H−L)/L ≥ 1.0% 일 때만.
        저점이 고점보다 먼저 나왔고(처음 L 이 찍힌 분 < 처음 H 가 찍힌 분: '아래쪽을 먼저 테스트') C 가 범위 상단 25%(C ≥ L + 0.75×(H−L))에서 마감 → 롱.
        고점이 먼저 나왔고 C 가 범위 하단 25%(C ≤ L + 0.25×(H−L)) → 숏.
        진입 = 09:45 5분봉 시가(m=15), 손절 = 테스트한 극값 L(숏은 H) ∓0.1%, 익절 2R, 보유 120분. 하루 1회.
  값의 출처: Dalton 'Mind Over Markets' 의 Open Test Drive — 한쪽을 시험하고 거부된 뒤 반대쪽으로 구동. 1.0% 범위, 25% 구간은 시험 전에 고정한 값.
  왜 통할 것 같은가: 첫 15분의 거부된 극단은 그날 가격 발견의 한쪽 끝이 됨.
  왜 안 통할 것 같은가: 손절이 극값이라 범위의 75% 거리 — SOXL 15분 범위 1~3% 면 손절이 1~2.5%+ 로 넓고 2R 목표가 멀어 시간 청산 위주가 될 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-OPEN-TEST"
MIN_RANGE = 0.01
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    xs = [b for b in T.bars(c["b1"], d, 1) if 0 <= b["m"] < 15]
    if len(xs) < 10:
        return out
    H, L = max(b["h"] for b in xs), min(b["l"] for b in xs)
    if (H - L) / L < MIN_RANGE:
        return out
    tH = next(b["m"] for b in xs if b["h"] == H)
    tL = next(b["m"] for b in xs if b["l"] == L)
    C = xs[-1]["c"]
    if tL < tH and C >= L + 0.75 * (H - L):
        side, stop = 1, L * (1 - BUF)
    elif tH < tL and C <= L + 0.25 * (H - L):
        side, stop = -1, H * (1 + BUF)
    else:
        return out
    t = T.trade(c["b1"], d, 15, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    if t:
        out.append(t)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
