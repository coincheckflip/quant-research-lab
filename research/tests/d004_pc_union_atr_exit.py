# -*- coding: utf-8 -*-
"""
d004_pc_union_atr_exit — d001 진입 + 손절·익절 폭을 그날 변동성(ATR)에 비례 (1.5~2.5% · +3% 를 ×0.7~1.6)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.
  왜: 확인 기간(7~9월)은 SOXL 변동성이 찾기 기간보다 컸다(ATR 중앙 12.1% vs 8.4%). 고정 1.5~2.5% 손절은
      변동성이 큰 날 잡음에 쉽게 털린다. 손절·익절을 그날 변동성에 맞추면 기간이 바뀌어도 같은 '크기'로 매매한다.
  반대 근거: 손절이 넓어지면 1R 당 수량이 줄어 같은 R 이라도 덜 움직이는 날엔 시간 청산이 늘 수 있다.
  착시 위험: 확인 기간 변동성이 컸다는 걸 알고 만든 가설(결과 R 이 아니라 변동성 숫자를 본 것).

트랙 D 템플릿. 그대로 두면 ② 를 재현한다 (full 87회 승률 55% +25.9R → 매매 수 부족으로 불통과가 정상).
새 가설은 이 파일을 복사해 signal() 과 상수만 바꾼다. 매매마다 sd·t_in·t_out 을 남긴다(이미 들어 있음).

실행
  python research/tests/hNNN_x.py --period smoke   # 잠그기 전 오류 확인 (판정 없음)
  python research/harness.py lock research/tests/hNNN_x.py "설명"
  python research/tests/hNNN_x.py                  # full 판정 (한 번만)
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
TP = 0.03            # 익절 (+3%)
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


A_S = 0.0841            # SOXL 찾기 기간 ATR 중앙값 (이 값 기준 1배)
R_LO, R_HI = 0.7, 1.6   # 배율 한도
_atr_cache = {}


def atr_ratio(day, by_day):
    """전일까지 20일(10일 이상) 평균 정규장 고저폭 ÷ 8.41%, 0.7~1.6 으로 자름. 모르면 1."""
    if day not in _atr_cache:
        prev = sorted(d for d in by_day if d < day)[-20:]
        rng = []
        for d in prev:
            b = by_day[d]
            if len(b) >= 300:
                rng.append((max(x[2] for x in b) - min(x[3] for x in b)) / b[0][1])
        _atr_cache[day] = min(R_HI, max(R_LO, (sum(rng) / len(rng)) / A_S)) if len(rng) >= 10 else 1.0
    return _atr_cache[day]


_pc_cache = {}


def prev_close(day, by_day):
    """전 거래일 정규장 마지막 1분봉 종가 (그날 아침에 이미 아는 값)"""
    if day not in _pc_cache:
        prev = [d for d in by_day if d < day]
        _pc_cache[day] = by_day[max(prev)][-1][4] if prev else None
    return _pc_cache[day]


def signal(b5, vw, i, side, day, by_day):
    """② (시가 대비 ±2%) 이거나, 같은 구조를 '전일 종가 대비 ±2%' 로 본 신호. 앞의 것이 먼저."""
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
                r = atr_ratio(d, by_day)
                if sd <= 0 or sd > SMAX * r:
                    continue                   # 손절 폭 초과 → 패스 (한도도 변동성 비례)
                sd = max(sd, SMIN * r)
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=TP * r, hold=HOLD_MIN)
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
