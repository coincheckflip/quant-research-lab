# -*- coding: utf-8 -*-
"""
h031_c5_qqq_lead — 트랙 C: QQQ 선행. 10:00~15:00, 5분봉 하나에서 QQQ 가 ±0.4% 이상 움직였는데 SOXL 이 같은 방향으로 0.6% 미만(반대 방향 포함)이면 SOXL 을 QQQ 방향으로 진입, 익절 +1.5%, 손절 1.5%, 30분 청산.

[결과 보기 전에 고정한 값]
  신호 봉: 시작 10:00~14:55(개장 후 30~325분)의 완성된 5분봉 i. QQQ 수익률 = c/o−1(같은 정렬 5분봉), |QQQ| ≥ 0.4%.
  SOXL 수익률(같은 봉) × QQQ 방향 < 0.6%. 진입 = 다음 SOXL 1분봉 시가(방향 = QQQ 방향). 손절 −1.5%, 익절 +1.5%, 30분 뒤 종가 청산(H.track hold=30).
  한 번에 포지션 하나, 하루 최대 2회. ② 보유와 겹치면 패스.

왜 통할 듯: QQQ 가 먼저 움직이고 3배 레버리지 SOXL 이 아직 따라가지 않은 틈은 짧은 시간의 후행(선행-후행) 기회다.
왜 안 통할 듯: SOXL 은 1분 단위로 QQQ 를 거의 즉시 따라간다. 비용 0.15% 가 목표 1.5% 의 10% 라 이익이 잘 안 남고, QQQ ±0.4% 5분봉은 드물어 매매 수(31회)가 모자랄 수 있다.
사후 착시 위험: 낮음(큐 C5 값 그대로, 하루 최대 2회·시각 상한 15:00 만 새로 정함).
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
QQQ_MOVE = 0.004
SOXL_LAG = 0.006          # SOXL 이 같은 방향으로 이 값 미만이면 '아직 안 따라감'
T0, T1 = 30, 325          # 신호 봉 시작(개장 후 분) 10:00 ~ 14:55
TP = 0.015
SL = 0.015
HOLD_MIN = 30
MAX_PER_DAY = 2
# ─────────────────────────────────────────────────────


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    qby, _ = H.all_days("QQQ")
    trades = []
    for d in days:
        if d not in qby:
            continue
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        q5 = {x["m"]: x for x in M.rth_5m(qby[d], d)}
        w = base_w.get(d)
        busy_until, n_today = None, 0
        for i in range(len(b5) - 1):
            if n_today >= MAX_PER_DAY:
                break
            b = b5[i]
            if b["m"] < T0 or b["m"] > T1 or b["m"] not in q5:
                continue
            q = q5[b["m"]]
            qr = q["c"] / q["o"] - 1
            if abs(qr) < QQQ_MOVE:
                continue
            side = 1 if qr > 0 else -1
            if (b["c"] / b["o"] - 1) * side >= SOXL_LAG:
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
