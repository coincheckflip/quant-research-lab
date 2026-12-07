# -*- coding: utf-8 -*-
"""
e024_rsi_div — RSI(14) 다이버전스 반전 (보조지표: 가격-모멘텀 괴리)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-RSI-DIV
  규칙: 그날 5분봉 스윙 저점(좌우 3봉; 오른쪽 3봉이 끝나야 확정). 새로 확정된 스윙 저점의 가격이 같은 날 직전 스윙 저점보다 낮고
        그 스윙 봉의 RSI(14)는 직전 스윙 저점 봉의 RSI 보다 높으면 '강세 다이버전스'. 확정 봉(신호 봉) 뒤 3봉 안에 5분봉 종가가 신호 봉 고가를
        넘으면 롱(그 봉 다음 봉 시가 진입). 스윙 고점 대칭(고점이 더 높은데 RSI 가 더 낮음, 신호 봉 저가 아래 마감 → 숏).
        손절 = 스윙 저점(고점) ∓0.1%, 익절 = VWAP 또는 2R 중 가까운 것(VWAP 이 수익 쪽이고 2R 보다 가까울 때만), 보유 120분.
        트리거 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회, 한 다이버전스에 한 번. RSI 는 직전 3거래일로 예열.
  값의 출처: Cardwell/Wilder 의 RSI 다이버전스 (RSI 14, 스윙 좌우 3봉은 lib_ta 기본).
  왜 통할 것 같은가: 가격 신저점에 모멘텀이 못 따라오면 매도 소진.
  왜 안 통할 것 같은가: 추세일에는 다이버전스가 연달아 나오고 계속 하락. 확정이 3봉 늦어 반전의 초반을 놓침.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-RSI-DIV"
WIN_A, WIN_B = 30, 330
HOLD = 120
BUF = 0.001
MAX_PER_DAY = 2
WAIT = 3


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    rs = T.rsi([b["c"] for b in bs], 14)
    b5, vw = c["b5"], c["vw"]
    sw = T.swing_points(b5, 3, 3)
    lows = [(cf, p, si) for (cf, k, p, si) in sw if k == "L"]
    highs = [(cf, p, si) for (cf, k, p, si) in sw if k == "H"]
    cands = []   # (신호 봉 위치 cf, side, 스윙 가격, 스윙 위치)
    for seq, side in ((lows, 1), (highs, -1)):
        for a in range(1, len(seq)):
            cf, p, si = seq[a]
            _, p0, si0 = seq[a - 1]
            r1, r0 = rs[i0 + si], rs[i0 + si0]
            if r1 is None or r0 is None:
                continue
            if side > 0 and p < p0 and r1 > r0:
                cands.append((cf, side, p, si))
            elif side < 0 and p > p0 and r1 < r0:
                cands.append((cf, side, p, si))
    cands.sort()
    out = []
    for cf, side, p, si in cands:
        if len(out) >= MAX_PER_DAY:
            break
        sig = b5[cf]
        for j in range(cf + 1, min(cf + 1 + WAIT, len(b5))):
            bj = b5[j]
            if not (WIN_A <= bj["m"] <= WIN_B):
                continue
            ok = bj["c"] > sig["h"] if side > 0 else bj["c"] < sig["l"]
            if not ok:
                continue
            e = E.next_open(c, j)
            if e is None:
                break
            stop = p * (1 - BUF) if side > 0 else p * (1 + BUF)
            sd = side * (e - stop) / e
            if sd <= 0:
                break
            tgt = e * (1 + side * 2 * max(sd, 0.005))
            v = vw[j]
            if v is not None and side * (v - e) > 0 and side * (v - tgt) < 0:
                tgt = v
            E.enter(out, c, j, side, stop=stop, target=tgt, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
