# -*- coding: utf-8 -*-
"""
e043_vwap_reclaim — VWAP 재탈환 (지지·저항: 돌파 후 / 레벨 = 당일 VWAP)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-VWAP-RECLAIM
  규칙: 5분봉 종가가 VWAP 아래에서 3봉 이상 연속 마감한 뒤, 처음으로 종가가 VWAP 위로 마감한 양봉 → 롱
        (VWAP 위 3봉 이상 연속 뒤 처음 VWAP 아래 마감한 음봉 → 숏). 다음 봉 시가 진입, 신호 10:00~14:30(m 30~300),
        손절 = 직전 이탈 구간(연속 봉)의 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 데이트레이더 'VWAP reclaim' 관행 (3봉은 시험 전 고정).
  왜 통할 것 같은가: 기관 기준선 재탈환은 매수세 복귀 신호.
  왜 안 통할 것 같은가: 추세 필터가 없어 횡보장 휩쏘. ② 와 달리 눌림이 아니라 '이탈 후 복귀'.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-VWAP-RECLAIM"
RUN = 3
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5, vw = c["b5"], c["vw"]
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < RUN or vw[i] is None:
            continue
        for side in (1, -1):
            if side * (b["c"] - vw[i]) <= 0 or side * (b["c"] - b["o"]) <= 0:
                continue
            prev = range(i - RUN, i)
            if all(vw[k] is not None and side * (b5[k]["c"] - vw[k]) < 0 for k in prev):
                # 연속 이탈 구간 전체(더 길면 그만큼)
                k0 = i - RUN
                while k0 > 0 and vw[k0 - 1] is not None and side * (b5[k0 - 1]["c"] - vw[k0 - 1]) < 0:
                    k0 -= 1
                seg = b5[k0:i + 1]
                stop = min(x["l"] for x in seg) * (1 - BUF) if side > 0 else max(x["h"] for x in seg) * (1 + BUF)
                E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
