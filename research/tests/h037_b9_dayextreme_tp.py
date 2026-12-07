# -*- coding: utf-8 -*-
"""
h037_b9_dayextreme_tp — 트랙 B: ② 진입 그대로 + 익절 = 당일 고점(숏은 저점) 재도달 거리(최소 1.5%·최대 3.5%)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.

익절 거리(진입가 대비) = clamp(방향×(신호 봉까지의 당일 최고가(숏은 최저가)/진입가 − 1), 1.5%, 3.5%). 손절·보유는 ② 와 같다.
왜 통할 듯: 추세일의 눌림 매매는 '직전 고점 재도달'이 가장 흔한 첫 목표다. 고정 % 가 아니라 구조(당일 고점)에 익절을 맞추면 이미 확인된 가격대까지만 기대해 승률이 오른다.
왜 안 통할 듯: 눌림이 얕으면 고점이 가까워 익절 1.5% 하한만 걸리고, 깊으면 3.5% 상한이라 목표가 멀다. 신호 봉까지의 고점은 과거 정보지만, 재도달 확률이 높다는 근거는 없다.
사후 착시 위험: 낮음(1.5%·3.5% 한계는 ② 의 최소/최대 손절 폭 1.5~2.5% 와 익절 3% 근처에서 단순히 정함).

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
TP_MIN, TP_MAX = 0.015, 0.035
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    return M.pull_at(b5, vw, i, side)


def tp_of(b5, i, side, e0):
    ext = max(x["h"] for x in b5[:i + 1]) if side > 0 else min(x["l"] for x in b5[:i + 1])
    return min(TP_MAX, max(TP_MIN, side * (ext / e0 - 1)))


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
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=tp_of(b5, i, side, e0), hold=HOLD_MIN)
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
