# -*- coding: utf-8 -*-
"""
f054_daytype_switch — 10:00 에 '오늘이 추세일인가 횡보일인가' 를 학습 모델이 판정해, 추세일이면 오전 방향을 따르고 횡보일이면 거스른다 (국면 학습 → 행동 선택)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-DAYTYPE-SWITCH
  행·특징 8개: f022 와 같은 정의(10:00 이전 값; f022_daytype_ml.build_rows 를 그대로 불러 쓰되 라벨은 새로 만든다).
  라벨: 추세일 = 1 if |종가/10:00 시가 − 1| ≥ 1.0 × A, A = 그날 직전 10일 일봉 ATR% (T.daily_atr(d,10)/전일 종가). (10:00 이후 이동폭이 평소 변동성만큼 크면 추세일)
  학습: 달 m 은 [2024-10-01, m) 모든 날(60일 미만이면 쉼) 로 WF.LogReg(l2=5, lr=0.1, epochs=200).
  실행: 그날 r30 = m29 종가/시가−1 (f022 특징 1). |r30| < 0.4% 면 쉼. 모델 확률 p 가 학습 행 예측확률의 70 분위수 이상이면 '추세일' → r30 방향 추종,
        30 분위수 이하이면 '횡보일' → r30 반대(되돌림), 그 사이는 쉼. m30 시가 진입, 손절 2.0%(sd), 익절 없음, 12:00(보유 120분) 청산(T.trade). 하루 1회. oos 날짜만.
  왜 통할 것 같은가: f021/f036 은 직전 20일 성적으로 국면을 추정했고 늦었다. 당일 10:00 특징으로 국면을 직접 예측하면 지연이 없다.
  왜 안 통할 것 같은가: f022 에서 10:00 특징으로 방향 예측은 무신호였다. 추세 '크기' 는 변동성 군집 덕에 더 예측되지만 방향 선택(추종/역추세)은 r30 부호에 의존해 노이즈.
  사후 착시 위험: 낮음 (분위수·문턱 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f054_daytype_switch.py --smoke
  python3 research/harness.py lock research/tests/f054_daytype_switch.py "설명"
  sh research/py.sh research/tests/f054_daytype_switch.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-DAYTYPE-SWITCH"
MIN_ROWS, Q_HI, Q_LO, L2, SD, HOLD, R30_MIN = 60, 0.70, 0.30, 5.0, 0.02, 120, 0.004
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    base = WF.load_module("f022_daytype_ml").build_rows()    # (date, features, 라벨(오르내림) — 라벨은 새로 만든다)
    rows = []
    for d, f, _lab in base:
        pcl, atr = T.prev_ohlc(d), T.daily_atr(d, 10)
        if pcl is None or atr is None:
            continue
        b = T.bars(by[d], d, 1)
        mv = b[min(384, len(b) - 1)]["c"] / b[30]["o"] - 1
        rows.append((d, f, 1 if abs(mv) >= atr / pcl["c"] else 0))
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
        hi, lo = ps[int(Q_HI * len(ps))], ps[int(Q_LO * len(ps))]
        for r in rows:
            if WF.month_key(r[0]) != ym or not (OOS_A <= r[0] <= end):
                continue
            r30 = r[1][0]
            if abs(r30) < R30_MIN:
                continue
            p = mdl.predict(r[1])
            if p >= hi:
                side = 1 if r30 > 0 else -1
            elif p <= lo:
                side = -1 if r30 > 0 else 1
            else:
                continue
            t = T.trade(by[r[0]], r[0], 30, side, sd=SD, hold=HOLD, tag=FAMILY)
            if t:
                out.append(t)
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
