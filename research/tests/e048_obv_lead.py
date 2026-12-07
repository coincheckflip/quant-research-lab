# -*- coding: utf-8 -*-
"""
e048_obv_lead — OBV 선행 돌파 (보조지표: Granville On-Balance Volume)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-OBV
  규칙: 5분봉 OBV(누적: 종가 상승 +거래량, 하락 −거래량, 직전 3일 봉부터 누적)가 직전 20봉 OBV 최고를 넘어서는데(OBV 신고점),
        가격 종가는 아직 직전 20봉 최고가 이하(가격이 못 넘음) 이고 최고가의 0.3% 안 → 롱 ('OBV 가 가격을 앞선다').
        대칭: OBV 가 직전 20봉 최저를 깨는데 종가는 직전 20봉 최저 이상이고 0.3% 안 → 숏. 다음 봉 시가 진입, 신호 10:00~15:00(m 30~330),
        손절 = 최근 5봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Granville(1963) OBV, 20봉은 도치안 관행. 0.3% 는 대기열 값.
  왜 통할 것 같은가: 거래량이 가격보다 먼저 방향을 드러낸다는 고전 가설.
  왜 안 통할 것 같은가: 거래량 지표는 e033·e040 에서 방향성 없음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-OBV"
N = 20
TOL = 0.003
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    obv, s = [], 0.0
    for k, b in enumerate(bs):
        if k:
            s += b["v"] * ((b["c"] > bs[k - 1]["c"]) - (b["c"] < bs[k - 1]["c"]))
        obv.append(s)
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        j = i0 + i
        if not (WIN_A <= b["m"] <= WIN_B) or j < N:
            continue
        ow = obv[j - N:j]
        hw = max(x["h"] for x in bs[j - N:j])
        lw = min(x["l"] for x in bs[j - N:j])
        if obv[j] > max(ow) and b["c"] <= hw and b["c"] >= hw * (1 - TOL):
            side = 1
        elif obv[j] < min(ow) and b["c"] >= lw and b["c"] <= lw * (1 + TOL):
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
