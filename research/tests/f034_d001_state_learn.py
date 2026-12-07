# -*- coding: utf-8 -*-
"""
f034_d001_state_learn — d001 이 어떤 '국면 상태'에서 먹혔는지를 과거 전체에서 스스로 배워, 지금까지 평균 R 이 양수였던 상태에서만 매매

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-D001-STATE
  상태(매매마다, 진입일 이전 정보만): (a) 매매 방향이 50일선 방향과 같은가(전일 종가 > 직전 50일 평균 ⇔ 롱) (b) 변동성 높음 여부 = atr10pct(d) > 직전 120일(최소 30일) atr10pct 중앙값
    (atr10pct(x) = T.daily_atr(x,10)/x 전일 종가). 4개 상태 (정렬/역행)×(고변동/저변동).
  학습: 달 m 의 매매는 [2024-10-01, m) 의 모든 d001 매매를 상태별로 모아, 그 상태의 매매 ≥ 6 개이고 평균 R > 0 인 상태의 매매만 실행(데이터 부족하거나 평균 ≤ 0 이면 그 상태는 쉼).
    (상태 라벨을 위한 일봉 정보가 모자라는 초기 매매는 학습에서 제외.) oos 날짜만 출력.
  대상: d001_pc_union_tp3 (f011·f012 가 쓴 두 필터를 사람이 아닌 데이터가 고르게 한다).
  왜 통할 것 같은가: 사람이 50일선·변동성 필터를 정하는 대신 상태별 누적 성적으로 켜고 끈다 — 필터 선택의 자의성이 줄고 국면 변화에 따라 바뀐다.
  왜 안 통할 것 같은가: 상태별 표본이 6개월엔 5~20개라 평균이 노이즈이고, 초기 달엔 쉬는 상태가 많아 매매 수가 부족해질 수 있다.
  사후 착시 위험: 높음 — 상태 정의가 f011·f012 결과를 본 뒤 만든 것이다.

트랙 F. 실행
  sh research/py.sh research/tests/f034_d001_state_learn.py --smoke
  python3 research/harness.py lock research/tests/f034_d001_state_learn.py "설명"
  sh research/py.sh research/tests/f034_d001_state_learn.py
"""
import statistics as st
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-D001-STATE"
MIN_STATE_N = 6
OOS_A, OOS_B = H.PERIODS["oos"]


def atr_pct(d):
    a, pc = T.daily_atr(d, 10), T.prev_ohlc(d)
    return None if a is None or pc is None else a / pc["c"]


def state_of(t, cache):
    d = t["date"]
    if d not in cache:
        sma, pc, cur = T.daily_sma(d, 50), T.prev_ohlc(d), atr_pct(d)
        hist = [atr_pct(x) for x in T.prev_days(d, 120)]
        hist = [h for h in hist if h is not None]
        if sma is None or pc is None or cur is None or len(hist) < 30:
            cache[d] = None
        else:
            cache[d] = (pc["c"] > sma, cur > st.median(hist))
    c = cache[d]
    if c is None:
        return None
    return ((t["side"] > 0) == c[0], c[1])


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    tr = FC.load_pool()["d001_pc_union_tp3"]
    cache = {}
    rows = [(t["date"], state_of(t, cache), t) for t in tr]
    rows = [r for r in rows if r[1] is not None]
    end = date(2025, 5, 31) if smoke else OOS_B
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        good = set()
        for s in {r[1] for r in rows}:
            R = [r[2]["R"] for r in rows if r[0] < m0 and r[1] == s]
            if len(R) >= MIN_STATE_N and st.mean(R) > 0:
                good.add(s)
        sel = [r[2] for r in rows if WF.month_key(r[0]) == ym and OOS_A <= r[0] <= end and r[1] in good]
        if smoke:
            print("  ", ym, sorted(good), len(sel))
        out += sel
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
