# -*- coding: utf-8 -*-
"""
f048_gp_rules — 무작위로 만든 규칙 300개(조건 2개 AND)를 전부 가상 운영하고, 매달 직전 6개월 하한 1등 규칙으로 매매 (규칙 자동 생성형 탐색, 고정 시드)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-GP-RULES
  재료: f017_ml_logit.build_rows() 의 5분봉 행(특징 10개, 진입 분 m_in = 다음 봉 시가). 조건 하나 = (특징 j, 방향 >/<, 문턱 q) — 문턱은 **2024-10-01~2025-03-31 행의 분위수 20·40·60·80%** 로 고정(oos 이전 데이터만).
    원자 조건 10×2×4 = 80개. 규칙 = (방향 롱/숏) + 서로 다른 원자 조건 2개의 AND → 2×(80×79/2)=6320 가지 중 random.Random(20261005) 로 300개를 뽑는다(중복 없이).
  규칙 운영: 조건이 모두 참인 행에서 진입(다음 봉 시가), 손절 1.5% · 익절 1.5% · 보유 60분(T.trade), 하루 최대 2회, 포지션 하나 — 규칙마다 전 기간 가상 운영.
  선택: 달 m 은 [m−6개월, m) 에서 평균 R − 표준오차(n ≥ 20) 가 가장 큰 규칙 1개(쉬지 않음). oos 날짜만 출력.
  왜 통할 것 같은가: 사람이 못 떠올린 조건 조합을 기계가 대량 시험해 시기에 맞는 규칙을 자동으로 찾는다(자동 규칙 생성).
  왜 안 통할 것 같은가: 300개 중 6개월 1등은 다중 비교의 승자일 뿐이고, f035·f042~f044 와 같은 구조라 평균 이하일 확률이 높다.
  사후 착시 위험: 낮음 (시드·재료·선택 모두 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f048_gp_rules.py --smoke
  python3 research/harness.py lock research/tests/f048_gp_rules.py "설명"
  sh research/py.sh research/tests/f048_gp_rules.py
"""
import math
import random
import statistics as st
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-GP-RULES"
SEED, N_RULES = 20261005, 300
QS = [0.2, 0.4, 0.6, 0.8]
SD = TP = 0.015
HOLD, MAX_DAY = 60, 2
TRAIN_MONTHS, MIN_TRADES = 6, 20
OOS_A, OOS_B = H.PERIODS["oos"]


def score_lcb(R):
    if len(R) < 20 or st.stdev(R) == 0:
        return float("-inf")
    return st.mean(R) - st.stdev(R) / math.sqrt(len(R))


def make_rules(rows):
    base = [r[1] for r in rows if r[0] < date(2025, 4, 1)]
    k = len(base[0])
    atoms = []
    for j in range(k):
        col = sorted(x[j] for x in base)
        for q in QS:
            th = col[int(q * len(col))]
            atoms.append((j, 1, th))      # 특징 > 문턱
            atoms.append((j, -1, th))     # 특징 < 문턱
    allr = [(side, a, b) for side in (1, -1) for ai, a in enumerate(atoms) for b in atoms[ai + 1:] if a[0] != b[0]]
    return random.Random(SEED).sample(allr, N_RULES)


def holds(x, c):
    j, op, th = c
    return x[j] > th if op > 0 else x[j] < th


def all_rule_trades(smoke=False):
    by, days = WF.all_period_days()
    rows = WF.load_module("f017_ml_logit").build_rows()
    rules = make_rules(rows)
    if smoke:
        rows = [r for r in rows if r[0] <= date(2025, 5, 31)]
    by_day = {}
    for r in rows:
        by_day.setdefault(r[0], []).append(r)
    res = {i: [] for i in range(len(rules))}
    for d, rs in by_day.items():
        rs.sort(key=lambda r: r[4])
        for i, (side, a, b) in enumerate(rules):
            n, busy = 0, None
            for r in rs:
                if n >= MAX_DAY:
                    break
                if not (holds(r[1], a) and holds(r[1], b)):
                    continue
                if busy is not None and T.t_utc(d, r[4]) < busy:
                    continue
                t = T.trade(by[d], d, r[4], side, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
                if t:
                    res[i].append(t)
                    n += 1
                    busy = t["t_out"]
    return res


def oos_trades(smoke=False):
    res = all_rule_trades(smoke)
    cands = {f"r{i:03d}": v for i, v in res.items()}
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
