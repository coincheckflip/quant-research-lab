# -*- coding: utf-8 -*-
"""
d005_pc_union_allday — d001 을 정규장 거의 전체로: 눌림 봉 10:00~15:00 ET, 15:55 전 청산

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.
  사용자 결정(2026-10-04): 오후 매매 제한을 풀어도 된다(변동폭 커져도 됨). 프리마켓·정규장 허용, 데이·애프터 제외.
  바꾼 것: 눌림 봉 시작 10:00~12:00 → 10:00~15:00 ET. 보유는 2시간 또는 15:55 중 먼저. 나머지 d001 그대로.
  반대 근거: 예전 시험에서 12시 이후 신호는 나빴다(A2 14시 연장 −, 120분 이후 신호 승률 12~40%).
  (아래는 d001 원문)
  왜: h012 에서 '전일 종가 기준'으로 더해진 39회가 승률 56%·+0.24R 로 ② 와 질이 비슷했다. 익절을 +2% 로 낮춘 탓에
      ② 본래 매매의 몫이 줄었으므로, 익절은 ② 그대로 +3% 두고 진입원만 더한다.
  반대 근거: h012 의 추가분 질이 좋았던 건 익절 +2% 덕일 수 있다(+3% 면 추가분이 시간 청산으로 끝날 수 있음).
  착시 위험: h012 결과를 보고 만든 가설이다(재채점에서 본 숫자). 새 날짜 성적판이 진짜 판정.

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


_pc_cache = {}


def prev_close(day, by_day):
    """전 거래일 정규장 마지막 1분봉 종가 (그날 아침에 이미 아는 값)"""
    if day not in _pc_cache:
        prev = [d for d in by_day if d < day]
        _pc_cache[day] = by_day[max(prev)][-1][4] if prev else None
    return _pc_cache[day]


RULE_ALLDAY = dict(M.RULE, t1=330)   # 눌림 봉 시작 15:00 ET 까지


def signal(b5, vw, i, side, day, by_day):
    """② (시가 대비 ±2%) 이거나, 같은 구조를 '전일 종가 대비 ±2%' 로 본 신호. 앞의 것이 먼저."""
    ref = M.pull_at(b5, vw, i, side, RULE_ALLDAY)
    if ref is not None:
        return ref
    pc = prev_close(day, by_day)
    if pc is None:
        return None
    return M.pull_at(b5, vw, i, side, dict(RULE_ALLDAY, anchor="pc", pc=pc))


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
                hold = min(HOLD_MIN, 955 - (M.OPEN_M + b5[i]["m"] + 5))   # 15:55 ET 전 청산
                if hold < 15:
                    continue
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=TP, hold=hold)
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
