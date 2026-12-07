# -*- coding: utf-8 -*-
"""
e014_rsi2 — 코너스 RSI(2) 평균회귀, 장중판 (보조지표: RSI(2) + 일봉 50일 평균 추세 필터)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-RSI2
  규칙: 5분봉 RSI(2). 가격(5분봉 종가) > 전일까지 50일 종가 평균 이고 RSI(2) < 10 → 롱, RSI(2) > 70 마감 시 청산(지표 청산).
        가격 < 50일 평균 이고 RSI(2) > 90 → 숏, RSI(2) < 30 마감 시 청산.
        손절 2%(고정), 익절 없음, 최대 보유 120분(15:55 강제 청산). 신호 봉 시작 10:00~15:00(m 30~330), 진입 = 다음 봉 시가, 하루 최대 2회.
        RSI 는 직전 3거래일 5분봉으로 예열.
  값의 출처: Larry Connors 'Short Term Trading Strategies That Work' — RSI(2) <10 / >90, 청산 >70 / <30, 200일(여기선 50일) 추세 필터. 손절 2% 는 대기열 값.
  왜 통할 것 같은가: 상승 추세 안의 극단 과매도는 되돌아오는 경향(고전적 평균회귀).
  왜 안 통할 것 같은가: 원래 일봉 규칙 — 5분봉에선 노이즈. SOXL 3배라 2% 손절은 가까워 잦은 손절.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-RSI2"
WIN_A, WIN_B = 30, 330
HOLD = 120
STOP_SD = 0.02
MAX_PER_DAY = 2
ONE = timedelta(minutes=1)


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    sma50 = T.daily_sma(d, 50)
    out = []
    if sma50 is None:
        return out
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    r = T.rsi([b["c"] for b in bs], 2)
    b5 = c["b5"]
    n = len(b5)
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        ri = r[i0 + i]
        if ri is None:
            continue
        side = 0
        if b["c"] > sma50 and ri < 10:
            side = 1
        elif b["c"] < sma50 and ri > 90:
            side = -1
        if not side:
            continue
        ends = {T.t_utc(d, b5[k]["m"] + 5) for k in range(i + 1, n)
                if r[i0 + k] is not None and ((side > 0 and r[i0 + k] > 70) or (side < 0 and r[i0 + k] < 30))}
        E.enter(out, c, i, side, sd=STOP_SD, hold=HOLD, tag=FAMILY,
                exit_fn=lambda k, x, ends=ends: (x[0] + ONE) in ends)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
