# -*- coding: utf-8 -*-
"""
e094_bband_rev — 볼린저 밴드(20,2) 바깥 마감 후 밴드 안 복귀 평균회귀 (보조지표)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-BBAND-REV
  규칙: 5분봉(전 3일 예열 포함) 볼린저(20, 2). 이전 봉이 하단 밖에서 마감했고 이번 봉이 하단 안에서 양봉 마감 → 롱. 상단 대칭 → 숏.
        손절 = 두 봉 극값 ∓0.1%, 익절 = 중심선(20SMA)(현 진입가보다 0.3% 이상 멀 때만, 아니면 매매 안 함), 보유 120분.
        신호 10:00~14:30, 하루 최대 2회.
  값의 출처: Bollinger 'Bollinger on Bollinger Bands' 밴드 터치 후 복귀 = 평균회귀 신호(교과서 값 20, 2).
  왜 통할 것 같은가: 2σ 밖은 통계적으로 드문 이탈이라 복귀 확률이 높다는 전통 논리.
  왜 안 통할 것 같은가: SOXL 은 추세일에 밴드를 타고 걷는다(e028 VWAP 2σ 평균회귀 마이너스). 
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-BBAND-REV"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    cl = [x["c"] for x in bs]
    mid, up, lo = T.bbands(cl, 20, 2.0)
    for j, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or j < 1:
            continue
        k = i0 + j
        if mid[k] is None or mid[k - 1] is None or lo[k - 1] is None:
            continue
        a = bs[k - 1]
        if a["c"] < lo[k - 1] and b["c"] > lo[k] and b["c"] > b["o"]:
            e = c["b5"][j + 1]["o"] if j + 1 < len(c["b5"]) else None
            if e and mid[k] > e * 1.003:
                E.enter(out, c, j, 1, stop=min(a["l"], b["l"]) * (1 - BUF), target=mid[k], hold=HOLD, tag=FAMILY)
        elif a["c"] > up[k - 1] and b["c"] < up[k] and b["c"] < b["o"]:
            e = c["b5"][j + 1]["o"] if j + 1 < len(c["b5"]) else None
            if e and mid[k] < e * 0.997:
                E.enter(out, c, j, -1, stop=max(a["h"], b["h"]) * (1 + BUF), target=mid[k], hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
