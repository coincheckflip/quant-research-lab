# -*- coding: utf-8 -*-
"""
h028_c4_crash_pm_bounce — 트랙 C: 급락일 오후 평균회귀. 그날 시가 대비 −6% 이하를 한 번이라도 찍은 날, 14:00 이후 처음으로 VWAP 위에서 마감한 5분봉 다음 봉 시가에 롱, 익절 +2%, 15:55 청산.

[결과 보기 전에 고정한 값]
  급락 조건: 신호 봉까지 완성된 5분봉 중 저점이 09:30 시가 × (1−6%) 이하였던 적이 있음(미래 아님).
  신호 봉: 시작 14:00~15:15(개장 후 270~345분) 5분봉 중 첫 번째로 종가 > VWAP 인 봉. 진입 = 다음 봉 시가. 롱만.
  손절 = 진입가 −2.0% 고정(큐에 값이 없어 새로 정함: ② 손절 폭 중간). 익절 +2%. 15:55 1분봉 종가 강제 청산. 하루 1회.
  ② 보유 시간과 겹치면 패스(② 는 늦어도 14:05 에 끝남).

왜 통할 듯: 하루 −6% 급락 뒤 오후에 VWAP 를 되찾는 건 투매가 끝났다는 신호이고, 레버리지 ETF 는 급락 뒤 반등이 크다.
왜 안 통할 듯: 하락 추세가 이어지는 날(바닥 못 찾는 날)에 칼날을 잡는다. 급락 −6% 는 187일에 몇 번 안 돼 매매 수가 31회에 못 미칠 가능성이 크다.
사후 착시 위험: 낮음(큐 C4 값 그대로, 손절 2% 와 시각 상한 15:15 만 새로 정함).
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
DROP = 0.06
T0, T1 = 270, 345         # 신호 봉 시작(개장 후 분) 14:00~15:15
TP = 0.02
SL = 0.02
EXIT_M = 15 * 60 + 55
# ─────────────────────────────────────────────────────


def _period(days):
    return "hold" if days and days[0] >= date(2026, 7, 1) else "disc"


def sim(b1, t_entry, side, sd):
    after = [b for b in b1 if b[0] >= t_entry]
    if not after or (after[0][0] - t_entry) >= timedelta(minutes=2):
        return None
    e = after[0][1]
    stop, tgt = e * (1 - side * sd), e * (1 + side * TP)
    last = None
    for t, o, h, l, c, v in after:
        if M.et_min(t)[1] > EXIT_M:
            break
        last = (t, c)
        if (l <= stop) if side > 0 else (h >= stop):
            return (e, (-sd - M.RULE["cost"]) / sd, t, "손절")
        if (h >= tgt) if side > 0 else (l <= tgt):
            return (e, (TP - M.RULE["cost"]) / sd, t, "익절")
    if last:
        return (e, (side * (last[1] / e - 1) - M.RULE["cost"]) / sd, last[0], "마감청산")
    return None


def run(by_day, days):
    base_w = H.base_windows(_period(days))
    trades = []
    for d in days:
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        if len(b5) < 3:
            continue
        vw = M.vwap_series(b5)
        w = base_w.get(d)
        o0 = b5[0]["o"]
        low_so_far = float("inf")
        for i in range(len(b5) - 1):
            b = b5[i]
            low_so_far = min(low_so_far, b["l"])
            if b["m"] < T0 or b["m"] > T1:
                continue
            if low_so_far > o0 * (1 - DROP):
                continue
            if not (b["c"] > vw[i]):
                continue
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b["m"] + 5)).astimezone(M.UTC)
            if w and t_entry < w[1] and w[0] < t_entry + timedelta(minutes=120):
                break
            r = sim(b1, t_entry, 1, SL)
            if r is not None:
                e, R, tx, why = r
                trades.append(dict(date=d, R=R, side=1, why=why, m=b["m"], sd=SL, t_in=t_entry, t_out=tx))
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
