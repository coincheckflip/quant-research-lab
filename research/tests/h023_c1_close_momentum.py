# -*- coding: utf-8 -*-
"""
h023_c1_close_momentum — 트랙 C: 장 마감 모멘텀. 09:30~15:30 수익률이 ±1% 이상이면 15:30 봉 시가에 그 방향 진입, 15:59 봉 종가 청산, 손절 1.5%.

[결과 보기 전에 고정한 값]
  수익률 = (15:29 1분봉 종가 / 09:30 1분봉 시가 − 1). 진입 = 15:30 1분봉 시가. 청산 = 손절선 닿으면 손절가, 아니면 15:59 1분봉 종가.
  R = (방향×(청산가/진입가−1) − 0.15%) / 1.5%  (손절 폭 1.5% 가 1R).
  ② 매매와 시간이 겹치면 진입하지 않는다(② 는 늦어도 14:05 에 끝나서 사실상 겹치지 않음).

왜 통할 듯: 장중 수익률이 마지막 30분 수익률을 예측한다는 '장중 모멘텀' 연구가 있고, 레버리지 ETF 는 마감 리밸런싱으로 마지막 30분에 추세 방향 매수·매도가 몰린다.
왜 안 통할 듯: 29분 동안 비용 0.15% 를 넘기려면 SOXL 이 0.15% 이상 한 방향으로 가야 하는데 거의 동전던지기에 가깝다. 시가 대비 ±1% 는 SOXL 에선 거의 매일 만족돼 사실상 필터가 아니다.
사후 착시 위험: 낮음(큐에 미리 적힌 값, 결과를 보지 않음).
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
THRESH = 0.01        # 09:30~15:30 수익률 절댓값 하한
ENTRY_M = 15 * 60 + 30
EXIT_M = 15 * 60 + 59
SL = 0.015           # 손절 폭 = 1R
# ─────────────────────────────────────────────────────


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    trades = []
    for d in days:
        b1 = by_day[d]
        morning = [b for b in b1 if M.et_min(b[0])[1] < ENTRY_M]
        day_open = [b for b in b1 if M.et_min(b[0])[1] == M.OPEN_M]
        ent = [b for b in b1 if M.et_min(b[0])[1] == ENTRY_M]
        if not morning or not day_open or not ent:
            continue
        ret = morning[-1][4] / day_open[0][1] - 1          # 15:29 종가 기준(진입 전 완성된 봉만)
        if abs(ret) < THRESH:
            continue
        side = 1 if ret > 0 else -1
        t_in = ent[0][0]
        w = base_w.get(d)
        if w and t_in < w[1] and w[0] < t_in + timedelta(minutes=30):
            continue                                       # ② 보유 중
        e = ent[0][1]
        stop = e * (1 - side * SL)
        xp, tx = None, None
        for t, o, h, l, c, v in b1:
            mm = M.et_min(t)[1]
            if t < t_in or mm > EXIT_M:
                continue
            if (l <= stop) if side > 0 else (h >= stop):
                xp, tx = stop, t
                break
            xp, tx = c, t
        if xp is None:
            continue
        R = (side * (xp / e - 1) - M.RULE["cost"]) / SL
        trades.append(dict(date=d, R=R, side=side, why="손절" if tx and xp == stop else "마감청산", sd=SL, t_in=t_in, t_out=tx))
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
