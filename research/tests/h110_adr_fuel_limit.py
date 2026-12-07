# -*- coding: utf-8 -*-
"""
h110_adr_fuel_limit — g021(② + ADR 연료 < 0.8)을 h101 방식 지정가로 (트랙 H C계열 — 비용 0.08%·지정가로 다시)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-ADR-FUEL   (1번째. G-ADR-FUEL 과는 별개 계열)
  신호: g021 그대로 — ② 신호(pull_at 기본 RULE)가 서는 5분봉에서 연료 = (개장부터 그 봉 끝까지 고가−저가)/그날 시가 ÷ 직전 20거래일 평균 (일 고가−저가)/그날 시가 (그날 미포함) < 0.8 일 때만 받는다
        (안 받은 신호는 없던 것으로, 그 방향은 이후 신호를 계속 본다).
  진입: h101 과 같다 — 신호 봉 마감에 종가 −0.2%(롱)/+0.2%(숏) 지정가 15분, 손절 신호 봉 저점(고점) 1.5~3%, 익절 +3%, 120분, 15:55 청산, 하루 1회.
  값의 출처: 금 FX 'ADR%' 소진 경계(0.8) · g021 값 그대로, h101 지정가 값.
  왜 통할 것 같은가: g021 은 숏 +0.36R 을 보였다(사후 관찰). 소진 전 눌림이 질이 좋다는 가설 + 지정가.
  왜 안 통할 것 같은가: g021 합계가 ② 의 1/3 이었고 지정가가 매매를 더 줄여 110회에 못 미칠 수 있다.
  사후 착시 위험: 중간 (g021 결과 본 뒤).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

M = H.M
FAMILY = "H-ADR-FUEL"
FUEL_MAX, NADR = 0.8, 20
OFFSET, VALID, TP, HOLD = 0.002, 15, 0.03, 120
SMIN, SMAX = 0.015, 0.03


def adr_pct(by, d):
    p = T.prev_days(d, NADR)
    if len(p) < NADR:
        return None
    xs = []
    for x in p:
        b = by[x]
        xs.append((max(y[2] for y in b) - min(y[3] for y in b)) / b[0][1])
    return sum(xs) / NADR


def day_trades(by, d):
    adr = adr_pct(by, d)
    if adr is None:
        return None
    b1, b5, vw = C.ctx(by, d)

    def cands():
        done = {1: False, -1: False}
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = M.pull_at(b5, vw, i, side)
                if ref is None:
                    continue
                hi = max(x["h"] for x in b5[:i + 1])
                lo = min(x["l"] for x in b5[:i + 1])
                if ((hi - lo) / b5[0]["o"]) / adr >= FUEL_MAX:
                    continue
                done[side] = True
                b = b5[i]
                yield dict(m_place=b["m"] + 5, side=side, limit=b["c"] * (1 - side * OFFSET), stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
