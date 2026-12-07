# -*- coding: utf-8 -*-
"""
e092_lasthour — 전일 마지막 1시간(14:55~15:55 ET) 고가·저가 첫 터치 거부/반등 (지지·저항: 첫 터치 반등/거부 / 레벨 = 전일 마감 1시간 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-LASTHOUR
  규칙: 레벨 = 전일 5분봉 중 m ≥ 325(14:55 ET 이후) 봉들의 최고가 LH·최저가 LL (전날 확정). LH 가 전일 종가보다 0.3% 이상 위, LL 이 0.3% 이상 아래일 때만 레벨로 씀.
        그날 각 레벨 첫 터치만: 5분봉 고가 ≥ LH×0.998, 종가 < LH, 음봉 → 숏. 저가 ≤ LL×1.002, 종가 > LL, 양봉 → 롱.
        신호 10:00~14:30, 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 마감 1시간은 'power hour' — 기관 주문이 몰려 가격 합의 구간이라는 시장 프로파일(Dalton) 관행.
  왜 통할 것 같은가: 마감 시간대 극값은 그날 가장 늦게 확정된 가격 수용 영역의 경계.
  왜 안 통할 것 같은가: 전일 고저 거부 계열 전부 마이너스. 마감 1시간 극값이 전일 고저와 겹치는 날이 많아 새 정보가 적음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-LASTHOUR"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.002
BUF = 0.001
MIN_AWAY = 0.003


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["prev_d"] or not c["pd"] or c["prev_d"] not in by_day:
        return out
    pb = [x for x in T.bars(by_day[c["prev_d"]], c["prev_d"], 5) if x["m"] >= 325]
    if not pb:
        return out
    pc = c["pd"]["c"]
    LH, LL = max(x["h"] for x in pb), min(x["l"] for x in pb)
    lv = []
    if LH >= pc * (1 + MIN_AWAY):
        lv.append(("H", LH))
    if LL <= pc * (1 - MIN_AWAY):
        lv.append(("L", LL))
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        for k, L in lv:
            if k in used:
                continue
            if k == "H" and b["h"] >= L * (1 - TOL) and b["c"] < L and b["c"] < b["o"]:
                used.add(k)
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            elif k == "L" and b["l"] <= L * (1 + TOL) and b["c"] > L and b["c"] > b["o"]:
                used.add(k)
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
