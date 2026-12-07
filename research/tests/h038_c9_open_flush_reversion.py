# -*- coding: utf-8 -*-
"""
h038_c9_open_flush_reversion — 트랙 C: 개장 30분 과열(±2%) 뒤 VWAP 되찾기 반전. 첫 30분에 시가 대비 −2% 이하(롱 후보) 또는 +2% 이상(숏 후보)을 찍었고, 10:00 이후 5분봉이 처음으로 VWAP 를 반대 방향으로 넘어 마감하면 되돌림 방향 진입.

[결과 보기 전에 고정한 값]
  과열: 개장 후 0~30분(첫 6개 5분봉)의 최저가 ≤ 시가×0.98 (롱 후보) / 최고가 ≥ 시가×1.02 (숏 후보). 둘 다면 그날 패스.
  신호 봉: 시작 10:00~12:00(개장 후 30~150분) 5분봉 중 첫 번째로
    롱: 직전 봉 종가 < VWAP[i−1] 이고 이번 봉 종가 > VWAP[i] (아래서 위로 되찾음), 숏은 대칭.
  진입 = 다음 봉 시가. 손절 −1.5% 고정, 익절 +2%, 보유 90분. 하루 1회. ② 보유와 겹치면 패스.

왜 통할 듯: 개장 직후 투매·급등은 과잉 반응으로 평균적으로 되돌려지고, VWAP 를 되찾는 것은 되돌림이 시작됐다는 확인이다(C4 급락 반등의 오전 버전, 신호 정보는 다름).
왜 안 통할 듯: C7(VWAP 되찾기)이 음이었고 C4(급락 오후 반등)·C3(갭 메우기)도 음 — 이 데이터에선 되돌림 베팅이 안 통했다. 과열일은 추세 시작일 수도 있다.
사후 착시 위험: 낮음(처음 정한 값). 이전 되돌림 계열의 음 결과를 아는 상태.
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
FLUSH = 0.02
T0, T1 = 30, 150
TP = 0.02
SL = 0.015
HOLD_MIN = 90
# ─────────────────────────────────────────────────────


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    trades = []
    for d in days:
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        if len(b5) < 8:
            continue
        o0 = b5[0]["o"]
        first = [b for b in b5 if b["m"] < 30]
        dn = min(b["l"] for b in first) <= o0 * (1 - FLUSH)
        up = max(b["h"] for b in first) >= o0 * (1 + FLUSH)
        if dn == up:
            continue
        side = 1 if dn else -1
        vw = M.vwap_series(b5)
        w = base_w.get(d)
        for i in range(1, len(b5) - 1):
            b = b5[i]
            if b["m"] < T0 or b["m"] > T1:
                continue
            if not ((b5[i - 1]["c"] - vw[i - 1]) * side < 0 and (b["c"] - vw[i]) * side > 0):
                continue
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b["m"] + 5)).astimezone(M.UTC)
            if w and t_entry < w[1] and w[0] < t_entry + timedelta(minutes=HOLD_MIN):
                break
            st, e, R, tx, why = H.track(b1, t_entry, side, SL, tp=TP, hold=HOLD_MIN)
            if st == "closed":
                trades.append(dict(date=d, R=R, side=side, why=why, m=b["m"], sd=SL, t_in=t_entry, t_out=tx))
            break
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
