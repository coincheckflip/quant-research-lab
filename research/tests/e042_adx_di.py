# -*- coding: utf-8 -*-
"""
e042_adx_di — +DI/−DI 교차 + ADX 추세 확인 (보조지표: 와일더 DMI)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ADX-DI
  규칙: 5분봉 ADX(14) > 25 이고 +DI 가 −DI 를 아래→위로 교차한 봉 → 롱(−DI 가 +DI 를 위→아래 교차는 숏). 다음 봉 시가 진입.
        신호 10:00~15:00(m 30~330), 손절 = 최근 5봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회. (이전 3일 봉으로 예열)
  값의 출처: Wilder 'New Concepts in Technical Trading Systems' DMI(14), ADX>25 추세 확인.
  왜 통할 것 같은가: 추세 강도 + 방향 동시 확인.
  왜 안 통할 것 같은가: 5분 교차는 휩쏘 많음 (e003·e010·e015 추세추종 −0.01~−0.12R).
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ADX-DI"
ADX_MIN = 25
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    ax, pdi, mdi = T.adx(bs, 14)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < 1:
            continue
        if None in (ax[j], pdi[j], mdi[j], pdi[j - 1], mdi[j - 1]) or ax[j] <= ADX_MIN:
            continue
        if pdi[j - 1] <= mdi[j - 1] and pdi[j] > mdi[j]:
            side = 1
        elif pdi[j - 1] >= mdi[j - 1] and pdi[j] < mdi[j]:
            side = -1
        else:
            continue
        w = c["b5"][max(0, i - 4):i + 1]
        stop = min(x["l"] for x in w) * (1 - BUF) if side > 0 else max(x["h"] for x in w) * (1 + BUF)
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
