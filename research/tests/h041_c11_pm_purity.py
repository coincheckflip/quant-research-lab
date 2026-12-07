# -*- coding: utf-8 -*-
"""
h041_c11_pm_purity — 트랙 C: 오후 'VWAP 순수 추세' 지속. 14:30 직전 12개(1시간) 5분봉 종가가 모두 VWAP 같은 편이고 시가 대비 ±1.5% 이상이면 14:30 시가에 그 방향 진입, 15:55 종가 청산, 손절 1.5%.

[결과 보기 전에 고정한 값]
  마지막으로 완성된 5분봉 = 14:25 시작 봉(14:30 직전). 그 봉부터 거꾸로 12개(13:30~14:30)의 종가가 모두 VWAP 위(롱) 또는 모두 아래(숏).
  시가 대비: 롱은 마지막 봉 종가/09:30 시가 − 1 ≥ +1.5%, 숏은 ≤ −1.5%.
  진입 = 14:30 1분봉 시가. 손절 −1.5%(선 닿으면 손절가), 익절 없음, 15:55 1분봉 종가 청산. 하루 1회. ② 는 늦어도 14:05 에 끝나 겹치지 않음(겹치면 패스).

왜 통할 듯: ② 의 핵심은 'VWAP 를 한 번도 안 깬 추세'(h034 에서 이탈 후 되찾기는 음)다. 오후에도 1시간 내내 VWAP 를 지킨 날은 추세가 깨끗해서 마감까지 이어질 수 있다(마감 모멘텀 h023·h035 는 이 순수도 조건이 없었다).
왜 안 통할 듯: 마지막 구간은 비용 0.15% 에 비해 기대 수익이 작고, h023 계열이 모두 음이었다. 오후에 이미 길게 간 추세는 소진일 수 있다.
사후 착시 위험: 중간 — h034 결과(순수도가 핵심)를 보고 만든 가설. 값은 처음 정한 값.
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
N_BARS = 12
MOVE = 0.015
ENTRY_M = 15 * 60 - 30 + 0   # 14:30
EXIT_M = 15 * 60 + 55
SL = 0.015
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
        k = (ENTRY_M - M.OPEN_M) // 5 - 1          # 마지막으로 완성된 5분봉 번호(14:25 시작)
        if k >= len(b5) or k < N_BARS or b5[k]["m"] != ENTRY_M - M.OPEN_M - 5:
            continue
        rng = range(k - N_BARS + 1, k + 1)
        if all(b5[j]["c"] > vw[j] for j in rng):
            side = 1
        elif all(b5[j]["c"] < vw[j] for j in rng):
            side = -1
        else:
            continue
        if (b5[k]["c"] / b5[0]["o"] - 1) * side < MOVE:
            continue
        ent = [b for b in b1 if M.et_min(b[0])[1] == ENTRY_M]
        if not ent:
            continue
        t_in, e = ent[0][0], ent[0][1]
        w = base_w.get(d)
        if w and t_in < w[1] and w[0] < t_in + timedelta(minutes=60):
            continue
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
