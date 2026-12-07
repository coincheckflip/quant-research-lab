# -*- coding: utf-8 -*-
"""
e049_elder — 엘더 3중 스크린 (보조지표: Alexander Elder, Trading for a Living)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ELDER
  규칙: 스크린1 = 30분봉 EMA(13) 방향(가장 최근 '완성된' 30분봉 EMA 가 그 직전보다 높으면 상승, 낮으면 하락; 직전 6일 봉으로 예열).
        스크린2 = 5분봉 Force Index(2) (= (종가−직전 종가)×거래량의 2봉 EMA). 상승 추세에서 FI(2) < 0 (눌림) → 롱 준비, 하락 추세에서 FI(2) > 0 → 숏 준비.
        스크린3 = 준비 상태(직전 봉 i−1 의 FI(2) 조건)에서 봉 i 의 종가가 봉 i−1 의 고가 위(롱)/저가 아래(숏)로 마감 → 다음 봉 시가 진입.
        신호 10:00~15:00(m 30~330), 손절 = 두 봉(i−1,i)의 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Elder 의 EMA(13)·Force Index(2) 표준값, 3번째 스크린은 '직전 봉 고가 돌파'.
  왜 통할 것 같은가: 큰 추세 방향의 얕은 눌림 매수(②와 다른 지표 구성).
  왜 안 통할 것 같은가: e023(15분 추세 + RSI 리셋) 이 −0.14R. 눌림 매매가 일반적으로 비용에 눌림.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ELDER"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    fi_raw = [0.0] + [(bs[k]["c"] - bs[k - 1]["c"]) * bs[k]["v"] for k in range(1, len(bs))]
    fi = T.ema(fi_raw, 2)
    b30, j0 = T.bars_hist(by_day, days_all, d, 30, back=6)
    e13 = T.ema([x["c"] for x in b30], 13)
    pos = {(x["d"], x["m"]): k for k, x in enumerate(b30)}
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1 or fi[j - 1] is None:
            continue
        s = ((b["m"] + 5) // 30) * 30 - 30          # 가장 최근 완성된 30분봉 시작 분
        k = pos.get((d, s)) if s >= 0 else j0 - 1
        if k is None or k < 1 or e13[k] is None or e13[k - 1] is None:
            continue
        trend = 1 if e13[k] > e13[k - 1] else (-1 if e13[k] < e13[k - 1] else 0)
        p = c["b5"][i - 1]
        if trend > 0 and fi[j - 1] < 0 and b["c"] > p["h"]:
            side, stop = 1, min(b["l"], p["l"]) * (1 - BUF)
        elif trend < 0 and fi[j - 1] > 0 and b["c"] < p["l"]:
            side, stop = -1, max(b["h"], p["h"]) * (1 + BUF)
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
