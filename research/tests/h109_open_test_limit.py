# -*- coding: utf-8 -*-
"""
h109_open_test_limit — e039 개장 'Test Drive' 반전을 지정가로 (트랙 H C계열 — 비용이 0.15→0.08% 로 낮아진 뒤의 재시험)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-OPEN-TEST   (1번째. E-OPEN-TEST 와는 별개 계열: 비용·진입 방식이 다름)
  신호: e039 그대로 — 첫 15분(09:30~09:45) 1분봉 범위 (H−L)/L ≥ 1.0%, 저점이 고점보다 먼저 나왔고 마지막 종가 C ≥ L+0.75(H−L) → 롱; 고점이 먼저, C ≤ L+0.25(H−L) → 숏.
  진입(바뀐 것): 09:45 에 C −0.2%(롱)/+0.2%(숏) 지정가, 유효 15분. (queue_h.md 의 '극값 반대편 +0.1%' 문구가 모호해 h101 의 지정가 방식으로 읽었다 — 보고서에 적음.)
  손절 = 테스트한 극값 L(숏은 H) ∓0.1%, 체결가 대비 1%~3% (3% 넘으면 매매 없음, 1% 미만은 1% 로), 익절 2R, 보유 120분, 15:55 청산, 하루 1회.
  값의 출처: Dalton 'Mind Over Markets' Open Test Drive, e039 의 1.0%·25%·2R. 지정가 −0.2%·15분은 h101 과 같은 사전 값.
  왜 통할 것 같은가: e039 는 0.15% 비용에서 0 근처였다(기록 참고). 비용 0.07%p 절감 + 더 싼 진입으로 손익비 개선.
  왜 안 통할 것 같은가: 반전 신호가 확실한 날 가격은 바로 올라가 지정가가 안 닿는다. 표본(범위 ≥1% 이고 한쪽 먼저 테스트)이 작아 110회에 못 미칠 수 있다.
  사후 착시 위험: 중간 (e039 결과를 본 뒤의 재시험).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-OPEN-TEST"
MIN_RANGE, BUF, OFFSET, VALID, HOLD = 0.01, 0.001, 0.002, 15, 120
SMIN, SMAX = 0.01, 0.03


def day_trades(by, d):
    b1 = by[d]
    xs = [b for b in T.bars(b1, d, 1) if 0 <= b["m"] < 15]
    if len(xs) < 10:
        return None
    H, L = max(b["h"] for b in xs), min(b["l"] for b in xs)
    if (H - L) / L < MIN_RANGE:
        return None
    tH = next(b["m"] for b in xs if b["h"] == H)
    tL = next(b["m"] for b in xs if b["l"] == L)
    Cl = xs[-1]["c"]
    if tL < tH and Cl >= L + 0.75 * (H - L):
        side, stop = 1, L * (1 - BUF)
    elif tH < tL and Cl <= L + 0.25 * (H - L):
        side, stop = -1, H * (1 + BUF)
    else:
        return None
    cands = [dict(m_place=15, side=side, limit=Cl * (1 - side * OFFSET), stop=stop)]
    return C.one_per_day(b1, d, cands, tag=FAMILY, valid=VALID, tp_R=2.0, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
