# -*- coding: utf-8 -*-
"""
f035_evolve_grid — 54개 파라미터 조합의 'EMA 교차 + VWAP' 규칙을 전부 가상으로 돌려 두고, 매달 직전 6개월 하한(평균−표준오차) 1등 조합으로 그 달 매매 (자동 탐색형 적응)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-EVOLVE-GRID
  규칙 틀(조합마다 같은 틀): 5분봉(직전 3거래일 봉으로 예열), 빠른 EMA(f) 가 느린 EMA(s) 를 위로 교차한 봉이 완성되고 그 봉 종가가 당일 VWAP 위이면 롱, 아래로 교차+VWAP 아래면 숏.
    신호 봉 시작 10:00(m=30)~14:30(m=300). 진입 = 다음 봉 시가. 손절 = 진입가 ∓ k×ATR14(5분봉, 신호 봉 시점). 익절 = 손절폭의 r 배. 보유 120분. 하루 최대 2회, 포지션 하나.
  파라미터 격자: f ∈ {5, 8, 13} × s ∈ {21, 34, 55} × k ∈ {1.0, 1.5, 2.0} × r ∈ {1.5, 2.5} = 54 조합. (손절폭이 0.5%~4% 밖이면 T.trade 가 처리: 4% 초과는 매매 안 함, 0.5% 미만은 0.5%)
  선택: 달 m 은 [m−6개월, m) 에서 점수 = mean(R) − stdev(R)/√n (n ≥ 20) 가 가장 큰 조합 1개로 매매(점수가 음수여도 매매 — 쉬지 않음). oos 날짜만 출력.
  왜 통할 것 같은가: 데이터가 알려 주는 최적 조합이 시기에 따라 바뀌면 고정 규칙보다 적응적이다(워크포워드 최적화).
  왜 안 통할 것 같은가: 54개 조합 중 6개월 1등은 운 좋은 조합이고 다음 달엔 평균으로 돌아간다(f005 와 같은 문제). EMA 교차는 개별로도 약한 신호.
  사후 착시 위험: 낮음 (격자·점수 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f035_evolve_grid.py --smoke
  python3 research/harness.py lock research/tests/f035_evolve_grid.py "설명"
  sh research/py.sh research/tests/f035_evolve_grid.py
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

FAMILY = "F-EVOLVE-GRID"
FS, SS, KS, RS = [5, 8, 13], [21, 34, 55], [1.0, 1.5, 2.0], [1.5, 2.5]
HOLD, MAX_DAY = 120, 2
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
    combos = list(product(FS, SS, KS, RS))
    res = {c: [] for c in combos}
    busy = {c: None for c in combos}
    cnt = {}
    for d in days:
        bs, i0 = T.bars_hist(by, days, d, 5, back=3)
        if i0 >= len(bs):
            continue
        cl = [b["c"] for b in bs]
        ema = {n: T.ema(cl, n) for n in set(FS + SS)}
        atr = T.atr(bs, 14)
        vw, _ = T.vwap_bands([b for b in bs[i0:]])
        for c in combos:
            cnt[(c, d)] = 0
            busy[c] = None
        for j in range(max(i0, 1), len(bs) - 1):
            b = bs[j]
            if not (30 <= b["m"] <= 300) or vw[j - i0] is None or atr[j] is None:
                continue
            for f, s in product(FS, SS):
                ef, es, ef0, es0 = ema[f][j], ema[s][j], ema[f][j - 1], ema[s][j - 1]
                if None in (ef, es, ef0, es0):
                    continue
                side = 1 if (ef0 <= es0 and ef > es and b["c"] > vw[j - i0]) else (-1 if (ef0 >= es0 and ef < es and b["c"] < vw[j - i0]) else 0)
                if not side:
                    continue
                for k, r in product(KS, RS):
                    c = (f, s, k, r)
                    if cnt[(c, d)] >= MAX_DAY:
                        continue
                    m_in = b["m"] + 5
                    if busy[c] is not None and T.t_utc(d, m_in) < busy[c]:
                        continue
                    sd = k * atr[j] / b["c"]
                    t = T.trade(by[d], d, m_in, side, sd=sd, tp_R=r, hold=HOLD, tag=FAMILY)
                    if t:
                        res[c].append(t)
                        cnt[(c, d)] += 1
                        busy[c] = t["t_out"]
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
