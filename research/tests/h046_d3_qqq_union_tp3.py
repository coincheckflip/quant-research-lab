# -*- coding: utf-8 -*-
"""
h046_d3_qqq_union_tp3 — d001 ∪ 'QQQ 동반 추세일'(SOXL 시가 대비 ±1.5% 이고 QQQ 도 같은 방향 시가 대비 ±0.5%↑) 의 ② 눌림

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.
  왜 통할 것 같은가: SOXL 이 혼자 움직인 날보다 시장(QQQ)이 같이 간 날의 추세가 더 오래 간다. 시가 대비 문턱을 1.5% 로 낮추되 QQQ 동의를 요구하면 ② 가 못 잡는 '시장 동반 완만한 추세일'을 질을 유지하며 더할 수 있다.
  왜 안 통할 것 같은가: 문턱을 낮추면 추세가 약한 날의 눌림이 늘어 승률이 떨어진다(h003·h005 계열). QQQ 동의가 SOXL 의 움직임과 중복 정보라 거름망 역할을 못 할 수 있다. 이전 x001 은 QQQ 를 '매매 종목'으로 시험했지 거름망으로는 안 썼다.
  사후 착시 위험: 중간. 문턱 1.5%·0.5% 는 결과 전에 고정. QQQ 5분봉은 SOXL 신호 봉과 같은 시작 분의 완성 봉만 쓴다(미래 정보 없음).

트랙 D. 챔피언 d001 대비 비교. 실행
  sh research/py.sh research/tests/h046_d3_qqq_union_tp3.py --period smoke   # 잠그기 전 오류 확인 (판정 없음)
  python research/harness.py lock research/tests/h046_d3_qqq_union_tp3.py "설명"
  sh research/py.sh research/tests/h046_d3_qqq_union_tp3.py                  # full 판정 (한 번만)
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
MAX_PER_DAY = 1      # 하루 최대 매매 수
ONE_PER_SIDE = True  # 방향별 첫 신호만
SOXL_MOVE = 0.015    # SOXL 시가 대비 (QQQ 동반일 신호용)
QQQ_MOVE = 0.005     # QQQ 가 같은 방향 시가 대비 이만큼 이상
# ─────────────────────────────────────────────────────


_pc_cache = {}


def prev_close(day, by_day):
    """전 거래일 정규장 마지막 1분봉 종가 (그날 아침에 이미 아는 값)"""
    if day not in _pc_cache:
        prev = [d for d in by_day if d < day]
        _pc_cache[day] = by_day[max(prev)][-1][4] if prev else None
    return _pc_cache[day]


_q_cache = {}


def qqq_bar(day, m):
    """QQQ 5분봉 중 시작 분(m)이 같은 완성 봉과 그날 QQQ 시가. 없으면 (None, None)."""
    if day not in _q_cache:
        qby, _ = H.all_days("QQQ")
        if day in qby:
            q5 = M.rth_5m(qby[day], day)
            _q_cache[day] = ({b["m"]: b for b in q5}, q5[0]["o"] if q5 else None)
        else:
            _q_cache[day] = ({}, None)
    bars, o = _q_cache[day]
    return bars.get(m), o


def signal(b5, vw, i, side, day, by_day):
    """d001 신호(② → 전일 종가 ±2%) 먼저, 아니면 SOXL ±1.5% & QQQ 같은 방향 ±0.5% 인 ② 눌림."""
    ref = M.pull_at(b5, vw, i, side)
    if ref is not None:
        return ref
    pc = prev_close(day, by_day)
    if pc is not None:
        ref = M.pull_at(b5, vw, i, side, dict(M.RULE, anchor="pc", pc=pc))
        if ref is not None:
            return ref
    qb, qo = qqq_bar(day, b5[i]["m"])
    if qb is None or not qo or (qb["c"] / qo - 1) * side < QQQ_MOVE:
        return None
    return M.pull_at(b5, vw, i, side, dict(M.RULE, move=SOXL_MOVE))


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
