# -*- coding: utf-8 -*-
"""
e050_open_test_tp15 — e039 개장 테스트 드라이브, 2번째: 익절 2R → 1.5R 하나만 바꿈

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-OPEN-TEST   (사후 착시 위험: 높음 — e039 결과를 본 뒤 만든 변형)
  규칙: e039 와 동일(첫 15분 범위 ≥1.0%, 한쪽 극단을 먼저 테스트 후 반대쪽 25% 마감 → 반대 방향, 09:45 진입, 손절 = 테스트 극값 ∓0.1%, 보유 120분, 하루 1회).
        바꾼 것 하나: 익절 2R → 1.5R.
  왜 바꾸나: e039 에서 익절 11회(+1.93R)뿐이고 시간 청산이 38회(+0.34R, 승률 63%) — 2R 목표가 멀어 시간 청산이 많았다. 목표를 가깝게 하면 시간 청산 일부가 익절로 바뀐다(승률↑).
  왜 안 통할 것 같은가: 승률이 올라도 R 당 이익이 줄어 평균이 그대로이거나 낮을 수 있음(힌트: 본전 승률).
  같은 계열 몇 번째: 2번째 (1번째 평균 R>0 이므로 허용, 하나만 바꿈)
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
TP_R = 1.5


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
    t = T.trade(c["b1"], d, 15, side, stop=stop, tp_R=TP_R, hold=HOLD, tag=FAMILY)
    if t:
        out.append(t)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
