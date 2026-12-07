# -*- coding: utf-8 -*-
"""
f049_kama_cross — 카우프만 적응형 이동평균(KAMA) 교차 추종

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-KAMA   (학습·선택 없음 — '스스로 적응하는 지표' 한 규칙을 oos 그대로 판정)
  지표: KAMA(n=10, fast=2, slow=30) — 교과서 값. 5분 종가에 직전 3거래일 봉으로 예열(연속 계산).
  신호: 봉 j 가 끝났을 때 종가가 KAMA 위로 올라서고(전 봉 종가 ≤ 전 봉 KAMA) KAMA 가 오르는 중(KAMA[j] > KAMA[j−1]) 이면 롱, 반대면 숏. 신호 봉 시작 m = 30~300(10:00~14:30).
  진입 = 다음 봉 시가, 손절 1.5%(sd), 익절 3.0%(tp), 보유 120분(T.trade), 하루 최대 2회, 포지션 하나.
  왜 통할 것 같은가: 효율비(ER)로 스스로 평활 상수를 바꾸므로 횡보장에선 둔하고 추세장에선 빨라 교차 신호의 가짜 비율이 낮다(Kaufman).
  왜 안 통할 것 같은가: 5분봉 SOXL 에서 이동평균 교차 추종 계열(E: EMA9/20·ichimoku 등)이 모두 불통과였다. 적응형이라도 지연은 있다.
  사후 착시 위험: 낮음 (교과서 값 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f049_kama_cross.py --smoke
  python3 research/harness.py lock research/tests/f049_kama_cross.py "설명"
  sh research/py.sh research/tests/f049_kama_cross.py
"""
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-KAMA"
N_ER, FAST, SLOW = 10, 2, 30
SD, TP, HOLD, MAX_DAY = 0.015, 0.03, 120, 2


def kama(cl):
    fc, sc = 2 / (FAST + 1), 2 / (SLOW + 1)
    out = [None] * len(cl)
    for i in range(N_ER, len(cl)):
        if out[i - 1] is None:
            out[i] = cl[i]
            continue
        ch = abs(cl[i] - cl[i - N_ER])
        vol = sum(abs(cl[k] - cl[k - 1]) for k in range(i - N_ER + 1, i + 1))
        er = ch / vol if vol > 0 else 0.0
        c = (er * (fc - sc) + sc) ** 2
        out[i] = out[i - 1] + c * (cl[i] - out[i - 1])
    return out


def day_trades(by_day, days_all, d):
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    if i0 >= len(bs):
        return []
    cl = [b["c"] for b in bs]
    k = kama(cl)
    out = []
    for j in range(max(i0, N_ER + 1), len(bs) - 1):
        b = bs[j]
        if len(out) >= MAX_DAY or not (30 <= b["m"] <= 300) or k[j] is None or k[j - 1] is None:
            continue
        up = cl[j] > k[j] and cl[j - 1] <= k[j - 1] and k[j] > k[j - 1]
        dn = cl[j] < k[j] and cl[j - 1] >= k[j - 1] and k[j] < k[j - 1]
        if not (up or dn):
            continue
        m_in = b["m"] + 5
        if out and T.t_utc(d, m_in) < out[-1]["t_out"]:
            continue
        t = T.trade(by_day[d], d, m_in, 1 if up else -1, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
        if t:
            out.append(t)
    return out


def run(by_day, days):
    _, days_all = H.all_days()
    tr = []
    for d in days:
        tr += day_trades(by_day, days_all, d)
    return tr


def oos_trades(smoke=False):
    by, days = H.data("oos")
    if smoke:
        days = [d for d in days if d <= date(2025, 4, 30)]
    return run(by, days)


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
