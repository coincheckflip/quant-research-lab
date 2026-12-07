# -*- coding: utf-8 -*-
"""
f056_volscaled_vwapband — VWAP ± 1.5σ 평균회귀의 손절을 직전 변동성(ATR10%)에 비례시킨다 (f052 아이디어의 두 번째 일반성 시험)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-VOLSCALED-VWAPBAND   (학습 없음 — oos 그대로 판정)
  신호: 5분봉 종가가 당일 누적 VWAP − 1.5σ(T.vwap_bands) 아래이면 롱, VWAP + 1.5σ 위이면 숏. 신호 봉 시작 m = 30~150(10:00~12:00), 하루 최대 2회, 포지션 하나. 진입 = 다음 봉 시가.
  A = T.daily_atr(d, 10)/전일 종가 (없으면 매매 안 함). 손절 sd = 0.4×A, 목표 = 신호 봉 시점의 VWAP 가격(복귀), 보유 120분(T.trade: 목표가 진입가보다 불리한 쪽이면 매매 안 함).
  왜 통할 것 같은가: 변동성이 큰 날은 밴드 이탈 뒤 되돌림 폭도 크므로 손절을 넓게, 작은 날은 좁게 — 고정 %보다 레짐에 맞다.
  왜 안 통할 것 같은가: 밴드 이탈 신호 자체가 f044·e004 에서 비용 후 마이너스였다. 손절 폭을 맞춰도 추세일 이탈은 여전히 손실.
  사후 착시 위험: 중간 (f052 결과를 본 뒤 만든 일반화 시험).

트랙 F. 실행
  sh research/py.sh research/tests/f056_volscaled_vwapband.py --smoke
  python3 research/harness.py lock research/tests/f056_volscaled_vwapband.py "설명"
  sh research/py.sh research/tests/f056_volscaled_vwapband.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-VOLSCALED-VWAPBAND"
K_SIG, K_SD, HOLD, MAX_DAY = 1.5, 0.4, 120, 2


def day_trades(by, d):
    pcl, atr = T.prev_ohlc(d), T.daily_atr(d, 10)
    if pcl is None or atr is None:
        return []
    A = atr / pcl["c"]
    b5 = T.bars(by[d], d, 5)
    vw, sg = T.vwap_bands(b5)
    out = []
    for j in range(len(b5) - 1):
        b = b5[j]
        if len(out) >= MAX_DAY or not (30 <= b["m"] <= 150) or vw[j] is None or not sg[j]:
            continue
        side = 1 if b["c"] < vw[j] - K_SIG * sg[j] else (-1 if b["c"] > vw[j] + K_SIG * sg[j] else 0)
        if not side:
            continue
        m_in = b["m"] + 5
        if out and T.t_utc(d, m_in) < out[-1]["t_out"]:
            continue
        t = T.trade(by[d], d, m_in, side, sd=K_SD * A, target=vw[j], hold=HOLD, tag=FAMILY)
        if t:
            out.append(t)
    return out


def oos_trades(smoke=False):
    by, days = H.data("oos")
    if smoke:
        days = [d for d in days if d <= date(2025, 4, 30)]
    tr = []
    for d in days:
        tr += day_trades(by, d)
    return tr


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
