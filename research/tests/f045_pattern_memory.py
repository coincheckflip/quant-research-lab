# -*- coding: utf-8 -*-
"""
f045_pattern_memory — 최근 4개 5분봉 모양(81가지)별로 '다음 30분 수익률'을 직전 6개월 통계로 기억해, 유의한 모양이 나오면 그 방향으로 진입

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-PATTERN-MEMORY
  모양: 완성된 5분봉 i−3..i 네 개 각각의 몸통 분류 {−1: (c−o)/o ≤ −0.15%, 0: 그 사이, +1: ≥ +0.15%} → 3^4 = 81 가지.
  행: 거래일마다 5분봉 중 시작 m = 30~300 인 봉 i(그 봉이 막 끝난 시점)마다 하나. 다음 봉 시가 e 에서 30분 뒤(분봉 종가) 수익률 y = c_{+30}/e − 1.
  학습: 달 m 은 [m−6개월, m) 행을 모양별로 모아, 표본 n ≥ 30 이고 |t| = |mean(y)|/(stdev/√n) ≥ 2 인 모양만 '유의'로 기억(부호 = mean(y) 부호).
  실행: 그 달 봉의 모양이 '유의'로 기억돼 있으면 부호 방향으로 다음 봉 시가 진입, 손절 1.5% · 익절 1.5% · 보유 30분(T.trade), 하루 최대 3회, 포지션 하나.
  왜 통할 것 같은가: 단기 캔들 패턴의 반복(연속 양봉 뒤 되돌림 등)이 일부 모양에서 통계적으로 유지된다면 기억 방식이 비선형 모델보다 직관적으로 잡는다.
  왜 안 통할 것 같은가: 81개 모양 × 과거 6개월 t≥2 선택은 다중 비교로 우연히 유의한 모양이 거의 항상 몇 개 생긴다. 다음 달엔 사라진다.
  사후 착시 위험: 낮음.

트랙 F. 실행
  sh research/py.sh research/tests/f045_pattern_memory.py --smoke
  python3 research/harness.py lock research/tests/f045_pattern_memory.py "설명"
  sh research/py.sh research/tests/f045_pattern_memory.py
"""
import math
import statistics as st
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-PATTERN-MEMORY"
BODY, N_MIN, T_MIN = 0.0015, 30, 2.0
SD = TP = 0.015
HOLD, MAX_DAY = 30, 3
TRAIN_MONTHS = 6
OOS_A, OOS_B = H.PERIODS["oos"]


def klass(b):
    r = (b["c"] - b["o"]) / b["o"]
    return -1 if r <= -BODY else (1 if r >= BODY else 0)


def build_rows():
    by, days = WF.all_period_days()
    rows = []   # (date, pattern, y, m_in)
    for d in days:
        b5 = T.bars(by[d], d, 5)
        one = T.bars(by[d], d, 1)
        for i in range(3, len(b5) - 1):
            m = b5[i]["m"]
            if not (30 <= m <= 300):
                continue
            m_in = m + 5
            j = min(m_in + 29, 384, len(one) - 1)
            if m_in >= len(one) or j < m_in:
                continue
            pat = tuple(klass(b5[k]) for k in range(i - 3, i + 1))
            rows.append((d, pat, one[j]["c"] / one[m_in]["o"] - 1, m_in))
    return rows


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    rows = build_rows()
    end = date(2025, 4, 30) if smoke else OOS_B
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        tr0 = date(*WF.add_months(ym, -TRAIN_MONTHS), 1)
        stats = defaultdict(list)
        for r in rows:
            if tr0 <= r[0] < m0:
                stats[r[1]].append(r[2])
        memo = {}
        for pat, ys in stats.items():
            if len(ys) >= N_MIN and st.stdev(ys) > 0:
                tt = st.mean(ys) / (st.stdev(ys) / math.sqrt(len(ys)))
                if abs(tt) >= T_MIN:
                    memo[pat] = 1 if tt > 0 else -1
        if smoke:
            print("  ", ym, len(memo))
        by_d = defaultdict(list)
        for r in rows:
            if WF.month_key(r[0]) == ym and OOS_A <= r[0] <= end and r[1] in memo:
                by_d[r[0]].append(r)
        for d, rs in by_d.items():
            n_today, busy = 0, None
            for r in sorted(rs, key=lambda r: r[3]):
                if n_today >= MAX_DAY:
                    break
                if busy is not None and T.t_utc(d, r[3]) < busy:
                    continue
                t = T.trade(by[d], d, r[3], memo[r[1]], sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
                if t:
                    out.append(t)
                    n_today += 1
                    busy = t["t_out"]
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
