# -*- coding: utf-8 -*-
"""
h013_d2_bb_mid_union — ② ∪ 추세일(시가 대비 ±2%) 5분봉 BB(20) 중심선 눌림 + 익절 +2% (하루 1회, 먼저 나온 신호)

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
BB_N = 20            # 중심선(단순이동평균) 봉 수 (전날 봉부터 이어서)
BB_TOUCH = 0.003     # 눌림 봉 저가(롱)가 중심선 +0.3% 이내까지 내려옴
BB_TREND_BARS = 2    # 직전 이 봉 수의 종가가 모두 중심선 위(롱)
MOVE = 0.02          # 추세일 조건 (눌림 봉 종가 기준, ② 와 같음)
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


_sma_cache = {}


def sma_series(day, b5, by_day):
    """전날 정규장 5분봉 종가부터 이어서 계산한 BB_N 봉 단순이동평균. 값[k] 는 b5[k] 종가까지만 쓴다."""
    if day in _sma_cache:
        return _sma_cache[day]
    prev = [d for d in by_day if d < day]
    closes = [b["c"] for b in M.rth_5m(by_day[max(prev)], max(prev))] if prev else []
    n0 = len(closes)
    closes = closes + [b["c"] for b in b5]
    out = [None if k + 1 < BB_N else sum(closes[k + 1 - BB_N:k + 1]) / BB_N for k in range(len(closes))]
    _sma_cache[day] = out[n0:]
    return _sma_cache[day]


def bb_pull(b5, i, side, ma):
    b = b5[i]
    if i < BB_TREND_BARS or b["m"] < M.RULE["t0"] or b["m"] > M.RULE["t1"] or ma[i] is None:
        return None
    if (b["c"] / b5[0]["o"] - 1) * side < MOVE:
        return None
    if not all(ma[k] is not None and (b5[k]["c"] - ma[k]) * side > 0 for k in range(i - BB_TREND_BARS, i)):
        return None
    touched = b["l"] <= ma[i] * (1 + BB_TOUCH) if side > 0 else b["h"] >= ma[i] * (1 - BB_TOUCH)
    if touched and (b["c"] - ma[i]) * side > 0 and (b["c"] - b["o"]) * side > 0:
        return b["l"] if side > 0 else b["h"]
    return None


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    ref = M.pull_at(b5, vw, i, side)
    if ref is not None:
        return ref
    return bb_pull(b5, i, side, sma_series(day, b5, by_day))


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
