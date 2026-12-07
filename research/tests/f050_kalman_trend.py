# -*- coding: utf-8 -*-
"""
f050_kalman_trend — 칼만 필터 국소 선형 추세(수준+기울기) — 기울기가 통계적으로 유의해질 때 추종

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-KALMAN   (학습·선택 없음 — '스스로 적응하는 지표' 한 규칙을 oos 그대로 판정)
  모형: 5분 종가의 로그가격 y. 상태 (수준 L, 기울기 S), L' = L + S, S' = S, 관측 y = L + 잡음. 잡음 분산: 관측 r=(0.002)², 수준 q_L=(0.0008)², 기울기 q_S=(0.0001)². 직전 3거래일로 예열(연속 계산), 초기 P=diag(1e-4, 1e-6).
  신호: 갱신 후 z = S/√P_SS. z 가 +2 를 아래에서 위로 넘는 봉(전 봉 z ≤ 2)에서 롱, −2 를 위에서 아래로 넘는 봉에서 숏. 신호 봉 시작 m = 30~300.
  진입 = 다음 봉 시가, 손절 1.5%(sd), 익절 3.0%(tp), 보유 120분(T.trade), 하루 최대 2회, 포지션 하나.
  왜 통할 것 같은가: 가격 노이즈를 상태공간으로 걸러 '추세가 통계적으로 유의한 순간'만 잡으므로 가짜 신호가 적다.
  왜 안 통할 것 같은가: 추세가 유의해진 시점은 이미 늦어 손절 1.5% 안에서 반전하는 일이 많다. 노이즈 분산을 사람이 정한 고정값에 맞춘다(과적합 없음, 그러나 적합성도 없음).
  사후 착시 위험: 낮음 (분산값·문턱 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f050_kalman_trend.py --smoke
  python3 research/harness.py lock research/tests/f050_kalman_trend.py "설명"
  sh research/py.sh research/tests/f050_kalman_trend.py
"""
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-KALMAN"
R_OBS, Q_L, Q_S, Z_THR = 0.002 ** 2, 0.0008 ** 2, 0.0001 ** 2, 2.0
SD, TP, HOLD, MAX_DAY = 0.015, 0.03, 120, 2


def kalman_z(cl):
    L, S = math.log(cl[0]), 0.0
    P = [[1e-4, 0.0], [0.0, 1e-6]]
    zs = [None]
    for c in cl[1:]:
        y = math.log(c)
        # 예측
        L_p, S_p = L + S, S
        Pp = [[P[0][0] + P[0][1] + P[1][0] + P[1][1] + Q_L, P[0][1] + P[1][1]],
              [P[1][0] + P[1][1], P[1][1] + Q_S]]
        # 갱신 (관측 = L)
        sv = Pp[0][0] + R_OBS
        K0, K1 = Pp[0][0] / sv, Pp[1][0] / sv
        inn = y - L_p
        L, S = L_p + K0 * inn, S_p + K1 * inn
        P = [[(1 - K0) * Pp[0][0], (1 - K0) * Pp[0][1]],
             [Pp[1][0] - K1 * Pp[0][0], Pp[1][1] - K1 * Pp[0][1]]]
        zs.append(S / math.sqrt(P[1][1]) if P[1][1] > 0 else 0.0)
    return zs


def day_trades(by_day, days_all, d):
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    if i0 >= len(bs):
        return []
    z = kalman_z([b["c"] for b in bs])
    out = []
    for j in range(max(i0, 1), len(bs) - 1):
        b = bs[j]
        if len(out) >= MAX_DAY or not (30 <= b["m"] <= 300) or z[j] is None or z[j - 1] is None:
            continue
        up = z[j] > Z_THR and z[j - 1] <= Z_THR
        dn = z[j] < -Z_THR and z[j - 1] >= -Z_THR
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
