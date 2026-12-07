# -*- coding: utf-8 -*-
"""
h048_d6_reentry_after_stop — d001 + 첫 매매가 손절로 끝난 날, 그 뒤 반대 방향 신호(d001 과 같은 신호)로 한 번 더 진입 (하루 최대 2회)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.
  왜 통할 것 같은가: 추세일에 눌림 롱이 손절당했다면 방향이 반대로 바뀐 날일 수 있고, 그때 나오는 반대 방향 눌림(숏)은 하루 안의 반전을 잡는다. d003(하루 2회, 방향 제한 없음) 추가분이 +0.06R 로 약했던 건 같은 방향 재진입까지 섞인 탓일 수 있다.
  왜 안 통할 것 같은가: 반대 방향 신호는 같은 날 ±2% 를 양쪽으로 찍은 날이어야 해서 매우 드물다(②는 방향별 하루 한 번만). 손절 뒤 재진입은 변동성 큰 날의 노이즈일 수 있다. h001(두 번째 신호 허용)이 불통과였다.
  사후 착시 위험: 중간. d003·h001 결과를 이미 알고 있다. 조건을 '손절 뒤 + 반대 방향'으로 좁힌 것은 사전 가설이지 결과를 보고 쪼갠 게 아니다(결과 전에 고정).

트랙 D. 챔피언 d001 대비 비교. 실행
  sh research/py.sh research/tests/h048_d6_reentry_after_stop.py --period smoke   # 잠그기 전 오류 확인 (판정 없음)
  python research/harness.py lock research/tests/h048_d6_reentry_after_stop.py "설명"
  sh research/py.sh research/tests/h048_d6_reentry_after_stop.py                  # full 판정 (한 번만)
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
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 2      # 하루 최대 매매 수 (두 번째는 첫 매매 손절 + 반대 방향일 때만)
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
        used, busy_until, n_today, first_side, first_why = set(), None, 0, 0, ""
        for i in range(len(b5) - 1):
            if n_today >= MAX_PER_DAY:
                break
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
            if busy_until is not None and t_entry <= busy_until:
                continue                       # 포지션 하나만
            if n_today == 1 and first_why != "손절":
                break                          # 재진입은 첫 매매가 손절로 끝난 날만
            for side in (1, -1):
                if n_today == 1 and side != -first_side:
                    continue                   # 재진입은 첫 매매의 반대 방향만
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
                    continue
                sd = max(sd, SMIN)
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=TP, hold=HOLD_MIN)
                if st != "closed":
                    continue
                trades.append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
                if n_today == 0:
                    first_side, first_why = side, why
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
