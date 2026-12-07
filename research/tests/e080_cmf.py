# -*- coding: utf-8 -*-
"""
e080_cmf — 차이킨 자금흐름(CMF 20) 0선 교차 + VWAP 같은 쪽 (보조지표: Marc Chaikin Money Flow)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CMF
  규칙: 5분봉 CMF(20) = Σ20봉 [((종가−저가)−(고가−종가))/(고가−저가) × 거래량] / Σ20봉 거래량 (직전 3일 봉으로 예열).
        CMF 가 0 아래에서 위로 → 롱(종가 > VWAP 일 때), 0 위에서 아래로 → 숏(종가 < VWAP). 다음 봉 시가 진입, 10:00~15:00(m 30~330),
        손절 = 최근 5봉 극값, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Chaikin 표준 20, 0선.
  왜 통할 것 같은가: 봉 안 종가 위치 × 거래량 = 매수/매도 압력의 누적 — 가격보다 먼저 방향을 알림.
  왜 안 통할 것 같은가: 거래량 지표 OBV(e048)·MFI(e040)·거래량 급증(e033) 모두 마이너스.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CMF"
N = 20
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    mfv = [((x["c"] - x["l"]) - (x["h"] - x["c"])) / (x["h"] - x["l"]) * x["v"] if x["h"] > x["l"] else 0.0 for x in bs]
    cmf = [None] * len(bs)
    for j in range(N - 1, len(bs)):
        v = sum(x["v"] for x in bs[j - N + 1:j + 1])
        cmf[j] = sum(mfv[j - N + 1:j + 1]) / v if v else 0.0
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < N or cmf[j - 1] is None:
            continue
        vw = c["vw"][i]
        if cmf[j - 1] <= 0 < cmf[j] and b["c"] > vw:
            side, stop = 1, min(x["l"] for x in bs[j - 4:j + 1])
        elif cmf[j - 1] >= 0 > cmf[j] and b["c"] < vw:
            side, stop = -1, max(x["h"] for x in bs[j - 4:j + 1])
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
