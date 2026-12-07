# -*- coding: utf-8 -*-
"""
g017_adr_exhaust2 — g005 의 2번째: 연료 문턱 1.3 → 1.0

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ADR-EXHAUST   (2번째)
  바꾼 것 하나: 연료 문턱 > 1.3 → > 1.0 (오늘 범위가 20일 평균 일 범위 이상). 나머지(극값 방향 정의·반전 봉 조건·손절 = 극값 ±0.1%·익절 VWAP·11:00~15:00·하루 1회)는 g005 와 같다.
  이유: 출처('ADR 100~130% 도달 = 소진') 의 아래 끝 값이고, g005 는 65회로 매매 수 조건(110)에 못 미쳤다 — 같은 규칙의 문턱을 출처가 말하는 범위의 다른 끝으로.
  사후 착시 위험: 중간 (g005 결과: 65회 −0.04R 앞 +7.9R 뒤 −10.3R 를 본 뒤의 시험).
  왜 통할 것 같은가 / 안 통할 것 같은가: g005 와 같음. 문턱이 낮아지면 소진이 덜 된 날이 섞여 역추세가 더 자주 틀릴 위험.
  같은 계열 몇 번째: 2번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402
from g004_adr_fuel import adr_pct  # noqa: E402

FAMILY = "G-ADR-EXHAUST"
FUEL_MIN = 1.0
WIN_A, WIN_B = 90, 330


def day_trades(by_day, d):
    adr = adr_pct(by_day, d)
    if adr is None:
        return []
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    vw, _ = T.vwap_bands(b5)
    for i in range(1, len(b5) - 1):
        b = b5[i]
        if not (WIN_A <= b["m"] <= WIN_B) or vw[i] is None:
            continue
        hi = max(x["h"] for x in b5[:i + 1])
        lo = min(x["l"] for x in b5[:i + 1])
        if ((hi - lo) / b5[0]["o"]) / adr <= FUEL_MIN:
            continue
        up = b["c"] > b5[0]["o"]
        if up and b["c"] < b["o"] and b["c"] < b5[i - 1]["l"]:
            side, stop = -1, hi * 1.001
        elif (not up) and b["c"] > b["o"] and b["c"] > b5[i - 1]["h"]:
            side, stop = 1, lo * 0.999
        else:
            continue
        t = T.trade(b1, d, b["m"] + 5, side, stop=stop, target=vw[i], hold=400, tag=FAMILY)
        if t:
            return [t]
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
