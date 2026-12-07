# -*- coding: utf-8 -*-
"""
e069_orb_trend — 오프닝 레인지 15분 돌파를 직전 5일 추세 방향으로만 (지지·저항: 돌파 추종 + 추세 필터)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ORB-TREND
  규칙: e001 과 같은 15분 오프닝 레인지 돌파(5분봉 종가가 레인지 밖) 중 직전 5거래일 수익률(전일 종가 / 6일 전 종가 −1)이 양수면 롱만, 음수면 숏만.
        신호 09:45~11:30(m 15~120), 다음 봉 시가 진입, 손절 = 레인지 중간, 익절 = 진입 + 레인지 폭, 보유 120분, 하루 1회.
  값의 출처: 5일 = 일주일, 15분 OR = e001 과 동일(결과 보고 고른 값 아님). 필터 부호는 0 기준.
  왜 통할 것 같은가: 큰 추세와 같은 방향 돌파가 더 지속됨(추세 추종 문헌).
  왜 안 통할 것 같은가: e001 이 −0.06R, 필터로 절반 버려도 평균이 오른다는 보장 없음. 상승장 1년이라 롱 편향 착시 위험.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ORB-TREND"
OR_MIN = 15
WIN_A, WIN_B = 15, 120
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    orr = T.opening_range(c["b1"], d, OR_MIN)
    out = []
    r5 = T.daily_return(d, 5)
    if not orr or r5 is None or r5 == 0:
        return out
    want = 1 if r5 > 0 else -1
    mid, width = (orr["h"] + orr["l"]) / 2, orr["h"] - orr["l"]
    for i, b in enumerate(c["b5"]):
        if out:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        side = 1 if b["c"] > orr["h"] else (-1 if b["c"] < orr["l"] else 0)
        if side != want:
            continue
        e = E.next_open(c, i)
        if e is None:
            continue
        E.enter(out, c, i, side, stop=mid, target=e + side * width, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
