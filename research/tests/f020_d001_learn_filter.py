# -*- coding: utf-8 -*-
"""
f020_d001_learn_filter — d001 의 지난 매매에서 '언제 이기나' 를 로지스틱으로 학습해, 이길 확률이 낮은 매매는 건너뛴다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-ML-D001FILTER
  행: d001_pc_union_tp3 의 매매(전 기간). 라벨 = R > 0.
  특징 8개(진입 시점 이전 값만): 1 방향(+1 롱/−1 숏)  2 진입 시각 m/390  3 손절폭 sd  4 방향×(그날 시가/전일 종가−1)
      5 방향×(진입 1분봉 시가/그날 시가−1)  6 방향×직전 20일 수익률(T.daily_return)  7 일봉 ATR14%(T.daily_atr/전일 종가)
      8 방향×(전일 종가 > 50일 평균 ? +1 : −1)
  학습: 달 m 의 매매는 [2024-10-01, m) 모든 d001 매매(확장 창, 40개 미만이면 그 달 쉼)로 WF.LogReg(l2=10, lr=0.1, epochs=200) 학습.
  실행: 학습 행 예측 확률의 30 분위수 이상인 매매만(약 70% 실행). oos 날짜만 출력.
  왜 통할 것 같은가: 이 규칙이 어떤 방향·시각·변동성에서 이겼는지 모델이 알아내 약한 조건(예: 하락 추세의 롱)을 걸러낸다.
  왜 안 통할 것 같은가: 학습 표본이 60~180개 뿐이라 8차원도 과적합. 이긴 이유가 시기(상승장)지 조건이 아닐 수 있다. 거르면 합계가 줄어 ② 를 못 넘을 수 있다.
  사후 착시 위험: 높음 — d001 선택 자체가 사후(f019 와 동일).

트랙 F. 실행
  sh research/py.sh research/tests/f020_d001_learn_filter.py --smoke
  python3 research/harness.py lock research/tests/f020_d001_learn_filter.py "설명"
  sh research/py.sh research/tests/f020_d001_learn_filter.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-ML-D001FILTER"
MIN_ROWS, QUANT, L2 = 40, 0.30, 10.0
OOS_A, OOS_B = H.PERIODS["oos"]


def features(by, t):
    d = t["date"]
    b1 = by[d]
    pc, sma = T.prev_ohlc(d), T.daily_sma(d, 50)
    r20, atr = T.daily_return(d, 20), T.daily_atr(d, 14)
    if pc is None or sma is None or r20 is None or atr is None:
        return None
    e = next((x[1] for x in b1 if x[0] >= t["t_in"]), None)
    if e is None:
        return None
    s = t["side"]
    return [s, t["m"] / 390, t["sd"], s * (b1[0][1] / pc["c"] - 1), s * (e / b1[0][1] - 1), s * r20, atr / pc["c"],
            s * (1 if pc["c"] > sma else -1)]


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    tr = FC.load_pool()["d001_pc_union_tp3"]
    rows = []
    for t in tr:
        f = features(by, t)
        if f is not None:
            rows.append((t["date"], f, 1 if t["R"] > 0 else 0, t))
    end = date(2025, 5, 31) if smoke else OOS_B
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        train = [r for r in rows if r[0] < m0]
        if len(train) < MIN_ROWS or len({r[2] for r in train}) < 2:
            continue
        mdl = WF.LogReg(l2=L2).fit([r[1] for r in train], [r[2] for r in train])
        ps = sorted(mdl.predict(r[1]) for r in train)
        thr = ps[int(QUANT * len(ps))]
        sel = [r[3] for r in rows if WF.month_key(r[0]) == ym and OOS_A <= r[0] <= end and mdl.predict(r[1]) >= thr]
        if smoke:
            print("  ", ym, len(train), round(thr, 3), len(sel))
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
