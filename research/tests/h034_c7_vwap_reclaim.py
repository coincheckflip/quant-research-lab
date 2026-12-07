# -*- coding: utf-8 -*-
"""
h034_c7_vwap_reclaim — 트랙 C: 추세일 VWAP '가짜 이탈' 되찾기. 하루 한 번이라도 시가 대비 ±2% 도달한 날, 직전 봉이 VWAP 를 반대로 이탈 마감했다가 이번 봉이 VWAP 를 되찾아 마감(추세 방향 봉)하면 추세 방향 진입.

[결과 보기 전에 고정한 값]
  롱 신호 봉 i (시작 10:00~12:00 = 개장 후 30~150분):
    - 신호 봉까지 완성된 5분봉 중 고가가 시가×1.02 이상인 적이 있음(추세일, 최고점 기준 — ② 와 달리 '지금 위치' 가 아니라 '한 번이라도')
    - 직전 봉(i−1) 종가 < VWAP[i−1] (VWAP 아래 마감 = 이탈)
    - 이번 봉 i 종가 > VWAP[i] 이고 양봉(종가>시가)  (되찾기)
  숏은 대칭(저가가 시가×0.98 이하였음, 직전 봉 VWAP 위 마감, 이번 봉 VWAP 아래 마감 음봉).
  손절 기준가 = min(직전 봉 저점, 이번 봉 저점) (숏은 max 고점), ② 와 같은 폭 규칙(2.5% 초과면 패스, 1.5% 미만이면 1.5%).
  진입 = 다음 봉 시가, 익절 +2%, 보유 120분. 방향별 하루 1회, 하루 최대 1회(포지션 하나). ② 보유와 겹치면 패스.

왜 통할 듯: ② 는 VWAP 위에 3봉 머문 뒤 '살짝 닿은' 눌림만 본다. VWAP 를 잠깐 깨고 되찾는 가짜 이탈(스탑 사냥)은 반대쪽 손절을 털고 가는 전형적 추세 재개 패턴이라 별개의 기회다.
왜 안 통할 듯: VWAP 를 진짜로 깨는 추세 반전의 시작과 가짜 이탈을 구분하지 못한다. 이전 연구에서 쌍바닥·지지선류가 단독으로 안 통했다.
사후 착시 위험: 낮음(처음 정한 값, 결과 안 봄).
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
MOVE = 0.02
T0, T1 = 30, 150
TP = 0.02
SMIN, SMAX = 0.015, 0.025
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
        w = base_w.get(d)
        o0 = b5[0]["o"]
        hi = lo = None
        done = False
        for i in range(len(b5) - 1):
            b = b5[i]
            hi = b["h"] if hi is None else max(hi, b["h"])
            lo = b["l"] if lo is None else min(lo, b["l"])
            if done or i < 1 or b["m"] < T0 or b["m"] > T1:
                continue
            for side in (1, -1):
                if side > 0 and hi < o0 * (1 + MOVE):
                    continue
                if side < 0 and lo > o0 * (1 - MOVE):
                    continue
                p = b5[i - 1]
                if (p["c"] - vw[i - 1]) * side >= 0:
                    continue                  # 직전 봉이 VWAP 반대쪽 마감이어야 함
                if not ((b["c"] - vw[i]) * side > 0 and (b["c"] - b["o"]) * side > 0):
                    continue
                ref = min(p["l"], b["l"]) if side > 0 else max(p["h"], b["h"])
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                           + timedelta(minutes=M.OPEN_M + b["m"] + 5)).astimezone(M.UTC)
                first = [x for x in b1 if x[0] >= t_entry]
                if not first:
                    continue
                e0 = first[0][1]
                sd = (e0 - ref) / e0 if side > 0 else (ref - e0) / e0
                if sd <= 0 or sd > SMAX:
                    continue
                sd = max(sd, SMIN)
                if w and t_entry < w[1] and w[0] < t_entry + timedelta(minutes=HOLD_MIN):
                    continue
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=TP, hold=HOLD_MIN)
                if st != "closed":
                    continue
                trades.append(dict(date=d, R=R, side=side, why=why, m=b["m"], sd=sd, t_in=t_entry, t_out=tx))
                done = True                   # 하루 1회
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
