# -*- coding: utf-8 -*-
"""
e084_vwap_fade_close — 15:00 VWAP 과이탈 → VWAP 회귀 (VWAP 평균회귀, 마감 직전판)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-VWAP-FADE-CLOSE
  규칙: 15:00 ET(m=330) 직전 완성 5분봉(m=325)의 종가가 그 시점 VWAP 보다 +2.0% 이상 위 → 숏, −2.0% 이하 아래 → 롱. m_in=330 진입, 손절 = 이탈 방향 1.5% 고정,
        익절 = VWAP (진입가보다 손절폭의 0.5배보다 가까우면 패스), 15:55 청산(hold 55), 하루 1회.
  값의 출처: 기관 벤치마크(VWAP) 대비 체결 압력이 마감에 회귀한다는 관행. 2.0%/1.5% 는 결과 보기 전 고정(VWAP 2σ 밴드의 SOXL 대략 폭 가정).
  왜 통할 것 같은가: VWAP 은 하루 평균 단가로 마감 전 큰 괴리는 평균회귀 대상.
  왜 안 통할 것 같은가: 추세일엔 VWAP 에서 계속 멀어짐(e083 와 반대 방향 가설). e004(VWAP 2σ 반전) −0.06R.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-VWAP-FADE-CLOSE"
M_IN = 330
HOLD = 55
DEV = 0.02
STOP = 0.015


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    k = next((i for i, b in enumerate(c["b5"]) if b["m"] == M_IN - 5), None)
    if k is None:
        return []
    dev = c["b5"][k]["c"] / c["vw"][k] - 1
    if abs(dev) < DEV:
        return []
    side = -1 if dev > 0 else 1
    out = []
    E.enter(out, c, k, side, sd=STOP, target=c["vw"][k], hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
