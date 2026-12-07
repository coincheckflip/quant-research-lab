# -*- coding: utf-8 -*-
"""
e033_vol_spike — 거래량 급증 봉 추종 (보조지표: 상대거래량 + 봉 몸통)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-VOL-SPIKE
  규칙: 5분봉 거래량 ≥ 직전 20개 5분봉(전일 봉 포함) 평균 거래량 ×3 이고, 봉 몸통(|종가−시가|)이 봉 범위(고가−저가)의 60% 이상이면 그 봉 방향(양봉 롱 / 음봉 숏)으로 진입(다음 봉 시가).
        손절 = 봉 반대 끝(양봉 저가 / 음봉 고가), 익절 2R, 보유 120분. 신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회.
  값의 출처: 거래량 급증(RVOL ≥ 3) = 기관 참여 신호라는 데이트레이딩 통념, 몸통 60% 는 '강한 봉' 통상 기준. (거래량 클라이맥스를 추세 시작으로 보는 쪽 — 반전으로 보는 해석은 쓰지 않음.)
  왜 통할 것 같은가: 거래량 동반 봉은 정보가 반영된 것이라 방향이 이어짐.
  왜 안 통할 것 같은가: 클라이맥스는 종종 소진(반전) 신호. 이미 큰 움직임 뒤 추격이라 되돌림에 걸림.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-VOL-SPIKE"
WIN_A, WIN_B = 30, 330
HOLD = 120
MULT = 3.0
BODY = 0.6
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    b5 = c["b5"]
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        j = i0 + i
        if j < 20:
            continue
        avg = sum(x["v"] for x in bs[j - 20:j]) / 20
        rng = b["h"] - b["l"]
        if avg <= 0 or rng <= 0 or b["v"] < MULT * avg or abs(b["c"] - b["o"]) < BODY * rng:
            continue
        side = 1 if b["c"] > b["o"] else -1
        stop = b["l"] if side > 0 else b["h"]
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
