# -*- coding: utf-8 -*-
"""
e038_psar — 파라볼릭 SAR 전환 + 15분 EMA 추세 필터 (보조지표: 추세 추종·후행 손절선)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PSAR
  규칙: 5분봉 파라볼릭 SAR (Wilder, 가속 0.02 시작·0.02 증가·최대 0.2, 직전 3거래일 봉부터 이어서 계산).
        SAR 가 상승으로 전환(가격이 SAR 위로 올라 SAR 가 가격 아래로 이동)한 봉이 끝났을 때 마지막 완성된 15분봉 종가가 15분 EMA(20) 위이면 롱,
        하락 전환 + 15분봉 종가가 EMA(20) 아래이면 숏. 진입 = 다음 봉 시가. 손절 = 전환 봉에서의 SAR 값, 청산 = 반대 방향 전환 마감 시(지표 청산), 익절 없음, 보유 120분.
        신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회.
  값의 출처: J. Welles Wilder 'New Concepts in Technical Trading Systems' — SAR 0.02/0.02/0.20 표준. 15분 EMA20 필터는 e023 과 같은 통념 값.
  왜 통할 것 같은가: SAR 은 추세 추종 + 후행 손절선을 한 번에 제공.
  왜 안 통할 것 같은가: 횡보에서 잦은 전환(휩쏘), 지표 청산 구조(e003·e010·e020)는 비용만 쌓였음. SAR 값 손절이 멀 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PSAR"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
AF0, AFSTEP, AFMAX = 0.02, 0.02, 0.2
ONE = timedelta(minutes=1)


def psar(bs):
    """(sar, dir) 리스트, dir +1 상승/-1 하락. 처음 봉은 None."""
    n = len(bs)
    sar, dr = [None] * n, [None] * n
    if n < 2:
        return sar, dr
    up = bs[1]["c"] >= bs[0]["c"]
    s = bs[0]["l"] if up else bs[0]["h"]
    ep = bs[1]["h"] if up else bs[1]["l"]
    af = AF0
    sar[1], dr[1] = s, 1 if up else -1
    for i in range(2, n):
        s = s + af * (ep - s)
        if up:
            s = min(s, bs[i - 1]["l"], bs[i - 2]["l"])
            if bs[i]["l"] < s:      # 하락 전환
                up, s, ep, af = False, ep, bs[i]["l"], AF0
            elif bs[i]["h"] > ep:
                ep, af = bs[i]["h"], min(af + AFSTEP, AFMAX)
        else:
            s = max(s, bs[i - 1]["h"], bs[i - 2]["h"])
            if bs[i]["h"] > s:      # 상승 전환
                up, s, ep, af = True, ep, bs[i]["h"], AF0
            elif bs[i]["l"] < ep:
                ep, af = bs[i]["l"], min(af + AFSTEP, AFMAX)
        sar[i], dr[i] = s, 1 if up else -1
    return sar, dr


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    sar, dr = psar(bs)
    b15, j0 = T.bars_hist(by_day, days_all, d, 15, back=3)
    e15 = T.ema([b["c"] for b in b15], 20)
    pos15 = {(b["d"], b["m"]): k for k, b in enumerate(b15)}
    b5 = c["b5"]
    n = len(b5)
    flip = [0] * n
    for k in range(n):
        j = i0 + k
        if j >= 2 and dr[j] is not None and dr[j - 1] is not None and dr[j] != dr[j - 1]:
            flip[k] = dr[j]
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or not flip[i]:
            continue
        k15 = pos15.get((d, ((b["m"] - 10) // 15) * 15))
        if k15 is None or e15[k15] is None:
            continue
        side = flip[i]
        if (side > 0 and b15[k15]["c"] <= e15[k15]) or (side < 0 and b15[k15]["c"] >= e15[k15]):
            continue
        ends = {T.t_utc(d, b5[k]["m"] + 5) for k in range(i + 1, n) if flip[k] == -side}
        E.enter(out, c, i, side, stop=sar[i0 + i], hold=HOLD, tag=FAMILY,
                exit_fn=lambda k, x, ends=ends: (x[0] + ONE) in ends)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
