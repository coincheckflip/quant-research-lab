# -*- coding: utf-8 -*-
"""
e015_supertrend — 슈퍼트렌드(10,3) 방향 전환 + ADX(14) > 25 (보조지표: 추세 추종)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-SUPERTREND
  규칙: 5분봉 슈퍼트렌드(ATR 10, 배수 3). 방향이 하락→상승으로 바뀐 봉이 끝났을 때 ADX(14) > 25 이면 롱, 상승→하락이면 숏.
        손절 = 그 봉에서의 슈퍼트렌드 선 가격, 반대 방향 전환 마감 시 청산(지표 청산), 최대 보유 120분. 익절 없음.
        신호 봉 시작 10:00~15:00(m 30~330), 진입 = 다음 봉 시가, 하루 최대 2회. 직전 3거래일 5분봉으로 예열.
  값의 출처: 슈퍼트렌드 기본값 (10, 3), ADX 임계 25 — TradingView 기본/통념.
  왜 통할 것 같은가: ADX 가 추세 강도를 확인해 횡보 휩쏘를 거름.
  왜 안 통할 것 같은가: 3 ATR 선은 SOXL 5분봉에서 멀어 손절폭이 크고(4% 넘으면 패스), 전환 시점이 늦음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-SUPERTREND"
WIN_A, WIN_B = 30, 330
HOLD = 120
ADX_MIN = 25
MAX_PER_DAY = 2
ONE = timedelta(minutes=1)


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    line, dr = T.supertrend(bs, 10, 3.0)
    ax, _, _ = T.adx(bs, 14)
    b5 = c["b5"]
    n = len(b5)
    flip = [0] * n
    for k in range(n):
        j = i0 + k
        if j == 0 or dr[j] is None or dr[j - 1] is None:
            continue
        if dr[j] != dr[j - 1]:
            flip[k] = dr[j]
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or not flip[i]:
            continue
        a = ax[i0 + i]
        if a is None or a <= ADX_MIN:
            continue
        side = flip[i]
        ends = {T.t_utc(d, b5[k]["m"] + 5) for k in range(i + 1, n) if flip[k] == -side}
        E.enter(out, c, i, side, stop=line[i0 + i], hold=HOLD, tag=FAMILY,
                exit_fn=lambda k, x, ends=ends: (x[0] + ONE) in ends)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
