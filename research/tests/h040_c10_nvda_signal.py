# -*- coding: utf-8 -*-
"""
h040_c10_nvda_signal — 트랙 C: NVDA 에서 ② 신호(추세일 VWAP 눌림 반등)가 나오면 SOXL 을 같은 방향으로 진입. (SOXL 자신의 ② 와 별개의 매매)

[결과 보기 전에 고정한 값]
  NVDA 5분봉·NVDA VWAP 에 ② 의 pull_at 규칙을 그대로(기본 RULE: 시가 대비 ±2%, 직전 3봉 VWAP 같은 편, 눌림 봉 VWAP ±0.3% 터치 후 같은 편 마감, 신호 봉 시작 10:00~12:00).
  신호가 나면 다음 SOXL 1분봉 시가에 같은 방향 진입. SOXL 의 손절·익절은 고정: 손절 −1.5%, 익절 +2%, 보유 120분. 방향별 하루 1회, 하루 1회 매매.
  SOXL 자신이 같은 시각에 ② 매매 중이거나 ② 가 곧(보유 시간 안에) 진입하는 날은 패스(② 와 겹침 금지).

왜 통할 듯: NVDA 는 SOXL 의 최대 구성 종목이라 NVDA 의 추세·눌림 신호는 SOXL 의 별도 확인 정보다. SOXL 자신의 눌림 조건과 맞지 않아 ② 가 못 보는 기회를 만든다.
왜 안 통할 듯: NVDA 의 눌림이 SOXL 에도 같은 모양이라는 보장이 없다. SOXL ② 가 신호를 못 만든 날(대체로 추세가 약한 날)이라면 신호 질이 낮을 것이다. 손절·익절이 고정이라 ② 처럼 구조 손절이 아니다.
사후 착시 위험: 낮음(처음 정한 값).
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
TP = 0.02
SL = 0.015
HOLD_MIN = 120
# ─────────────────────────────────────────────────────


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    nby, _ = H.all_days("NVDA")
    trades = []
    for d in days:
        if d not in nby:
            continue
        b1 = by_day[d]
        s5 = M.rth_5m(b1, d)
        n5 = M.rth_5m(nby[d], d)
        nvw = M.vwap_series(n5)
        spos = {b["m"]: k for k, b in enumerate(s5)}
        w = base_w.get(d)
        used = set()
        done = False
        for i in range(len(n5) - 1):
            if done:
                break
            for side in (1, -1):
                if side in used:
                    continue
                ref = M.pull_at(n5, nvw, i, side)
                if ref is None:
                    continue
                used.add(side)
                m = n5[i]["m"]
                if m not in spos:
                    continue
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                           + timedelta(minutes=M.OPEN_M + m + 5)).astimezone(M.UTC)
                if w and t_entry < w[1] and w[0] < t_entry + timedelta(minutes=HOLD_MIN):
                    continue
                st, e, R, tx, why = H.track(b1, t_entry, side, SL, tp=TP, hold=HOLD_MIN)
                if st != "closed":
                    continue
                trades.append(dict(date=d, R=R, side=side, why=why, m=m, sd=SL, t_in=t_entry, t_out=tx))
                done = True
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
