# -*- coding: utf-8 -*-
"""
f051_er_switch — 효율비(ER) 국면 스위치 — 추세일 땐 추종, 횡보일 땐 VWAP 밴드 역추세

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-ER-SWITCH   (학습·선택 없음 — '스스로 적응하는 지표' 한 규칙을 oos 그대로 판정)
  지표: ER(10) = |c[j] − c[j−10]| / Σ_{k=j−9..j}|c[k] − c[k−1]| (5분 종가, 직전 3거래일로 예열).
  신호 봉 j(시작 m = 30~300):
    · ER ≥ 0.60 이고 10봉 수익률 |c[j]/c[j−10] − 1| ≥ 0.5% → 그 방향 추종(10봉 변화 부호).
    · ER ≤ 0.20 이고 종가가 당일 VWAP ∓ 1.5σ(T.vwap_bands) 바깥이면 → 역추세(VWAP 아래면 롱, 위면 숏).
  진입 = 다음 봉 시가, 손절 1.5%(sd), 익절 1.5%(tp), 보유 60분(T.trade), 하루 최대 3회, 포지션 하나.
  왜 통할 것 같은가: 시장 상태(효율)를 지표가 스스로 읽어 추종과 역추세를 갈아탄다 — 두 방식의 실패 구간을 서로 피한다는 가정.
  왜 안 통할 것 같은가: f021·f036 의 갈아타기도 모두 약했고, 추종·역추세 각각이 E 계열에서 불통과였다. 대칭 1.5%/1.5% 는 비용 0.1R 을 먼저 이겨야 한다.
  사후 착시 위험: 낮음 (문턱 0.60/0.20·1.5σ 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f051_er_switch.py --smoke
  python3 research/harness.py lock research/tests/f051_er_switch.py "설명"
  sh research/py.sh research/tests/f051_er_switch.py
"""
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-ER-SWITCH"
N_ER, ER_HI, ER_LO, MOVE_MIN, K_SIG = 10, 0.60, 0.20, 0.005, 1.5
SD, TP, HOLD, MAX_DAY = 0.015, 0.015, 60, 3


def day_trades(by_day, days_all, d):
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    if i0 >= len(bs):
        return []
    cl = [b["c"] for b in bs]
    vw, sg = T.vwap_bands(bs[i0:])
    out = []
    for j in range(max(i0, N_ER + 1), len(bs) - 1):
        b = bs[j]
        if len(out) >= MAX_DAY or not (30 <= b["m"] <= 300):
            continue
        vol = sum(abs(cl[k] - cl[k - 1]) for k in range(j - N_ER + 1, j + 1))
        er = abs(cl[j] - cl[j - N_ER]) / vol if vol > 0 else 0.0
        mv = cl[j] / cl[j - N_ER] - 1
        side = 0
        if er >= ER_HI and abs(mv) >= MOVE_MIN:
            side = 1 if mv > 0 else -1
        elif er <= ER_LO and vw[j - i0] is not None and sg[j - i0]:
            v, s = vw[j - i0], sg[j - i0]
            side = 1 if cl[j] < v - K_SIG * s else (-1 if cl[j] > v + K_SIG * s else 0)
        if not side:
            continue
        m_in = b["m"] + 5
        if out and T.t_utc(d, m_in) < out[-1]["t_out"]:
            continue
        t = T.trade(by_day[d], d, m_in, side, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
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
