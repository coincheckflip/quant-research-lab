# -*- coding: utf-8 -*-
"""
e053_holy_grail — 라슈케 '성배' 셋업 (보조지표: ADX + 20 EMA 눌림)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-HOLY-GRAIL
  규칙: 5분봉 ADX(14) > 30 이고 ADX 상승 중(직전 봉보다 큼). +DI > −DI 면 롱 준비 / −DI > +DI 면 숏 준비.
        봉 i−1 이 20 EMA 에 닿고(롱: 저가 ≤ EMA20, 숏: 고가 ≥ EMA20) 봉 i 의 종가가 봉 i−1 의 고가 위(롱)/저가 아래(숏)로 마감 → 다음 봉 시가 진입.
        신호 10:00~15:00(m 30~330, 직전 3일 봉으로 예열), 손절 = 두 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Linda Raschke 'Street Smarts' Holy Grail (ADX 30, EMA 20).
  왜 통할 것 같은가: 강한 추세의 첫 눌림은 재개 확률이 높다는 고전.
  왜 안 통할 것 같은가: ADX>30 은 5분봉에선 드물고 늦음. 눌림형(e023) −0.14R.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-HOLY-GRAIL"
ADX_MIN = 30
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    ax, pdi, mdi = T.adx(bs, 14)
    e20 = T.ema([x["c"] for x in bs], 20)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        if None in (ax[j - 1], ax[j - 2], pdi[j - 1], mdi[j - 1], e20[j - 1]):
            continue
        if ax[j - 1] <= ADX_MIN or ax[j - 1] <= ax[j - 2]:
            continue
        p = c["b5"][i - 1]
        if pdi[j - 1] > mdi[j - 1] and p["l"] <= e20[j - 1] and b["c"] > p["h"]:
            side, stop = 1, min(b["l"], p["l"]) * (1 - BUF)
        elif mdi[j - 1] > pdi[j - 1] and p["h"] >= e20[j - 1] and b["c"] < p["l"]:
            side, stop = -1, max(b["h"], p["h"]) * (1 + BUF)
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
