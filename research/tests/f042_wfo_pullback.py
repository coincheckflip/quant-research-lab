# -*- coding: utf-8 -*-
"""
f042_wfo_pullback — ②(VWAP 눌림 반등) 틀의 파라미터를 매달 워크포워드로 다시 고른다: 54조합을 전부 가상 운영하고 직전 6개월 하한 1등을 쓴다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-WFO-PULLBACK
  규칙 틀: d001 과 같다 — 눌림 봉 신호는 soxl_monitor.pull_at (시가 대비 move 이상 + VWAP 위 n_above 봉 + VWAP±touch 터치 + 양봉 마감), 같은 구조를 '전일 종가 대비' 로도 본다(시가 신호가 먼저).
    눌림 봉 시작 10:00~12:30 ET(m=30~150), 진입 = 다음 5분봉 시가, 손절 = 눌림 봉 저점(고점), 손절폭 1.5%~2.5%(2.5% 초과는 패스, 미만은 1.5% 로 올림), 보유 120분, 하루 1회, 방향별 첫 신호.
  파라미터 격자: move ∈ {1.5%, 2.0%, 3.0%} × touch ∈ {0.1%, 0.3%, 0.5%} × n_above ∈ {2, 3, 4} × tp ∈ {2%, 3%} = 54 조합 (d001 원본 = move 2%·touch 0.3%·n_above 3·tp 3%).
  선택: 달 m 은 [m−6개월, m) 에서 평균 R − 표준오차(n ≥ 20) 가 가장 큰 조합 1개(쉬지 않음). 후보 매매는 전 기간(2024-10~) 가상 운영. oos 날짜만 출력.
  왜 통할 것 같은가: ② 의 파라미터가 한 기간(2025-10~)에 맞춰진 것이라면 적응형 재선택이 시기별로 맞는 파라미터를 찾아 앞 구간(2025-04~09)에서도 우위를 만든다.
  왜 안 통할 것 같은가: 54개 중 6개월 1등은 운 좋은 조합이고, ② 틀 자체가 2025-04~09 에 약했다(d001 −2.5R) — 파라미터가 아니라 구조 문제일 가능성.
  사후 착시 위험: 중간 (격자는 d001 원본을 중심으로 대칭, 값 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f042_wfo_pullback.py --smoke
  python3 research/harness.py lock research/tests/f042_wfo_pullback.py "설명"
  sh research/py.sh research/tests/f042_wfo_pullback.py
"""
import math
import statistics as st
import sys
from datetime import date, datetime, timedelta
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_wf as WF   # noqa: E402

M = H.M
FAMILY = "F-WFO-PULLBACK"
MOVES, TOUCHES, NABOVES, TPS = [0.015, 0.02, 0.03], [0.001, 0.003, 0.005], [2, 3, 4], [0.02, 0.03]
SMIN, SMAX, HOLD = 0.015, 0.025, 120
TRAIN_MONTHS, MIN_TRADES = 6, 20
OOS_A, OOS_B = H.PERIODS["oos"]


def score_lcb(R):
    if len(R) < 20 or st.stdev(R) == 0:
        return float("-inf")
    return st.mean(R) - st.stdev(R) / math.sqrt(len(R))


def all_combo_trades(smoke=False):
    by, days = WF.all_period_days()
    if smoke:
        days = [d for d in days if d <= date(2025, 5, 31)]
    combos = list(product(MOVES, TOUCHES, NABOVES, TPS))
    res = {c: [] for c in combos}
    for k, d in enumerate(days):
        b1 = by[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        prev = [x for x in by if x < d]
        pc = by[max(prev)][-1][4] if prev else None
        for c in combos:
            move, touch, nab, tp = c
            rule = dict(M.RULE, move=move, touch=touch, n_above=nab)
            rule_pc = dict(rule, anchor="pc", pc=pc)
            used, busy, n_today = set(), None, 0
            for i in range(len(b5) - 1):
                if n_today >= 1:
                    break
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
                if busy is not None and t_entry <= busy:
                    continue
                for side in (1, -1):
                    if side in used:
                        continue
                    ref = M.pull_at(b5, vw, i, side, rule)
                    if ref is None and pc is not None:
                        ref = M.pull_at(b5, vw, i, side, rule_pc)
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
                    st_, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=tp, hold=HOLD)
                    if st_ != "closed":
                        continue
                    res[c].append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
                    busy, n_today = tx, n_today + 1
                    break
    return res


def oos_trades(smoke=False):
    res = all_combo_trades(smoke)
    cands = {"_".join(map(str, c)): v for c, v in res.items()}
    end = date(2025, 5, 31) if smoke else None
    tr, picks = WF.walk_forward_select(cands, train_months=TRAIN_MONTHS, top_k=1, score=score_lcb,
                                       min_trades=MIN_TRADES, min_score=None, end=end)
    if smoke:
        for p in picks:
            print("  ", p)
    return tr


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
