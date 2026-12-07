# -*- coding: utf-8 -*-
"""
h022_b2_trail — 트랙 B: ② 진입 그대로 + 트레일링(+1.5R 도달 뒤 손절을 최고가 −1R 로 따라 올림), 익절 +3% 유지

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.

1R = 진입가 대비 손절 폭(sd). 트레일 손절선은 '직전 봉까지의 최고가(숏은 최저가) − 1R'. 같은 봉 안에서는 갱신 전 손절선으로 판정(손절 우선).
사후 착시 위험: 낮음(큐 B2 에 미리 적힌 값). 트레일링은 승률을 올리기보다 내릴 가능성이 큼(작은 이익이 본전 근처에서 잘림).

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
TP = 0.03            # 익절 (+3%) 유지
TRAIL_ARM_R = 1.5    # 이익이 이 R 에 도달하면 트레일 시작
TRAIL_DIST_R = 1.0   # 최고가에서 이 R 만큼 아래로 손절선을 따라 올림
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    return M.pull_at(b5, vw, i, side)


def sim(b1, t_entry, side, sd):
    """② 와 같은 계산(손절 먼저) + 트레일링. 반환: (상태, e, R, 청산시각, 사유)"""
    after = [b for b in b1 if b[0] >= t_entry]
    if not after or (after[0][0] - t_entry) >= timedelta(minutes=2):
        return ("wait", None, None, None, None)
    e = after[0][1]
    stop, tgt = e * (1 - side * sd), e * (1 + side * TP)
    end = t_entry + timedelta(minutes=HOLD_MIN)
    best, armed, last = e, False, None
    for t, o, h, l, c, v in after:
        if t >= end:
            break
        last = (t, c)
        if (l <= stop) if side > 0 else (h >= stop):
            return ("closed", e, (side * (stop / e - 1) - M.RULE["cost"]) / sd, t, "트레일손절" if armed else "손절")
        if (h >= tgt) if side > 0 else (l <= tgt):
            return ("closed", e, (TP - M.RULE["cost"]) / sd, t, "익절")
        best = max(best, h) if side > 0 else min(best, l)
        if (best / e - 1) * side >= TRAIL_ARM_R * sd:
            armed = True
        if armed:
            new = best - side * TRAIL_DIST_R * sd * e
            stop = max(stop, new) if side > 0 else min(stop, new)
    if last:
        return ("closed", e, (side * (last[1] / e - 1) - M.RULE["cost"]) / sd, last[0], "2시간 청산")
    return ("wait", None, None, None, None)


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
                st, e, R, tx, why = sim(b1, t_entry, side, sd)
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
