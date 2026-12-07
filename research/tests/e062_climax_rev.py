# -*- coding: utf-8 -*-
"""
e062_climax_rev — 거래량 클라이맥스 반전 (지지·저항: 당일 저점/고점의 소진 / 거래량 3배 + 거부 꼬리)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CLIMAX-REV
  규칙: 5분봉 거래량 ≥ 직전 20봉(전일 봉 포함) 평균 ×3 이고, 그 봉의 저가가 그날 이전 봉들의 최저가를 깼고(신저점) 종가가 봉 범위의 상단 50% 이상 → 롱.
        고가가 그날 이전 봉 최고가를 넘었고(신고점) 종가가 범위 하단 50% 이하 → 숏. 다음 봉 시가 진입, 신호 10:00~15:00(m 30~330),
        손절 = 신호 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Wyckoff/Weis 'selling/buying climax' — 거래량 폭발 + 신저점에서 되돌려 마감. 3배·상단 50% 는 시험 전 고정 (e033 은 같은 방향 추종형이었음).
  왜 통할 것 같은가: 투매 소진 뒤 반등.
  왜 안 통할 것 같은가: 신저점 거래량 폭발은 추세 가속일 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CLIMAX-REV"
VOLX = 3.0
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    b5 = c["b5"]
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < 20 or i < 1:
            continue
        av = sum(x["v"] for x in bs[j - 20:j]) / 20
        if av <= 0 or b["v"] < VOLX * av:
            continue
        rng = b["h"] - b["l"]
        if rng <= 0:
            continue
        lod = min(x["l"] for x in b5[:i])
        hod = max(x["h"] for x in b5[:i])
        if b["l"] < lod and b["c"] >= b["l"] + 0.5 * rng:
            side, stop = 1, b["l"] * (1 - BUF)
        elif b["h"] > hod and b["c"] <= b["l"] + 0.5 * rng:
            side, stop = -1, b["h"] * (1 + BUF)
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
