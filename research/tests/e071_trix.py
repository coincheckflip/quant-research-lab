# -*- coding: utf-8 -*-
"""
e071_trix — TRIX(15) 0선 교차 + VWAP 같은 쪽 (보조지표: 삼중 지수평활 모멘텀)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-TRIX
  규칙: 5분봉 종가의 EMA(15)를 세 번 겹친 값의 1봉 변화율 = TRIX (직전 3일 봉으로 예열). TRIX 가 0 아래에서 위로 → 롱(VWAP 위일 때만), 0 위에서 아래로 → 숏(VWAP 아래일 때만).
        다음 봉 시가 진입, 10:00~15:00(m 30~330), 손절 = 최근 5봉 극값, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Jack Hutson TRIX 표준 기간 15.
  왜 통할 것 같은가: 삼중 평활이라 잡음 신호 적고 추세 전환을 일찍 잡음.
  왜 안 통할 것 같은가: e003(EMA 교차)·e010(MACD) 모두 −0.1R. 같은 추세 지표 계열.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-TRIX"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2


def ema_none(x, n):
    """None 앞부분을 건너뛰는 EMA"""
    out, k, prev = [None] * len(x), 2 / (n + 1), None
    for i, v in enumerate(x):
        if v is None:
            continue
        prev = v if prev is None else prev + k * (v - prev)
        out[i] = prev
    return out


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    e3 = ema_none(ema_none(ema_none([x["c"] for x in bs], 15), 15), 15)
    tx = [None] + [(e3[j] / e3[j - 1] - 1) if e3[j] and e3[j - 1] else None for j in range(1, len(bs))]
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < 60 or tx[j] is None or tx[j - 1] is None:
            continue
        vw = c["vw"][i]
        if tx[j - 1] <= 0 < tx[j] and b["c"] > vw:
            side, stop = 1, min(x["l"] for x in bs[j - 4:j + 1])
        elif tx[j - 1] >= 0 > tx[j] and b["c"] < vw:
            side, stop = -1, max(x["h"] for x in bs[j - 4:j + 1])
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
