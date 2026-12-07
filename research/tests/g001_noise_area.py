# -*- coding: utf-8 -*-
"""
g001_noise_area — Concretum 'Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)' 의 노이즈 영역 모멘텀을 SOXL 에

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-NOISE
  규칙: σ_t = 직전 14거래일 같은 시각 t 의 |종가_t / 그날 시가 − 1| 평균. 상단 = max(오늘 시가, 전일 종가)×(1+σ_t), 하단 = min(오늘 시가, 전일 종가)×(1−σ_t).
        10:00 부터 30분마다(HH:00·HH:30, 15:30 까지) 확인 — 직전 봉(HH:00 에 끝난 1분봉) 종가 > 상단이면 롱, < 하단이면 숏, 다음 봉 시가 진입(포지션 있으면 유지).
        청산 = 30분 확인 때 종가가 max(상단, VWAP) 아래(롱) / min(하단, VWAP) 위(숏)이면 그 봉 종가에 청산(손절선 없음, 확인 때만), 아니면 15:55. 청산한 확인에서 반대 신호가 있으면 반전 진입.
        R 의 sd = 진입가와 max(상단, VWAP)(롱)/min(하단, VWAP)(숏) 거리, 0.5%~4% 밖이면 그 진입 건너뜀. 하루 여러 번, 포지션 하나. 포지션 크기 조절(변동성 목표)은 안 함.
  값의 출처: Zarattini·Aziz·Barbon (2024) SSRN 4824172, 14일·30분·VWAP 청산. 원문 값 그대로(SOXL 에 맞게 바꾼 것 없음).
  왜 통할 것 같은가: 노이즈 폭 밖으로 나가면 그날 방향이 정해진 수급 신호라는 가설, SPY·QQQ 에서 샤프 1.3~2 보고.
  왜 안 통할 것 같은가: 원문은 SPY(일변동 1%대). SOXL 은 3배 변동성이라 σ 가 커서 신호는 늦고, 손절선이 없어 한 번 틀리면 −1R 보다 크게 잃는다. 비용 0.15% 왕복 × 반전 횟수.
  사후 착시 위험: 낮음 (고정 규칙, 출처 값 그대로).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-NOISE"
NDAYS = 14
CHECKS = list(range(30, 361, 30))   # 확인 시각(정규장 시작부터 분): 30 = 10:00 … 360 = 15:30


def closes_by_m(b1, d):
    return {b["m"]: b for b in T.bars(b1, d, 1)}


def day_trades(by_day, d):
    pd_ = T.prev_ohlc(d)
    prev = T.prev_days(d, NDAYS)
    if pd_ is None or len(prev) < NDAYS:
        return []
    b1 = by_day[d]
    bm = closes_by_m(b1, d)
    if not bm:
        return []
    op = b1[0][1]
    hist = []
    for p in prev:
        h = closes_by_m(by_day[p], p)
        if not h:
            return []
        hist.append((h, by_day[p][0][1]))
    # 확인 시각별 값
    tab = {}
    pv = vv = 0.0
    vw_at = {}
    for m in sorted(bm):
        b = bm[m]
        pv += (b["h"] + b["l"] + b["c"]) / 3 * b["v"]
        vv += b["v"]
        vw_at[m] = pv / vv if vv > 0 else None
    for mc in CHECKS:
        mb = mc - 1
        if mb not in bm or vw_at.get(mb) is None:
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
        tab[mb] = dict(px=bm[mb]["c"], up=up, lo=lo, vw=vw_at[mb])
    out = []
    t_free = None
    for mc in CHECKS:
        mb = mc - 1
        if mb not in tab:
            continue
        if t_free is not None and T.t_utc(d, mb) < t_free:
            continue
        r = tab[mb]
        side = 1 if r["px"] > r["up"] else (-1 if r["px"] < r["lo"] else 0)
        if not side:
            continue
        ref = max(r["up"], r["vw"]) if side > 0 else min(r["lo"], r["vw"])
        e = bm[mc]["o"] if mc in bm else None
        if e is None:
            continue
        sd = side * (e - ref) / e
        if sd < 0.005 or sd > 0.04:
            continue

        def exit_fn(k, x, side=side):
            m = G.bar_m(x)
            q = tab.get(m)
            if q is None:
                return False
            if side > 0:
                return x[4] < max(q["up"], q["vw"])
            return x[4] > min(q["lo"], q["vw"])
        t = G.sim(b1, d, mc, side, sd, exit_fn, tag=FAMILY)
        if t:
            out.append(t)
            t_free = t["t_out"]
    return out


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
