# -*- coding: utf-8 -*-
"""
e023_15m_trend — 15분봉 추세 + 5분 RSI 리셋 (보조지표: 상위 시간대 추세 속 눌림)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-15M-TREND
  규칙: 완성된 마지막 15분봉 종가가 15분봉 EMA(20) 위(롱)/아래(숏). 5분봉 RSI(14)가 직전 봉에서 40 이상 50 미만이었다가 이번 봉 종가에서 50 이상으로
        올라서면 롱 ('추세 속 RSI 리셋'). 숏은 직전 봉 RSI 50 초과 60 이하였다가 이번 봉에서 50 이하로 내려오면.
        손절 = 최근 5개 5분봉 극값(롱 저가 / 숏 고가), 익절 2R, 보유 120분, 진입 = 다음 봉 시가.
        신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회. 직전 3거래일 봉으로 예열.
  값의 출처: 'RSI 40~50 구간이 상승 추세의 눌림 지지' — Cardwell/Brown 의 RSI 범위 규칙(상승 추세에서 RSI 40~80 범위), EMA 20 은 통념.
  왜 통할 것 같은가: 상위 시간대 추세 방향의 얕은 눌림 후 재개를 노림.
  왜 안 통할 것 같은가: 5분 RSI 가 50 을 넘나드는 일이 잦아 신호가 많은 대신 질이 낮음. 15분 EMA 20 필터가 느림.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-15M-TREND"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    rs = T.rsi([b["c"] for b in bs], 14)
    b15, j0 = T.bars_hist(by_day, days_all, d, 15, back=3)
    e15 = T.ema([b["c"] for b in b15], 20)
    pos15 = {(b["d"], b["m"]): k for k, b in enumerate(b15)}
    b5 = c["b5"]
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        k = pos15.get((d, ((b["m"] - 10) // 15) * 15))   # 5분봉 i 가 끝난 시점에 완성된 마지막 15분봉
        if k is None or e15[k] is None:
            continue
        r1, r0 = rs[i0 + i], rs[i0 + i - 1]
        if r1 is None or r0 is None:
            continue
        up = b15[k]["c"] > e15[k]
        dn = b15[k]["c"] < e15[k]
        side = 0
        if up and 40 <= r0 < 50 and r1 >= 50:
            side = 1
        elif dn and 50 < r0 <= 60 and r1 <= 50:
            side = -1
        if not side:
            continue
        w = b5[max(0, i - 4):i + 1]
        stop = min(x["l"] for x in w) if side > 0 else max(x["h"] for x in w)
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
