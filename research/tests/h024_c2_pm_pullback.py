# -*- coding: utf-8 -*-
"""
h024_c2_pm_pullback — 트랙 C: ② 구조(추세일 VWAP 눌림 반등)를 오후 14:15~15:15 눌림 봉에 적용. 시가 대비 ±3%, 익절 +2%, 15:55 강제 청산.

[결과 보기 전에 고정한 값]
  ② 의 pull_at 규칙에서 바꾼 것: 신호 봉 시작 14:15~15:15(개장 후 285~345분), 시가 대비 move = 3%.
  나머지는 ② 그대로: 직전 3봉 종가 VWAP 위(아래), 눌림 봉이 VWAP+0.3% 이내까지 닿고 VWAP 위 양봉(숏은 반대) 마감,
  손절 = 눌림 봉 저점(고점) 1.5~2.5% (넘으면 패스), 방향별 하루 1회·하루 매매 1회.
  익절 +2%, 15:55 봉 종가 강제 청산(그 전 손절·익절 먼저). ② 매매와 시간이 겹치면 진입 안 함.

왜 통할 듯: 오후 장에 이미 시가 대비 3% 간 추세 방향은 오전의 ② 신호와 같은 구조(VWAP 가 지지선)인데, ② 가 12시 이후를 안 보므로 별개 기회다. 수익 목표를 가깝게 해 승률을 올린다.
왜 안 통할 듯: 12시 이후 확장은 이전 연구(h002 14:00 연장, 12시 이후 신호 승률 20%)에서 나빴다. 오후엔 VWAP 가 이미 하루 평균 쪽으로 눌려 있어 지지 의미가 약하고, 마감 동시호가 변동이 크다.
사후 착시 위험: 낮음(큐 C2 에 미리 적힌 값). 단 h002 결과(12시 이후 불량)를 아는 상태.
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
T0, T1 = 285, 345         # 신호 봉 시작 14:15 ~ 15:15 (개장 09:30 기준 분)
MOVE = 0.03
TP = 0.02
SMIN, SMAX = 0.015, 0.025
EXIT_M = 15 * 60 + 55     # 15:55 봉 종가 강제 청산
MAX_PER_DAY = 1
# ─────────────────────────────────────────────────────

RULE = dict(M.RULE, t0=T0, t1=T1, move=MOVE)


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
        vw = M.vwap_series(b5)
        used, n_today = set(), 0
        w = base_w.get(d)
        for i in range(len(b5) - 1):
            if n_today >= MAX_PER_DAY:
                break
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
            if w and t_entry < w[1] and w[0] < t_entry + timedelta(minutes=120):
                continue                       # ② 보유 중이거나 ② 가 곧 진입할 시간
            for side in (1, -1):
                if side in used:
                    continue
                ref = M.pull_at(b5, vw, i, side, RULE)
                if ref is None:
                    continue
                used.add(side)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                e0 = first[0][1]
                sd = (e0 - ref) / e0 if side > 0 else (ref - e0) / e0
                if sd <= 0 or sd > SMAX:
                    continue
                sd = max(sd, SMIN)
                r = sim(b1, t_entry, side, sd)
                if r is None:
                    continue
                e, R, tx, why = r
                trades.append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
                n_today += 1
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
