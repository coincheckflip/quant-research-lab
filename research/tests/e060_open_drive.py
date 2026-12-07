# -*- coding: utf-8 -*-
"""
e060_open_drive — 개장 30분 범위 확장 + 극단 마감 = 추세일 추종 (Opening Drive)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-OPEN-DRIVE
  규칙: 개장 30분(09:30~10:00) 범위 (H30−L30)/시가 가 직전 10거래일의 같은 값 평균의 1.5배 이상이고,
        10:00 직전 종가가 30분 범위 상단 20%(≥ L30+0.8×범위)이면 10:00 롱, 하단 20%(≤ L30+0.2×범위)이면 10:00 숏.
        손절 = 30분 범위 중간값 (H30+L30)/2 (4% 넘으면 패스), 익절 없음, 15:55 강제 청산. 하루 1회.
  값의 출처: Dalton 'opening drive' / 추세일 식별(범위 확장 1.5배). 직전 10일 평균은 과거 값만.
  왜 통할 것 같은가: 큰 범위로 한 방향 마감한 개장은 추세일 확률이 높다.
  왜 안 통할 것 같은가: 이미 많이 움직인 뒤 진입 — 손절(중간값)이 넓어 R 당 비용은 작지만 되돌림에 취약.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-OPEN-DRIVE"
EXPAND = 1.5
TOPQ = 0.8


def rng30(by_day, d):
    xs = [b for b in T.bars(by_day[d], d, 1) if 0 <= b["m"] < 30]
    if len(xs) < 25:
        return None
    return (max(b["h"] for b in xs) - min(b["l"] for b in xs)) / xs[0]["o"], xs


def day_trades(by_day, d):
    out = []
    r = rng30(by_day, d)
    if r is None:
        return out
    rg, xs = r
    p = T.prev_days(d, 10)
    if len(p) < 10:
        return out
    prs = [rng30(by_day, x) for x in p]
    prs = [x[0] for x in prs if x]
    if len(prs) < 8 or rg < EXPAND * sum(prs) / len(prs):
        return out
    H, L = max(b["h"] for b in xs), min(b["l"] for b in xs)
    cl = xs[-1]["c"]
    if cl >= L + TOPQ * (H - L):
        side = 1
    elif cl <= L + (1 - TOPQ) * (H - L):
        side = -1
    else:
        return out
    t = T.trade(by_day[d], d, 30, side, stop=(H + L) / 2, hold=400, tag=FAMILY)
    if t:
        out.append(t)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
