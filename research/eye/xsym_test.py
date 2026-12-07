# -*- coding: utf-8 -*-
"""
research/eye/xsym_test.py — ② + 반대 꼬리 규칙(y045)을 다른 종목에 '일일 변동폭(ATR) 비례'로 적용 (메커니즘이 SOXL 밖에서도 통하나, 2026-10-15)
  python research/eye/xsym_test.py [종목 ...]
 · 문턱 = SOXL 값 ÷ SOXL 일 고저폭 중앙(6.40%) 의 배수 × 그 종목의 일 고저폭 중앙값(고정 상수; 일별 적응형은 SOXL 에서 y043 처럼 열세라 쓰지 않음): 시가 +2%→0.3125, 터치 0.8%→0.125, 손절 1.5~2.5%→0.234~0.391, 익절 3%→0.469, 비용 0.15%→0.0234
 · 반대 꼬리 ≤ 0.10 (비율, 종목 무관), 창 30~150분, 하루 2회 양방향, 보유 120분. 종목마다 포지션 하나. 기간 full / old.
"""
import statistics as st
import sys
from datetime import datetime, timedelta
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import eye_lib as E  # noqa: E402

M = H.M
K = dict(move=0.3125, touch=0.125, smin=0.2344, smax=0.3906, tp=0.4688, cost=0.02344)   # SOXL 퍼센트 ÷ SOXL 일 고저폭 중앙값 6.40%


def atr_series(by_day, days_all):
    """종목별 '고정' 배율: 전 기간 일 고저폭 중앙값(단위 환산용 상수). SOXL 중앙값 6.40% 에 대한 비율로 SOXL 퍼센트를 환산"""
    rng = [(max(x[2] for x in by_day[d]) - min(x[3] for x in by_day[d])) / by_day[d][-1][4] for d in days_all]
    med = st.median(rng)
    return {d: med for d in days_all}


def run_symbol(sym, period, wick=0.10, touch_k=K["touch"], need_wick=True):
    by_day, days_all = H.all_days(sym)
    a, b = H.PERIODS[period]
    atr = atr_series(by_day, days_all)
    trades = []
    for d in days_all:
        if not (a <= d <= b) or atr[d] is None:
            continue
        A = atr[d]
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        if len(b5) < 30:
            continue
        vw = M.vwap_series(b5)
        rule = dict(M.RULE, t1=150, move=K["move"] * A, touch=touch_k * A)
        busy, n = None, 0
        for i in range(1, len(b5) - 1):
            if n >= 2:
                break
            for side in (1, -1):
                ref = M.pull_at(b5, vw, i, side, rule)
                if ref is None:
                    continue
                bar = b5[i]
                rg = bar["h"] - bar["l"]
                if need_wick:
                    bw = ((bar["h"] - max(bar["o"], bar["c"])) if side > 0 else (min(bar["o"], bar["c"]) - bar["l"])) / rg if rg > 0 else 1.0
                    if bw > wick:
                        continue
                t0 = (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + bar["m"] + 5)).astimezone(M.UTC)
                if busy is not None and t0 <= busy:
                    continue
                after = [x for x in b1 if x[0] >= t0]
                if not after or (after[0][0] - t0) >= timedelta(minutes=2):
                    continue
                e = after[0][1]
                sd_raw = (e - ref) / e if side > 0 else (ref - e) / e
                if sd_raw <= 0 or sd_raw > K["smax"] * A:
                    continue
                sd = max(sd_raw, K["smin"] * A)
                stop, tgt, end = e * (1 - side * sd), e * (1 + side * K["tp"] * A), t0 + timedelta(minutes=120)
                R, last, tx = None, None, None
                for t, o, h, l, c, v in after:
                    if t >= end:
                        break
                    last, tx = c, t
                    if (l <= stop) if side > 0 else (h >= stop):
                        R, tx = (-sd - K["cost"] * A) / sd, t; break
                    if (h >= tgt) if side > 0 else (l <= tgt):
                        R, tx = (K["tp"] * A - K["cost"] * A) / sd, t; break
                if R is None and last:
                    R = (side * (last / e - 1) - K["cost"] * A) / sd
                if R is None:
                    continue
                trades.append(dict(date=d, R=R, side=side))
                busy, n = tx, n + 1
                break
    return trades


def fmt(tr):
    if not tr:
        return "0회"
    R = [t["R"] for t in tr]
    return f"{len(R):>3}회 승률 {sum(r > 0 for r in R) / len(R):.0%} 평균 {st.mean(R):+.2f}R 합 {sum(R):+.1f}R"


def main():
    syms = sys.argv[1:] or ["SOXL", "SOXX", "QQQ", "NVDA", "AMD", "AVGO", "MU", "TSM"]
    tot = {"full": [], "old": []}
    for s in syms:
        for per in ("full", "old"):
            tr = run_symbol(s, per)
            tot[per] += tr if s != "SOXL" else []
            print(f"{s:<5}{per:<5}꼬리필터 {fmt(tr)}   | 필터 없음 {fmt(run_symbol(s, per, need_wick=False))}")
    for per in ("full", "old"):
        print(f"SOXL 제외 합산 {per}: {fmt(tot[per])}")


if __name__ == "__main__":
    main()
