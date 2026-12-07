# -*- coding: utf-8 -*-
"""
e113_30m_swing — 직전 5거래일 30분봉 스윙 고점·저점을 장중 지지·저항으로 (지지·저항: 상위 시간프레임 스윙 / 첫 터치 반등·거부)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-30M-SWING
  규칙: 직전 5거래일(그날 제외) 30분봉에서 스윙(좌우 2봉)을 찾는다. 그날 시가 위에 있는 스윙 고점 중 가장 가까운 2개, 시가 아래에 있는 스윙 저점 중 가장 가까운 2개가 레벨(시가에서 6% 넘게 먼 것 제외).
        그날 각 레벨 첫 터치만: 5분봉 고가 ≥ 레벨×0.998(고점 레벨)이고 직전 종가가 레벨 아래, 종가 < 레벨, 음봉 → 숏. 저가 ≤ 레벨×1.002(저점 레벨)이고 직전 종가가 레벨 위, 종가 > 레벨, 양봉 → 롱.
        다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 신호 10:00~14:30, 하루 최대 2회.
  값의 출처: 상위 시간프레임(30분·1시간) 스윙 고저를 장중 수평선으로 긋는 방식(Brooks·Raschke 류, 멀티데이 스윙 포인트 교과서). 좌우 2봉.
  왜 통할 것 같은가: 며칠간 시장이 방향을 바꾼 지점은 많은 참가자의 기억 속 가격(손절·진입 물량)이라 첫 터치 반응이 클 것.
  왜 안 통할 것 같은가: e015 E-SWING-SR(장중 스윙)·e091 전전일 고저(첫 터치 거부)가 마이너스. 며칠 전 스윙은 가격이 이미 지나가 의미가 약할 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-30M-SWING"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001
TOL = 0.002
FAR = 0.06


def levels(by_day, days_all, d, o):
    k = days_all.index(d)
    if k < 5:
        return []
    bs = []
    for dd in days_all[k - 5:k]:
        bs += T.bars(by_day[dd], dd, 30)
    sw = T.swing_points(bs, 2, 2)
    hs = sorted({s[2] for s in sw if s[1] == "H" and s[2] > o and s[2] <= o * (1 + FAR)})[:2]
    ls = sorted({s[2] for s in sw if s[1] == "L" and s[2] < o and s[2] >= o * (1 - FAR)}, reverse=True)[:2]
    return [("H", x) for x in hs] + [("L", x) for x in ls]


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    lv = levels(by_day, sorted(by_day), d, c["open"])
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        pc = c["b5"][i - 1]["c"]
        for kind, L in lv:
            if (kind, L) in used:
                continue
            if kind == "H" and pc < L and b["h"] >= L * (1 - TOL) and b["c"] < L and b["c"] < b["o"]:
                used.add((kind, L))
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
            if kind == "L" and pc > L and b["l"] <= L * (1 + TOL) and b["c"] > L and b["c"] > b["o"]:
                used.add((kind, L))
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
