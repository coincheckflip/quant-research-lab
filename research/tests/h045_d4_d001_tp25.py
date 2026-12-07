# -*- coding: utf-8 -*-
"""
h045_d4_d001_tp25 — d001 (② ∪ 전일 종가 ±2%) 진입 그대로, 익절만 +3% → +2.5%

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.
  왜 통할 것 같은가: d001 의 추가분(33회 +0.22R)은 익절 +3% 에 못 닿고 시간 청산으로 끝나는 경우가 많다고 봤다. 익절을 가깝게 하면 승률이 올라 평균은 R 단위로 비슷하게 유지되며 합계가 늘 수 있다. h021(② + TP 2.5%)은 합계가 줄었으나 그건 ② 매매 기준이었다.
  왜 안 통할 것 같은가: h021(②+TP2.5%)에서 합계 R 이 −5.4R(+20.5 vs +25.9) 줄었다. 승률 상승보다 큰 수익 매매를 잘라 먹는 효과가 더 클 가능성이 높다. d001 에서도 같을 수 있다.
  사후 착시 위험: 중간. 익절 값 하나만 바꾼 변형이라 이웃 값 점검에 가깝다. h021 결과(②에서 안 좋았음)를 이미 알고 있다.

트랙 D. 챔피언 d001 대비 비교. 실행
  sh research/py.sh research/tests/h045_d4_d001_tp25.py --period smoke   # 잠그기 전 오류 확인 (판정 없음)
  python research/harness.py lock research/tests/h045_d4_d001_tp25.py "설명"
  sh research/py.sh research/tests/h045_d4_d001_tp25.py                  # full 판정 (한 번만)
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
TP = 0.025            # 익절
HOLD_MIN = 120       # 보유 시간(분)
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
    """② (시가 대비 ±2%) 이거나 '전일 종가 대비 ±2%'. 앞의 것이 먼저. (d001 과 같음)"""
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
