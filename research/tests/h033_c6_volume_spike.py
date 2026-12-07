# -*- coding: utf-8 -*-
"""
h033_c6_volume_spike — 트랙 C: 거래량 급증 + 방향 봉 + VWAP 같은 편 → 그 방향 추종 진입.

[결과 보기 전에 고정한 값]
  신호 봉: 시작 10:00~14:00(개장 후 30~270분) 완성된 5분봉 i.
    1) 거래량 ≥ 3.0 × (직전 20거래일, 최소 10일, 같은 시각 5분봉 거래량의 평균)  ← 과거 값만
    2) 몸통 |종가/시가 − 1| ≥ 0.4% 이고 방향(양봉=롱, 음봉=숏)
    3) 종가가 VWAP 의 같은 편(롱=위, 숏=아래)
  진입 = 다음 1분봉 시가. 손절 −1.5%, 익절 +1.5%, 보유 60분. 하루 최대 2회, 포지션 하나. ② 보유와 겹치면 패스.

왜 통할 듯: 평소의 3배 거래량으로 한 방향으로 크게 마감한 5분봉은 기관·알고 수급이 들어온 신호로, 짧은 시간 같은 방향이 이어지는 경향(모멘텀)이 있다.
왜 안 통할 듯: 거래량 급증 봉은 이미 큰 움직임의 끝(소진)인 경우가 많고, 이전 연구에서 '큰 돌파 봉' 추격은 안 통했다. 비용 0.15% 가 목표 1.5% 의 10%.
사후 착시 위험: 낮음(값은 모두 처음 정한 것, 결과 안 봄). 이전 연구의 큰 봉 추격 실패 결과를 아는 상태.
"""
import argparse
import sys
from datetime import datetime, timedelta, date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H  # noqa: E402

M = H.M

TRACK = "C"

# ── 고정 값 ────────────────────────────────────────────
VOL_MULT = 3.0
VOL_WIN, VOL_MIN_DAYS = 20, 10
BODY = 0.004
T0, T1 = 30, 270
TP = 0.015
SL = 0.015
HOLD_MIN = 60
MAX_PER_DAY = 2
# ─────────────────────────────────────────────────────

_vcache = {}


def _vol_by_m(by_day, d):
    if d not in _vcache:
        _vcache[d] = {b["m"]: b["v"] for b in M.rth_5m(by_day[d], d)}
    return _vcache[d]


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    ald = sorted(by_day)
    trades = []
    for d in days:
        prev = [x for x in ald if x < d][-VOL_WIN:]
        if len(prev) < VOL_MIN_DAYS:
            continue
        pv = [_vol_by_m(by_day, x) for x in prev]
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        w = base_w.get(d)
        busy_until, n_today = None, 0
        for i in range(len(b5) - 1):
            if n_today >= MAX_PER_DAY:
                break
            b = b5[i]
            if b["m"] < T0 or b["m"] > T1:
                continue
            hist = [v[b["m"]] for v in pv if b["m"] in v]
            if len(hist) < VOL_MIN_DAYS or b["v"] < VOL_MULT * (sum(hist) / len(hist)):
                continue
            body = b["c"] / b["o"] - 1
            if abs(body) < BODY:
                continue
            side = 1 if body > 0 else -1
            if (b["c"] - vw[i]) * side <= 0:
                continue
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b["m"] + 5)).astimezone(M.UTC)
            if busy_until is not None and t_entry <= busy_until:
                continue
            if w and t_entry < w[1] and w[0] < t_entry + timedelta(minutes=HOLD_MIN):
                continue
            st, e, R, tx, why = H.track(b1, t_entry, side, SL, tp=TP, hold=HOLD_MIN)
            if st != "closed":
                continue
            trades.append(dict(date=d, R=R, side=side, why=why, m=b["m"], sd=SL, t_in=t_entry, t_out=tx))
            busy_until, n_today = tx, n_today + 1
    return trades

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="disc", choices=["smoke", "disc", "hold"])
    a = ap.parse_args()
    if a.period != "smoke":
        H.guard(__file__)
    by_day, days = H.data(a.period)
    tr = run(by_day, days)
    if a.period == "smoke":
        print(f"smoke {len(days)}일 {len(tr)}회", [(str(t['date']), t['why'], round(t['R'], 2)) for t in tr])
    else:
        H.judge(__file__, a.period, tr, track=TRACK)
