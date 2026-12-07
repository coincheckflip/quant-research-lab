# -*- coding: utf-8 -*-
"""
f024_vote_k — E 규칙 114개의 '동시 합의 투표'로 진입, 몇 표(K)가 필요한지는 매달 직전 6개월 성적으로 고른다 (하이퍼파라미터를 스스로 조정)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-VOTE-K
  투표: E 규칙(tests/e*.py, f_common.load_pool 의 이름이 'e' 로 시작하는 114개) 매매의 진입 시각 t_in·방향을 '신호'로 본다(규칙의 신호 봉이 끝난 직후 시각이라 그 시각에 알 수 있음).
    어떤 신호 시각 t 에서, 직전 30분(t−30분 < t_in ≤ t) 안에 같은 방향 신호를 낸 서로 다른 규칙 수 ≥ K 이고 반대 방향 신호를 낸 규칙이 0 이면 그 방향으로 진입.
    진입 분 = 그 신호의 m(정규장 시작 후 분) 시가. 손절 1.5%(sd) · 익절 3.0%(tp) · 보유 90분(T.trade). 하루 최대 2회, 포지션 하나.
  K 후보 {2,3,4,5,6}. 각 K 의 가상 매매를 전 기간(2024-10~)으로 만든 뒤, 달 m 에는 [m−6개월, m) 합계 R 이 가장 큰 K(매매 ≥ 10회)를 쓰고 그 합계가 0 이하면 그 달은 쉼.
  왜 통할 것 같은가: 서로 다른 지표가 짧은 시간에 같은 방향 신호를 내는 '합의'는 단일 규칙보다 신뢰도가 높고, 필요 표 수를 시장 국면에 맞춰 고르면 과도한 신호를 거를 수 있다.
  왜 안 통할 것 같은가: f018 에서 보듯 규칙 합의가 승률을 못 올렸다(같은 가격 정보를 읽음). 손익비 2:1 이지만 1.5% 손절이 5분봉 변동에 자주 닿는다.
  사후 착시 위험: 낮음.

트랙 F. 실행
  sh research/py.sh research/tests/f024_vote_k.py --smoke
  python3 research/harness.py lock research/tests/f024_vote_k.py "설명"
  sh research/py.sh research/tests/f024_vote_k.py
"""
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-VOTE-K"
KS = [2, 3, 4, 5, 6]
WIN = timedelta(minutes=30)
SD, TP, HOLD, MAX_DAY = 0.015, 0.03, 90, 2
TRAIN_MONTHS, MIN_TRADES = 6, 10
OOS_A, OOS_B = H.PERIODS["oos"]


def vote_trades(by, ev_by_day, K):
    out = []
    for d, evs in ev_by_day.items():
        evs.sort(key=lambda e: (e[0], e[3]))
        n_today, busy = 0, None
        for i, (t, side, m, rule) in enumerate(evs):
            if n_today >= MAX_DAY or (busy is not None and t < busy):
                continue
            win = [e for e in evs[:i + 1] if t - WIN < e[0] <= t]
            same = {e[3] for e in win if e[1] == side}
            opp = {e[3] for e in win if e[1] != side}
            if len(same) >= K and not opp:
                tr = T.trade(by[d], d, m, side, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
                if tr:
                    out.append(tr)
                    n_today += 1
                    busy = tr["t_out"]
    return sorted(out, key=lambda x: x["t_in"])


def oos_trades(smoke=False):
    pool = FC.load_pool()
    by, days = WF.all_period_days()
    ev = defaultdict(list)
    for n, trs in pool.items():
        if n.startswith("e"):
            for t in trs:
                ev[t["date"]].append((t["t_in"], t["side"], t["m"], n))
    end = date(2025, 5, 31) if smoke else OOS_B
    per_k = {K: vote_trades(by, {d: list(v) for d, v in ev.items()}, K) for K in KS}
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        tr0 = date(*WF.add_months(ym, -TRAIN_MONTHS), 1)
        rank = []
        for K in KS:
            R = [t["R"] for t in per_k[K] if tr0 <= t["date"] < m0]
            if len(R) >= MIN_TRADES:
                rank.append((sum(R), K))
        if not rank:
            continue
        best = max(rank)
        if smoke:
            print("  ", ym, best, {K: len([t for t in per_k[K] if tr0 <= t["date"] < m0]) for K in KS})
        if best[0] <= 0:
            continue
        out += [t for t in per_k[best[1]] if WF.month_key(t["date"]) == ym and OOS_A <= t["date"] <= end]
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
