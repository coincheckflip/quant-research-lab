# -*- coding: utf-8 -*-
"""
h025_b3_voltp_clamp — 트랙 B: ② 진입 그대로 + 변동성 비례 익절(직전 20일 평균 일중 고저폭×0.35, 최소 +1.5%·최대 +4%)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.

익절 = clamp(0.35 × 직전 20거래일(최소 5일) 평균 (일중 고가−저가)/저가, 1.5%, 4%). 진입·손절·보유는 ② 와 같다.
왜 통할 듯: 변동성이 큰 달엔 +3% 가 너무 가깝고 작은 달엔 너무 멀다. 상태에 맞춘 익절이면 승률을 올리면서 큰 이익을 남긴다.
왜 안 통할 듯: h019(같은 아이디어, 상·하한 없음)가 뒤 절반에서 익절이 5% 로 멀어져 승률 44% 로 무너졌다. 상·하한(1.5~4%)은 그 실패를 알고 넣은 것이라 사후 보정 성격.
사후 착시 위험: 중간(큐 B3 에 값은 미리 있었지만 상·하한 4% 는 h019 실패 이후 정한 것).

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

TRACK = "B"          # "B"(② 다듬기) 또는 "C"(② 와 별개의 새 매매). CLAUDE.md 의 트랙 설명 참고

# ── 고정 값 ────────────────────────────────────────────
TP_K, TP_WIN, TP_MIN_DAYS = 0.35, 20, 5
TP_MIN, TP_MAX = 0.015, 0.04
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    return M.pull_at(b5, vw, i, side)


def vol_tp(day, by_day):
    prev = sorted(d for d in by_day if d < day)[-TP_WIN:]
    if len(prev) < TP_MIN_DAYS:
        return None
    rng = []
    for d in prev:
        hi, lo = max(x[2] for x in by_day[d]), min(x[3] for x in by_day[d])
        rng.append((hi - lo) / lo)
    return min(TP_MAX, max(TP_MIN, TP_K * sum(rng) / len(rng)))


def run(by_day, days):
    trades = []
    for d in days:
        b1 = by_day[d]
        tp_d = vol_tp(d, by_day)
        if tp_d is None:
            continue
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
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=tp_d, hold=HOLD_MIN)
                if st != "closed":
                    continue
                trades.append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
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
        H.judge(__file__, a.period, tr, track=TRACK)
