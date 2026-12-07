# -*- coding: utf-8 -*-
"""
e004_vwap_2sd — VWAP ±2σ 밴드 바깥 마감 후 복귀 평균회귀 (보조지표: VWAP 표준편차 밴드)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-VWAP-2SD
  규칙: 5분봉 i 가 VWAP+2σ 위에서 마감하고, 다음 봉 i+1 이 밴드 안(종가 ≤ VWAP+2σ)에서 마감하면 숏. −2σ 대칭 롱.
        σ = 그날 누적 거래량 가중 표준편차(lib_ta.vwap_bands), 각 봉이 끝난 시점 값. i+1 봉 시작 10:30~15:00.
        진입 = i+2 시가. 손절 = i, i+1 두 봉 극값 ±0.1%, 익절 = i+1 이 끝난 시점의 VWAP. 보유 120분. 하루 최대 2회.
  값의 출처: VWAP ±2σ 밴드 (대부분의 차트 플랫폼 기본 값)
  왜 통할 것 같은가: 통계적 과열 구간에서 복귀하는 평균회귀. 목표가 VWAP 이라 가깝고 승률이 높음.
  왜 안 통할 것 같은가: 추세일에는 밴드를 타고 올라가고, 손절은 먼데 목표는 가까워 평균 R 이 얇음. 추세 강한 SOXL 에선 2σ 밖 마감이 추세의 시작일 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-VWAP-2SD"
K_SD = 2.0
WIN_A, WIN_B = 60, 330   # i+1 봉 시작 분
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    b5, vw, vs = c["b5"], c["vw"], c["vsd"]
    out = []
    for i in range(len(b5) - 2):
        if len(out) >= 2:
            break
        j = i + 1
        if not (WIN_A <= b5[j]["m"] <= WIN_B) or vw[i] is None or vw[j] is None:
            continue
        up_i, lo_i = vw[i] + K_SD * vs[i], vw[i] - K_SD * vs[i]
        up_j, lo_j = vw[j] + K_SD * vs[j], vw[j] - K_SD * vs[j]
        side = 0
        if b5[i]["c"] > up_i and b5[j]["c"] <= up_j:
            side = -1
        elif b5[i]["c"] < lo_i and b5[j]["c"] >= lo_j:
            side = 1
        if not side:
            continue
        stop = max(b5[i]["h"], b5[j]["h"]) * (1 + BUF) if side < 0 else min(b5[i]["l"], b5[j]["l"]) * (1 - BUF)
        E.enter(out, c, j, side, stop=stop, target=vw[j], hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
