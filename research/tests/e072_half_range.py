# -*- coding: utf-8 -*-
"""
e072_half_range — 전일 범위의 25%·50%·75% 레벨 첫 터치 반응 (지지·저항: 첫 터치 반등 / 레벨 = 전일 고저 구간의 분할선)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-HALF-RANGE
  규칙: 전일 고가 H·저가 L, 범위 r = H−L. 레벨 = L+0.25r, L+0.50r, L+0.75r (전일 확정값). 그날 각 레벨마다 첫 터치만:
        시가가 레벨 위 → 5분봉 저가 ≤ 레벨×1.002 이고 종가 > 레벨 + 양봉 → 롱. 시가가 레벨 아래 → 고가 ≥ 레벨×0.998 이고 종가 < 레벨 + 음봉 → 숏.
        10:00~14:30(m 30~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 50% 되돌림 레벨(Gann/Dow 'half-back')과 4분할선은 트레이더 관행. 터치 허용폭 0.2%·손절 0.1% 는 e009 와 동일.
  왜 통할 것 같은가: 전일 범위 안의 중간 가격대는 전일 거래 참여자의 평균 단가 부근.
  왜 안 통할 것 같은가: 레벨이 많아(3개) 아무 데서나 터치 — 의미 있는 가격이 아닐 수 있음. PDC·POC·VAH/VAL 시험(e008·e016)이 모두 0 근처.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-HALF-RANGE"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    pdv = c["pd"]
    if not pdv:
        return out
    r = pdv["h"] - pdv["l"]
    lvls = [pdv["l"] + f * r for f in (0.25, 0.5, 0.75)]
    o = c["open"]
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        for k, L in enumerate(lvls):
            if k in used:
                continue
            if o > L and b["l"] <= L * (1 + TOL) and b["c"] > L and b["c"] > b["o"]:
                used.add(k)
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
            if o < L and b["h"] >= L * (1 - TOL) and b["c"] < L and b["c"] < b["o"]:
                used.add(k)
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
