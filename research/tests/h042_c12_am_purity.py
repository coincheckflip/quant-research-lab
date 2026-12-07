# -*- coding: utf-8 -*-
"""
h042_c12_am_purity — 트랙 C: 오전 'VWAP 순수 추세' 추종. 10:30 직전까지 5분봉 종가 11개(09:35~10:30)가 모두 VWAP 같은 편이고 시가 대비 ±1.5% 이상이면 10:30 직후 봉 시가에 그 방향 진입, 익절 +2%, 손절 1.5%, 120분.

[결과 보기 전에 고정한 값]
  마지막 완성 봉 = 10:25 시작 봉(번호 11). 봉 1~11 의 종가가 모두 VWAP 위(롱)/아래(숏) (봉 0 은 VWAP 가 그 봉 자체라 제외).
  마지막 봉 종가의 시가 대비 방향 이동 ≥ 1.5%. 진입 = 10:30 1분봉 시가, 손절 −1.5%, 익절 +2%, 보유 120분. 하루 1회.
  ② 매매와 시간이 겹치면 패스(② 가 곧 진입하는 날도 패스: 보수적).

왜 통할 듯: 개장 후 1시간 VWAP 를 한 번도 안 깬 추세는 가장 깨끗한 추세일 신호이고, ② 처럼 눌림을 기다리면 이 날들의 상당수는 아예 진입하지 못한다(눌림이 없는 일방 추세).
왜 안 통할 듯: 이미 1.5% 간 뒤 추격 진입이라 소진에 걸린다(개장 돌파·큰 봉 추격이 안 통했다). ② 와 신호 날이 겹치면 패스돼 매매가 모자랄 수 있다.
사후 착시 위험: 중간 — 추격 계열의 실패(큰 봉·거래량·개장 돌파)를 알면서도 '순수도' 라는 새 필터로 다시 시도하는 것이다.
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
LAST = 11                  # 10:25 시작 봉
MOVE = 0.015
TP = 0.02
SL = 0.015
HOLD_MIN = 120
# ─────────────────────────────────────────────────────


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    trades = []
    for d in days:
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        if len(b5) <= LAST + 1 or b5[LAST]["m"] != LAST * 5:
            continue
        rng = range(1, LAST + 1)
        if all(b5[j]["c"] > vw[j] for j in rng):
            side = 1
        elif all(b5[j]["c"] < vw[j] for j in rng):
            side = -1
        else:
            continue
        if (b5[LAST]["c"] / b5[0]["o"] - 1) * side < MOVE:
            continue
        t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                   + timedelta(minutes=M.OPEN_M + b5[LAST]["m"] + 5)).astimezone(M.UTC)
        w = base_w.get(d)
        if w and t_entry < w[1] and w[0] < t_entry + timedelta(minutes=HOLD_MIN):
            continue
        st, e, R, tx, why = H.track(b1, t_entry, side, SL, tp=TP, hold=HOLD_MIN)
        if st == "closed":
            trades.append(dict(date=d, R=R, side=side, why=why, m=b5[LAST]["m"], sd=SL, t_in=t_entry, t_out=tx))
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
