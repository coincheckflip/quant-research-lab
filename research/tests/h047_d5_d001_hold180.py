# -*- coding: utf-8 -*-
"""
h047_d5_d001_hold180 — d001 진입 그대로, 시간 청산 2시간 → 3시간

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.
  왜 통할 것 같은가: 추세일 눌림 뒤 반등이 +3% 까지 가는 데 시간이 더 필요한 매매가 2시간에 잘려 나갈 수 있다. 시간 청산 매매의 평균이 양수라면 보유를 늘려 합계가 늘 수 있다.
  왜 안 통할 것 같은가: h030(60분+TP2.5%)은 짧게 한 쪽이었고, 보유를 늘리면 되돌림에 손절당할 확률도 같이 늘어난다. 신호가 최대 12:00 이므로 3시간 보유는 마감(15:55) 안에 끝나지만 후반으로 갈수록 추세가 약해진다.
  사후 착시 위험: 중간. 값 하나만 바꾼 변형(이웃 값). 신호 마지막 12:00 → 진입 12:05 + 180분 = 15:05 이라 15:55 강제 청산은 실제로 걸리지 않는다.

트랙 D. 챔피언 d001 대비 비교. 실행
  sh research/py.sh research/tests/h047_d5_d001_hold180.py --period smoke   # 잠그기 전 오류 확인 (판정 없음)
  python research/harness.py lock research/tests/h047_d5_d001_hold180.py "설명"
  sh research/py.sh research/tests/h047_d5_d001_hold180.py                  # full 판정 (한 번만)
"""
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H  # noqa: E402

M = H.M

TRACK = "D"          # 트랙 D(돈 기준) — period 는 full 하나

# ── 고정 값 ────────────────────────────────────────────
TP = 0.03            # 익절
HOLD_MIN = 180       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


_pc_cache = {}


def prev_close(day, by_day):
    """전 거래일 정규장 마지막 1분봉 종가 (그날 아침에 이미 아는 값)"""
    if day not in _pc_cache:
        prev = [d for d in by_day if d < day]
        _pc_cache[day] = by_day[max(prev)][-1][4] if prev else None
    return _pc_cache[day]


def signal(b5, vw, i, side, day, by_day):
    """d001 과 같음: ② 이거나 '전일 종가 대비 ±2%'. 앞의 것이 먼저."""
    ref = M.pull_at(b5, vw, i, side)
    if ref is not None:
        return ref
    pc = prev_close(day, by_day)
    if pc is None:
        return None
    return M.pull_at(b5, vw, i, side, dict(M.RULE, anchor="pc", pc=pc))


def run(by_day, days):
    trades = []
    for d in days:
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        used, busy_until, n_today = set(), None, 0
        for i in range(len(b5) - 1):
            if n_today >= MAX_PER_DAY:
                break
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
            if busy_until is not None and t_entry <= busy_until:
                continue                       # 포지션 하나만
            for side in (1, -1):
                if ONE_PER_SIDE and side in used:
                    continue
                ref = signal(b5, vw, i, side, d, by_day)
                if ref is None:
                    continue
                used.add(side)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                e0 = first[0][1]
                sd = (e0 - ref) / e0 if side > 0 else (ref - e0) / e0
                if sd <= 0 or sd > SMAX:
                    continue                   # 손절 폭 초과 → 패스 (② 와 같음)
                sd = max(sd, SMIN)
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=TP, hold=HOLD_MIN)
                if st != "closed":
                    continue
                trades.append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
                busy_until, n_today = tx, n_today + 1
                break
    return trades


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="full", choices=["smoke", "full"])
    a = ap.parse_args()
    if a.period != "smoke":
        H.guard(__file__)
    by_day, days = H.data(a.period)
    tr = run(by_day, days)
    if a.period == "smoke":
        print(f"smoke {len(days)}일 {len(tr)}회", [(str(t['date']), t['why'], round(t['R'], 2)) for t in tr])
    else:
        H.judge(__file__, a.period, tr, track=TRACK)
