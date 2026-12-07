# -*- coding: utf-8 -*-
"""
e086_gap_orb — 갭 방향 오프닝 레인지 돌파만 (지지·저항: 돌파 추종 + 갭 필터)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-GAP-ORB
  규칙: 시가 vs 전일 종가 갭이 +1.0% 이상이면 15분 오프닝 레인지 위 돌파(롱)만, −1.0% 이하면 아래 돌파(숏)만 (e001 과 같은 레인지·청산).
        신호 09:45~11:30(m 15~120), 다음 봉 시가 진입, 손절 = 레인지 중간, 익절 = 진입 + 레인지 폭, 보유 120분, 하루 1회. 갭이 ±1.0% 안이면 패스.
  값의 출처: 'gap and go' 갭 방향 돌파 — 갭이 클 때 시가 방향으로 지속된다는 관행. 1.0% 는 결과 보기 전 고정(e041 의 2% 는 표본 19회로 너무 적어 반으로).
  왜 통할 것 같은가: 갭은 밤새 정보에 대한 수요 쏠림 → 첫 레인지 돌파가 그 방향이면 지속.
  왜 안 통할 것 같은가: e041(프리마켓 돌파)·e064 표본 부족, e013(갭 메우기) 반대 증거. 갭 후 첫 30분 되돌림이 잦음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-GAP-ORB"
OR_MIN = 15
WIN_A, WIN_B = 15, 120
HOLD = 120
GAP = 0.01


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    orr = T.opening_range(c["b1"], d, OR_MIN)
    if not orr or not c["pd"]:
        return out
    g = c["open"] / c["pd"]["c"] - 1
    if abs(g) < GAP:
        return out
    want = 1 if g > 0 else -1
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
