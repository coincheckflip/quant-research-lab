# -*- coding: utf-8 -*-
"""
e007_orb30_vwap — 오프닝 레인지 30분 돌파 + VWAP 같은 쪽 (지지·저항: 돌파 추종 / 레벨 = 개장 30분 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ORB30-VWAP
  규칙: 5분봉 종가가 첫 30분(09:30~10:00) 고가 위이고 종가 > VWAP 이면 롱, 저가 아래이고 종가 < VWAP 이면 숏.
        신호 봉 시작 10:00~12:00, 진입 = 다음 봉 시가. 손절 = 레인지 반대 끝(손절폭 4% 넘으면 매매 안 함), 익절 2R, 보유 120분, 하루 1회.
  값의 출처: 30분 오프닝 레인지 돌파 + VWAP 확인 (대기열 교과서 값)
  왜 통할 것 같은가: 30분 레인지는 15분보다 신뢰도가 높고 VWAP 같은 쪽이면 기관 매수 방향과 일치.
  왜 안 통할 것 같은가: 레인지 반대 끝 손절이 넓어 4% 필터에 걸리는 날이 많고, 넓은 손절 × 2R 익절은 도달 확률이 낮음.
  같은 계열 몇 번째: 1번째 (교과서 그대로; 계열 ORB15 와는 별개 계열로 셈 — 레인지 길이·VWAP 확인이 다른 방법)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ORB30-VWAP"
OR_MIN = 30
WIN_A, WIN_B = 30, 150
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    orr = T.opening_range(c["b1"], d, OR_MIN)
    out = []
    if not orr:
        return out
    for i, b in enumerate(c["b5"]):
        if out:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or c["vw"][i] is None:
            continue
        if b["c"] > orr["h"] and b["c"] > c["vw"][i]:
            side, stop = 1, orr["l"]
        elif b["c"] < orr["l"] and b["c"] < c["vw"][i]:
            side, stop = -1, orr["h"]
        else:
            continue
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
