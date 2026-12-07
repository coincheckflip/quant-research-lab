# -*- coding: utf-8 -*-
"""
f022_daytype_ml — 10:00 에 '오늘 오후 방향' 을 로지스틱으로 예측해, 확률이 극단일 때만 종가까지 한 번 매매

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-DAYTYPE-ML
  행: 거래일마다 하나. 특징 8개(모두 10:00 이전 값 = 분봉 m 0~29 까지):
    1 r30 = m29 종가/시가−1  2 갭 = 시가/전일 종가−1  3 전일 수익률(전일 종가/그 전일 종가−1)  4 직전 20일 수익률(T.daily_return)
    5 일봉 ATR14%(T.daily_atr/전일 종가)  6 첫 30분 범위 (고−저)/시가  7 첫 30분 거래량 / 직전 20일 같은 구간 평균  8 m29 종가의 VWAP 거리(c/vwap−1)
  라벨: 1 = (15:55 직전 분봉 종가 / m30 분봉 시가 − 1) > 0.  (10:00 이후 종가까지 오르면 1)
  학습: 달 m 은 [2024-10-01, m) 모든 날(확장 창, 60일 미만이면 그 달 쉼) 로 WF.LogReg(l2=5, lr=0.1, epochs=200).
  실행: 그 달 각 날의 확률 p. p ≥ 학습 행 예측확률의 80 분위수면 롱, p ≤ 20 분위수면 숏. m30 시가 진입, 손절 2.5%(sd), 익절 없음, 15:55 청산(T.trade hold=360). 하루 1회.
  왜 통할 것 같은가: 첫 30분의 모양(갭·변동·거래량·VWAP)이 그날 오후 방향의 확률을 약간 기울인다는 일중 모멘텀 연구들(Gao 등)의 일반화.
  왜 안 통할 것 같은가: 일 단위 표본이 적고(학습 100~400일) 2.5% 손절 대 일중 변동이 커서 방향 확률이 55% 여도 비용·손절에 먹힌다.
  사후 착시 위험: 낮음 (특징·라벨·분위수 고정, 확장 창 워크포워드).

트랙 F. 실행
  sh research/py.sh research/tests/f022_daytype_ml.py --smoke
  python3 research/harness.py lock research/tests/f022_daytype_ml.py "설명"
  sh research/py.sh research/tests/f022_daytype_ml.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-DAYTYPE-ML"
MIN_ROWS, Q_HI, Q_LO, L2, SD = 60, 0.80, 0.20, 5.0, 0.025
OOS_A, OOS_B = H.PERIODS["oos"]


def build_rows():
    by, days = WF.all_period_days()
    one = {d: T.bars(by[d], d, 1) for d in days}
    v30 = {d: sum(b["v"] for b in one[d][:30]) for d in days}
    rows = []
    for k, d in enumerate(days):
        b = one[d]
        if len(b) < 380 or k < 21:
            continue
        pc = T.prev_ohlc(d)
        pp = T.prev_days(d, 2)
        dl = T.daily()[0]
        r20, atr = T.daily_return(d, 20), T.daily_atr(d, 14)
        if pc is None or len(pp) < 2 or r20 is None or atr is None:
            continue
        o0 = b[0]["o"]
        first = b[:30]
        pv = sum((x["h"] + x["l"] + x["c"]) / 3 * x["v"] for x in first)
        vv = sum(x["v"] for x in first)
        avg = sum(v30[x] for x in days[k - 20:k]) / 20
        if vv <= 0 or avg <= 0:
            continue
        f = [first[-1]["c"] / o0 - 1, o0 / pc["c"] - 1, dl[pp[1]]["c"] / dl[pp[0]]["c"] - 1, r20, atr / pc["c"],
             (max(x["h"] for x in first) - min(x["l"] for x in first)) / o0, vv / avg, first[-1]["c"] / (pv / vv) - 1]
        end_c = b[min(384, len(b) - 1)]["c"]
        lab = 1 if end_c / b[30]["o"] - 1 > 0 else 0
        rows.append((d, f, lab))
    return rows


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    rows = build_rows()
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
            p = mdl.predict(r[1])
            side = 1 if p >= hi else (-1 if p <= lo else 0)
            if side:
                t = T.trade(by[r[0]], r[0], 30, side, sd=SD, hold=360, tag=FAMILY)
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
