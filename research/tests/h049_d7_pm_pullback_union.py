# -*- coding: utf-8 -*-
"""
h049_d7_pm_pullback_union — d001 + 오후(14:00~15:00 ET) 눌림 진입 추가: 시가 또는 전일 종가 대비 ±3%, 익절 +2%, 15:55 청산 — 한 계좌(H.combine)로 합쳐 판정

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.
  왜 통할 것 같은가: d001 은 신호가 12:00 까지라 오후는 비어 있다. 큰 추세일(±3%)이 오후까지 VWAP 를 지키면 한 번 더 눌림 반등이 나올 수 있고, 오전 매매와 시간이 안 겹쳐 진입 수를 더할 수 있다. h024(오후 눌림, 시가 대비 ±3% 만)는 찾기 8회뿐이었으나 전일 종가 기준을 더하면 신호가 늘 수 있다.
  왜 안 통할 것 같은가: 오후엔 추세가 소진되고 마감 변동으로 손절이 잦다(h023·h035·h041 마감 추종 계열이 모두 불통과). 익절 +2% 는 가깝고, 남은 시간이 짧아 시간 청산 손실이 커질 수 있다. h024(14:15~15:15, 시가 대비 ±3%)가 거의 같은 아이디어였고 찾기 8회 승률 38% −0.21R 이었다. 신호가 너무 드물어 매매 수가 거의 안 늘 수 있다.
  사후 착시 위험: 중간. h024 결과(오후 눌림 8회 38% −0.21R)를 알고 있다. 문턱 3%·익절 2%·시간대는 결과 전에 고정.

트랙 D. 챔피언 d001 대비 비교. 실행
  sh research/py.sh research/tests/h049_d7_pm_pullback_union.py --period smoke   # 잠그기 전 오류 확인 (판정 없음)
  python research/harness.py lock research/tests/h049_d7_pm_pullback_union.py "설명"
  sh research/py.sh research/tests/h049_d7_pm_pullback_union.py                  # full 판정 (한 번만)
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
TP = 0.02            # 오후 매매 익절
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
T0, T1 = 270, 330    # 신호 5분봉 시작: ET 14:00 ~ 15:00 (09:30 + 분)
MOVE = 0.03          # 시가 또는 전일 종가 대비 ±3%
EXIT_ET_MIN = 955    # 15:55 ET 에 청산(진입 시각 기준 남은 분을 보유 시간으로)
# ─────────────────────────────────────────────────────


_pc_cache = {}


def prev_close(day, by_day):
    """전 거래일 정규장 마지막 1분봉 종가 (그날 아침에 이미 아는 값)"""
    if day not in _pc_cache:
        prev = [d for d in by_day if d < day]
        _pc_cache[day] = by_day[max(prev)][-1][4] if prev else None
    return _pc_cache[day]


import importlib.util  # noqa: E402


def d001_trades(by_day, days):
    """챔피언 d001 매매 (잠긴 파일을 그대로 불러온다)"""
    p = Path(__file__).resolve().parent / "d001_pc_union_tp3.py"
    spec = importlib.util.spec_from_file_location("d001_pc_union_tp3", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.run(by_day, days)


def pm_signal(b5, vw, i, side, day, by_day):
    """14:00~15:00 눌림: 시가 대비 ±3% 또는 전일 종가 대비 ±3% 의 ② 구조(VWAP 3봉 위 + 눌림)."""
    ref = M.pull_at(b5, vw, i, side, dict(M.RULE, t0=T0, t1=T1, move=MOVE))
    if ref is not None:
        return ref
    pc = prev_close(day, by_day)
    if pc is None:
        return None
    return M.pull_at(b5, vw, i, side, dict(M.RULE, t0=T0, t1=T1, move=MOVE, anchor="pc", pc=pc))


def run(by_day, days):
    pm = []
    for d in days:
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        used, busy_until, n_today = set(), None, 0
        for i in range(len(b5) - 1):
            if n_today >= 1:
                break
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
            for side in (1, -1):
                if side in used:
                    continue
                ref = pm_signal(b5, vw, i, side, d, by_day)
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
                hold = EXIT_ET_MIN - (M.OPEN_M + b5[i]["m"] + 5)      # 15:55 까지 남은 분
                if hold <= 0:
                    continue
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=TP, hold=hold)
                if st != "closed":
                    continue
                pm.append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
                n_today += 1
                break
    return H.combine(d001_trades(by_day, days), pm)      # 한 계좌·포지션 하나: 먼저 진입한 것 우선, 같은 시각이면 d001 우선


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
