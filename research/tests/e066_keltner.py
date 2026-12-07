# -*- coding: utf-8 -*-
"""
e066_keltner — 켈트너 채널 상단/하단 돌파 추종 (보조지표: Keltner EMA20 ± 2×ATR10)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-KELTNER
  규칙: 5분봉 켈트너 채널 = EMA(20) ± 2×ATR(10) (직전 3일 봉으로 예열). 종가가 상단 위로 처음 마감(직전 종가는 상단 이하) → 롱, 하단 아래로 처음 마감 → 숏.
        다음 봉 시가 진입, 신호 10:00~15:00(m 30~330), 손절 = 채널 중심선(EMA20), 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Chester Keltner / Raschke 변형의 표준 (20, 2, 10). 
  왜 통할 것 같은가: 변동성 확장 돌파 추종.
  왜 안 통할 것 같은가: e029(도치안) −0.02R, e019(스퀴즈) −0.09R. 채널 돌파는 되돌림 잦음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-KELTNER"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    cl = [x["c"] for x in bs]
    ma, at = T.ema(cl, 20), T.atr(bs, 10)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < 1 or None in (ma[j], at[j], ma[j - 1], at[j - 1]):
            continue
        up, dn = ma[j] + 2 * at[j], ma[j] - 2 * at[j]
        up0, dn0 = ma[j - 1] + 2 * at[j - 1], ma[j - 1] - 2 * at[j - 1]
        if b["c"] > up and cl[j - 1] <= up0:
            side = 1
        elif b["c"] < dn and cl[j - 1] >= dn0:
            side = -1
        else:
            continue
        E.enter(out, c, i, side, stop=ma[j], tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
