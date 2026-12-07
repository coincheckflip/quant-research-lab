# -*- coding: utf-8 -*-
"""
h004_d1_rsi_union — ② 신호 ∪ "추세일 RSI(14, 5분봉) 40 회복" 신호 (하루 1회, 먼저 나온 신호)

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
TP = 0.03            # 익절 (+3%)
RSI_N = 14           # 5분봉 RSI 기간 (전날 봉부터 이어서 계산)
RSI_LEVEL = 40       # 롱: 이 아래였다가 다시 위로 / 숏: 100-이 값 위였다가 다시 아래로
DIP_BARS = 6         # 손절 기준 = 최근 이 봉 수의 저점(롱)·고점(숏)
MOVE = 0.02          # 추세일 조건: 방금 완성한 봉 종가가 그날 시가 대비 ±2% 이상
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


_rsi_cache = {}


def rsi_series(day, b5, by_day):
    """전날 정규장 5분봉 종가부터 이어서 계산한 Wilder RSI. 값[k] 는 b5[k] 종가까지만 쓴다."""
    if day in _rsi_cache:
        return _rsi_cache[day]
    prev = [d for d in by_day if d < day]
    closes = []
    if prev:
        pd_ = max(prev)
        closes = [b["c"] for b in M.rth_5m(by_day[pd_], pd_)]
    n0 = len(closes)
    closes = closes + [b["c"] for b in b5]
    out, ag, al = [], None, None
    for k, c in enumerate(closes):
        if k == 0:
            out.append(None)
            continue
        ch = c - closes[k - 1]
        g, l = max(ch, 0.0), max(-ch, 0.0)
        if k <= RSI_N:
            ag = (ag or 0.0) + g / RSI_N
            al = (al or 0.0) + l / RSI_N
            out.append(None if k < RSI_N else (100.0 if al == 0 else 100 - 100 / (1 + ag / al)))
        else:
            ag = (ag * (RSI_N - 1) + g) / RSI_N
            al = (al * (RSI_N - 1) + l) / RSI_N
            out.append(100.0 if al == 0 else 100 - 100 / (1 + ag / al))
    _rsi_cache[day] = out[n0:]
    return _rsi_cache[day]


def rsi_pull(b5, i, side, rs):
    if i < DIP_BARS or b5[i]["m"] < M.RULE["t0"] or b5[i]["m"] > M.RULE["t1"]:
        return None
    if rs[i] is None or rs[i - 1] is None:
        return None
    b = b5[i]
    if (b["c"] / b5[0]["o"] - 1) * side < MOVE or (b["c"] - b["o"]) * side <= 0:
        return None
    lvl = RSI_LEVEL if side > 0 else 100 - RSI_LEVEL
    if side > 0 and not (rs[i - 1] < lvl <= rs[i]):
        return None
    if side < 0 and not (rs[i - 1] > lvl >= rs[i]):
        return None
    win = b5[i - DIP_BARS + 1:i + 1]
    return min(x["l"] for x in win) if side > 0 else max(x["h"] for x in win)


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    ref = M.pull_at(b5, vw, i, side)
    if ref is not None:
        return ref
    return rsi_pull(b5, i, side, rsi_series(day, b5, by_day))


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
