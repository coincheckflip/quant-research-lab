# -*- coding: utf-8 -*-
"""
h019_b4_voltp_a1_d3 — h017 진입(하루 2회 + ② ∪ 전일 고저 지지) + 변동성 비례 익절(직전 20일 평균 일중 고저폭 × 0.35)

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
TP_K = 0.35          # 익절 = 직전 TP_WIN 일 평균 일중 (고가-저가)/저가 × TP_K
TP_WIN = 20
TP_MIN_DAYS = 5      # 직전 거래일이 이만큼 안 되면 그날은 매매 안 함
LV_TOUCH = 0.005     # 눌림 봉이 전일 고가(저가) ±0.5% 이내까지 되돌아옴
LV_ABOVE_BARS = 2    # 직전 이 봉 수의 종가가 모두 전일 고가 위(롱)
MOVE = 0.02          # 추세일 조건 (눌림 봉 종가 기준, ② 와 같음)
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 2      # 하루 최대 매매 수
ONE_PER_SIDE = False # 방향별 첫 신호만 → 해제
# ─────────────────────────────────────────────────────


def prev_levels(day, by_day):
    prev = [d for d in by_day if d < day]
    if not prev:
        return None
    pb = by_day[max(prev)]
    return max(x[2] for x in pb), min(x[3] for x in pb)    # 전일 정규장 고가·저가


def level_pull(b5, i, side, lv):
    b = b5[i]
    if lv is None or i < LV_ABOVE_BARS or b["m"] < M.RULE["t0"] or b["m"] > M.RULE["t1"]:
        return None
    if (b["c"] / b5[0]["o"] - 1) * side < MOVE:
        return None
    L = lv[0] if side > 0 else lv[1]
    if not all((b5[k]["c"] - L) * side > 0 for k in range(i - LV_ABOVE_BARS, i)):
        return None
    touched = b["l"] <= L * (1 + LV_TOUCH) if side > 0 else b["h"] >= L * (1 - LV_TOUCH)
    if touched and (b["c"] - L) * side > 0 and (b["c"] - b["o"]) * side > 0:
        return b["l"] if side > 0 else b["h"]
    return None


def vol_tp(day, by_day):
    prev = sorted(d for d in by_day if d < day)[-TP_WIN:]
    if len(prev) < TP_MIN_DAYS:
        return None
    rng = []
    for d in prev:
        hi, lo = max(x[2] for x in by_day[d]), min(x[3] for x in by_day[d])
        rng.append((hi - lo) / lo)
    return TP_K * sum(rng) / len(rng)


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    ref = M.pull_at(b5, vw, i, side)
    if ref is not None:
        return ref
    return level_pull(b5, i, side, prev_levels(day, by_day))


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
                tp = vol_tp(d, by_day)
                if tp is None:
                    continue
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=tp, hold=HOLD_MIN)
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
