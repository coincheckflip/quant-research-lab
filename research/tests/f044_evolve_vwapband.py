# -*- coding: utf-8 -*-
"""
f044_evolve_vwapband — VWAP 표준편차 밴드 평균회귀 24조합을 전부 가상 운영하고 매달 직전 6개월 하한 1등을 쓴다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-EVOLVE-VWAPBAND
  규칙 틀: 5분봉 종가가 당일 누적 VWAP − k×σ(T.vwap_bands, 거래량 가중 표준편차) 아래이면 롱, VWAP + k×σ 위이면 숏. 신호 봉 시작 m 이 창 안일 때, 하루 최대 2회(같은 방향 반복 가능, 앞 매매 청산 뒤에만).
    진입 = 다음 봉 시가. 손절 = sd, 익절 = 'VWAP 복귀'(신호 봉 시점의 VWAP 가격이 목표) 또는 고정 1.5%, 보유 120분. (VWAP 목표가 진입가보다 불리한 쪽이면 매매 안 함 — T.trade 규칙.)
  격자: k ∈ {1.5, 2.0, 2.5} × 청산 ∈ {VWAP 복귀, 고정 1.5%} × sd ∈ {1.5%, 2.5%} × 창 ∈ {10:00~12:30 (m 30~150), 10:00~14:30 (m 30~300)} = 24 조합.
  선택: 달 m 은 [m−6개월, m) 에서 평균 R − 표준오차(n ≥ 20) 가 가장 큰 조합 1개(쉬지 않음). 후보 매매는 전 기간 가상 운영. oos 날짜만 출력.
  왜 통할 것 같은가: 장중 VWAP 은 기관 기준가 — 과도하게 벗어나면 복귀한다는 평균회귀. 폭(k)과 청산을 시장 변동성에 맞게 재선택.
  왜 안 통할 것 같은가: 추세일엔 밴드를 타고 계속 간다. E 계열 VWAP 밴드 가설(e004, e028 등)이 모두 불통과였다.
  사후 착시 위험: 낮음.

트랙 F. 실행
  sh research/py.sh research/tests/f044_evolve_vwapband.py --smoke
  python3 research/harness.py lock research/tests/f044_evolve_vwapband.py "설명"
  sh research/py.sh research/tests/f044_evolve_vwapband.py
"""
import math
import statistics as st
import sys
from datetime import date
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-EVOLVE-VWAPBAND"
KS, EXITS, SDS, WINS = [1.5, 2.0, 2.5], ["vwap", "tp"], [0.015, 0.025], [150, 300]
TP_FIX, HOLD, MAX_DAY = 0.015, 120, 2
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
    combos = list(product(KS, EXITS, SDS, WINS))
    res = {c: [] for c in combos}
    for d in days:
        b5 = T.bars(by[d], d, 5)
        vw, sg = T.vwap_bands(b5)
        for c in combos:
            k, ex, sd, wb = c
            n, busy = 0, None
            for j in range(len(b5) - 1):
                b = b5[j]
                if n >= MAX_DAY:
                    break
                if not (30 <= b["m"] <= wb) or vw[j] is None or sg[j] is None or sg[j] <= 0:
                    continue
                side = 1 if b["c"] < vw[j] - k * sg[j] else (-1 if b["c"] > vw[j] + k * sg[j] else 0)
                if not side:
                    continue
                m_in = b["m"] + 5
                if busy is not None and T.t_utc(d, m_in) < busy:
                    continue
                if ex == "vwap":
                    t = T.trade(by[d], d, m_in, side, sd=sd, target=vw[j], hold=HOLD, tag=FAMILY)
                else:
                    t = T.trade(by[d], d, m_in, side, sd=sd, tp=TP_FIX, hold=HOLD, tag=FAMILY)
                if t:
                    res[c].append(t)
                    n += 1
                    busy = t["t_out"]
    return res


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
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
