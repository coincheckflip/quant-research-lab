# -*- coding: utf-8 -*-
"""
h015_d4_market_confirm — 시가 대비 1.5% 로 완화 + QQQ·NVDA 도 VWAP 같은 편일 때만 + 익절 +2%

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.

이 템플릿은 그대로 두면 ② 를 똑같이 재현한다 (찾기 기간 61회 승률 57% +0.35R).
새 가설은 이 파일을 복사해 signal() 과 상수만 바꾼다.

실행
  python research/tests/hNNN_x.py --period smoke   # 잠그기 전 오류 확인 (판정 없음)
  python research/harness.py lock research/tests/hNNN_x.py "설명"
  python research/tests/hNNN_x.py                  # 찾기(disc) 판정
  python research/tests/hNNN_x.py --period hold    # 찾기 통과한 경우만
"""
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H  # noqa: E402

M = H.M

# ── 고정 값 ────────────────────────────────────────────
TP = 0.02            # 익절 (+2%)  (② 는 3%)
MOVE = 0.015         # 추세 문턱 (② 는 2%)
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


_mk = {}


def mkt(sym, day):
    """다른 종목 그날 정규장 5분봉 → {봉 시작 분: (종가, VWAP)}. 방금 완성된 봉까지의 값만 쓴다."""
    k = (sym, day)
    if k not in _mk:
        by, _ = H.all_days(sym)
        if day not in by:
            _mk[k] = {}
        else:
            b = M.rth_5m(by[day], day)
            vw = M.vwap_series(b)
            _mk[k] = {x["m"]: (x["c"], v) for x, v in zip(b, vw)}
    return _mk[k]


def confirmed(b5, i, side, day):
    m = b5[i]["m"]
    for sym in ("QQQ", "NVDA"):
        q = mkt(sym, day).get(m)
        if q is None or (q[0] - q[1]) * side <= 0:
            return False
    return True


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    ref = M.pull_at(b5, vw, i, side, dict(M.RULE, move=MOVE))
    if ref is not None and confirmed(b5, i, side, day):
        return ref
    return None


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
                trades.append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd))
                busy_until, n_today = tx, n_today + 1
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
        H.judge(__file__, a.period, tr)
