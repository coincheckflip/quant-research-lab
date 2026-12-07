# -*- coding: utf-8 -*-
"""
h027_c3_gap_fade — 트랙 C: 큰 갭 메우기. 전일 종가 대비 ±3% 이상 갭, 10:00 이후 첫 번째로 'VWAP 를 갭 반대 방향으로 넘어 마감한' 5분봉 다음 봉 시가에 진입(갭 위 → 숏, 갭 아래 → 롱).

[결과 보기 전에 고정한 값]
  갭 = 09:30 첫 1분봉 시가 / 전 거래일 정규장 마지막 1분봉 종가 − 1 (개장 시점에 아는 값). |갭| ≥ 3%.
  신호 봉: 시작 10:00~12:00(개장 후 30~150분) 5분봉 중 첫 번째로, 갭 위(갭 상승)면 종가 < VWAP, 갭 아래면 종가 > VWAP 인 봉.
  진입 = 다음 봉 시가. 손절 = 신호 봉 고점(숏)/저점(롱), 폭 1.5%~2.5% (넘으면 패스, 못 미치면 1.5%).
  익절 = 진입가에서 전일 종가 쪽으로 +2%. 보유 120분. 하루 1회. ② 보유 시간과 겹치면 패스.

왜 통할 듯: 큰 갭은 평균적으로 일부 메워지는 경향이 있고, VWAP 를 갭 반대로 넘어 마감한 건 갭 방향 매수·매도가 힘이 빠졌다는 신호.
왜 안 통할 듯: SOXL 의 큰 갭은 뉴스·추세 시작인 경우가 많다(② 가 정확히 그 날 추세 방향으로 돈을 번다). 갭 방향 반대로 거는 것은 ② 와 반대 베팅이다. 갭 ±3% 이상 날이 적어 매매 수가 모자랄 수 있다.
사후 착시 위험: 낮음(큐 C3 의 값 그대로, '10:00~12:00' 의 끝 시각만 새로 정함).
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
GAP = 0.03
T0, T1 = 30, 150          # 신호 봉 시작(개장 후 분)
TP = 0.02
SMIN, SMAX = 0.015, 0.025
HOLD_MIN = 120
# ─────────────────────────────────────────────────────


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    ald = sorted(by_day)
    trades = []
    for d in days:
        prev = [x for x in ald if x < d]
        if not prev:
            continue
        pc = by_day[prev[-1]][-1][4]
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        if len(b5) < 3:
            continue
        gap = b5[0]["o"] / pc - 1
        if abs(gap) < GAP:
            continue
        gs = 1 if gap > 0 else -1          # 갭 방향
        side = -gs                         # 진입 방향(메우기)
        vw = M.vwap_series(b5)
        w = base_w.get(d)
        for i in range(len(b5) - 1):
            b = b5[i]
            if b["m"] < T0 or b["m"] > T1:
                continue
            if (b["c"] - vw[i]) * side <= 0:
                continue                   # 갭 반대로 VWAP 를 넘어 마감한 봉이 아니다
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b["m"] + 5)).astimezone(M.UTC)
            first = [x for x in b1 if x[0] >= t_entry]
            if not first:
                break
            e0 = first[0][1]
            ref = b["l"] if side > 0 else b["h"]
            sd = (e0 - ref) / e0 if side > 0 else (ref - e0) / e0
            if sd <= 0 or sd > SMAX:
                break                      # 첫 신호가 손절 폭 초과면 그날은 패스
            sd = max(sd, SMIN)
            if w and t_entry < w[1] and w[0] < t_entry + timedelta(minutes=HOLD_MIN):
                break                      # ② 와 겹침
            st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=TP, hold=HOLD_MIN)
            if st == "closed":
                trades.append(dict(date=d, R=R, side=side, why=why, m=b["m"], sd=sd, t_in=t_entry, t_out=tx, gap=gap))
            break                          # 하루 1회(첫 신호만)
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
