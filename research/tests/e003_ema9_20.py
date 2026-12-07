# -*- coding: utf-8 -*-
"""
e003_ema9_20 — 5분봉 9/20 EMA 교차 + VWAP 같은 쪽 (보조지표: 이동평균 교차)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-EMA9-20
  규칙: 5분봉 종가 기준 EMA9 가 EMA20 을 위로 교차(직전 봉 EMA9 ≤ EMA20, 이번 봉 EMA9 > EMA20)하고 종가 > VWAP 이면 롱.
        아래로 교차 + 종가 < VWAP 이면 숏. EMA 는 직전 3거래일 5분봉부터 이어 계산(예열). 신호 봉 시작 10:00~15:00, 진입 = 다음 봉 시가.
        손절 = 최근 5봉(신호 봉 포함) 극값, 익절 2R, 반대 방향 교차 봉이 끝나면 그 시점 1분봉 종가에 청산. 보유 120분. 하루 최대 2회.
  값의 출처: 9/20 EMA 는 데이트레이더 표준 조합
  왜 통할 것 같은가: 추세 전환 초입을 잡고 반대 교차로 손실을 자름.
  왜 안 통할 것 같은가: 횡보에선 교차가 연달아 나와 휩쏘. 교차는 지연 지표라 이미 움직인 뒤에 들어감.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-EMA9-20"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
ONE = timedelta(minutes=1)


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    cl = [b["c"] for b in bs]
    e9, e20 = T.ema(cl, 9), T.ema(cl, 20)
    n = len(c["b5"])
    cross = [0] * n     # +1 상향 / -1 하향 교차 (그 봉이 끝난 시점)
    for k in range(n):
        j = i0 + k
        if j == 0 or None in (e9[j], e20[j], e9[j - 1], e20[j - 1]):
            continue
        if e9[j - 1] <= e20[j - 1] and e9[j] > e20[j]:
            cross[k] = 1
        elif e9[j - 1] >= e20[j - 1] and e9[j] < e20[j]:
            cross[k] = -1
    out = []
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or not cross[i]:
            continue
        side = cross[i]
        v = c["vw"][i]
        if v is None or side * (b["c"] - v) <= 0:
            continue
        w = c["b5"][max(0, i - 4):i + 1]
        stop = min(x["l"] for x in w) if side > 0 else max(x["h"] for x in w)
        ends = {T.t_utc(d, c["b5"][k]["m"] + 5) for k in range(i + 1, n) if cross[k] == -side}
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY,
                exit_fn=lambda k, x, ends=ends: (x[0] + ONE) in ends)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
