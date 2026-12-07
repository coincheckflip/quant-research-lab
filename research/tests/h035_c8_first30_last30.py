# -*- coding: utf-8 -*-
"""
h035_c8_first30_last30 — 트랙 C: 첫 30분 수익률 → 마지막 30분 (Gao 등 '장중 모멘텀' 연구 그대로). 09:30 시가 → 09:59 종가 수익률 절댓값 ≥ 1.5% 면 15:30 봉 시가에 같은 방향 진입, 15:59 종가 청산, 손절 1.5%.

[결과 보기 전에 고정한 값]
  r30 = 09:59 1분봉 종가 / 09:30 1분봉 시가 − 1. |r30| ≥ 1.5%. 진입 = 15:30 1분봉 시가, 청산 = 손절(−1.5%)선 또는 15:59 종가. ② 겹침 패스(사실상 없음).
  h023(C1: 09:30~15:30 전체 수익률)과 신호 정보가 다르다(첫 30분만). 15:30 이전에 완성된 값만 사용.

왜 통할 듯: 첫 30분 수익률이 마지막 30분 수익률을 예측한다는 논문(2015)이 ETF 에서 확인됐고, 레버리지 ETF 의 마감 리밸런싱이 같은 방향을 만든다.
왜 안 통할 듯: h023(전체 수익률 기준)이 t −2.9 로 음의 결과였다. 여기도 같은 마지막 30분이라 비용 0.15% 를 못 넘길 가능성이 높다.
사후 착시 위험: 중간 — h023 결과(같은 진입 시각, 신호 정보만 다름)를 아는 상태에서 만든 가설이다. 신호 정보가 다르고 문헌 근거가 있어 새 가설로 센다.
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
THRESH = 0.015
ENTRY_M = 15 * 60 + 30
EXIT_M = 15 * 60 + 59
SL = 0.015
# ─────────────────────────────────────────────────────


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    trades = []
    for d in days:
        b1 = by_day[d]
        first30 = [b for b in b1 if M.OPEN_M <= M.et_min(b[0])[1] < M.OPEN_M + 30]
        day_open = [b for b in b1 if M.et_min(b[0])[1] == M.OPEN_M]
        ent = [b for b in b1 if M.et_min(b[0])[1] == ENTRY_M]
        if not first30 or not day_open or not ent:
            continue
        r30 = first30[-1][4] / day_open[0][1] - 1
        if abs(r30) < THRESH:
            continue
        side = 1 if r30 > 0 else -1
        t_in = ent[0][0]
        w = base_w.get(d)
        if w and t_in < w[1] and w[0] < t_in + timedelta(minutes=30):
            continue
        e = ent[0][1]
        stop = e * (1 - side * SL)
        xp, tx, hit = None, None, False
        for t, o, h, l, c, v in b1:
            if t < t_in or M.et_min(t)[1] > EXIT_M:
                continue
            if (l <= stop) if side > 0 else (h >= stop):
                xp, tx, hit = stop, t, True
                break
            xp, tx = c, t
        if xp is None:
            continue
        R = (side * (xp / e - 1) - M.RULE["cost"]) / SL
        trades.append(dict(date=d, R=R, side=side, why="손절" if hit else "마감청산", m=ENTRY_M - M.OPEN_M, sd=SL, t_in=t_in, t_out=tx))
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
