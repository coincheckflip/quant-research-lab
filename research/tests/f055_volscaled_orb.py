# -*- coding: utf-8 -*-
"""
f055_volscaled_orb — 오프닝 레인지(15분) 돌파 추종의 손절·익절을 직전 변동성(ATR10%)에 비례시킨다 (f052 의 '변동성 비례' 아이디어를 ORB 에 적용하는 일반성 시험)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-VOLSCALED-ORB   (학습 없음 — oos 그대로 판정)
  신호: 09:45(m=15) 이후 첫 5분봉 종가가 개장 15분 고가 위(+1)/저가 아래(−1), 신호 봉 시작 m = 15~120, 하루 첫 신호만, 진입 = 다음 봉 시가.
  A = T.daily_atr(d, 10)/전일 종가 (그날 미포함; 없으면 매매 안 함). 손절 sd = 0.4×A, 익절 = 손절폭의 2 배(tp_R=2), 보유 120분. (T.trade: 손절폭이 0.5%~4% 밖이면 처리 규칙대로)
  왜 통할 것 같은가: f052 에서 변동성 비례가 ② 틀을 개선했다. 같은 원리가 돌파 매매의 손절·익절 폭에도 맞다(고정 %는 변동성 레짐에 따라 너무 좁거나 넓다).
  왜 안 통할 것 같은가: ORB 계열 E 가설(e001·e007 등)은 모두 불통과였다. 손절만 바꿔서는 진입 우위가 안 생긴다.
  사후 착시 위험: 중간 (f052 결과를 본 뒤 만든 일반화 시험).

트랙 F. 실행
  sh research/py.sh research/tests/f055_volscaled_orb.py --smoke
  python3 research/harness.py lock research/tests/f055_volscaled_orb.py "설명"
  sh research/py.sh research/tests/f055_volscaled_orb.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-VOLSCALED-ORB"
OR_MIN, WIN_A, WIN_B, K_SD, TP_R, HOLD = 15, 15, 120, 0.4, 2.0, 120


def day_trades(by, d):
    pcl, atr = T.prev_ohlc(d), T.daily_atr(d, 10)
    if pcl is None or atr is None:
        return []
    A = atr / pcl["c"]
    orr = T.opening_range(by[d], d, OR_MIN)
    if not orr:
        return []
    b5 = T.bars(by[d], d, 5)
    for i, b in enumerate(b5):
        if not (WIN_A <= b["m"] <= WIN_B) or i + 1 >= len(b5):
            continue
        s = 1 if b["c"] > orr["h"] else (-1 if b["c"] < orr["l"] else 0)
        if s:
            t = T.trade(by[d], d, b["m"] + 5, s, sd=K_SD * A, tp_R=TP_R, hold=HOLD, tag=FAMILY)
            return [t] if t else []
    return []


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
