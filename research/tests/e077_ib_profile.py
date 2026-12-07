# -*- coding: utf-8 -*-
"""
e077_ib_profile — 당일 첫 60분(IB) 거래량 프로파일 POC·VAH·VAL 첫 터치 반응 (지지·저항: 첫 터치 반등 / 레벨 = 당일 장중 프로파일)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-IB-PROFILE
  규칙: 09:30~10:30 1분봉으로 거래량 프로파일(칸 0.2%, 가치영역 70%) → POC, VAH, VAL (10:30 이후에야 아는 값). 11:00 이후 레벨마다 첫 터치만:
        직전 5분봉 종가가 레벨 위였고 이번 봉 저가 ≤ 레벨×1.002, 종가 > 레벨, 양봉 → 롱(지지). 직전 종가가 레벨 아래였고 고가 ≥ 레벨×0.998, 종가 < 레벨, 음봉 → 숏(저항).
        신호 11:00~14:30(m 90~300), 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: Market Profile(Dalton) — 장중 균형 구간의 POC·가치영역을 이후 지지·저항으로 사용. 전일 프로파일(e008·e016)과 달리 같은 날 프로파일.
  왜 통할 것 같은가: 그날 가장 많이 거래된 가격은 같은 날 참여자 평균 단가라 되돌아올 때 반응.
  왜 안 통할 것 같은가: 전일 POC(e016)·VA(e008) 모두 0 근처 또는 마이너스. 첫 1시간 추세가 크면 프로파일이 한쪽으로 치우침.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-IB-PROFILE"
WIN_A, WIN_B = 90, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    t0, t1 = T.t_utc(d, 0), T.t_utc(d, 60)
    vp = T.volume_profile([x for x in c["b1"] if t0 <= x[0] < t1])
    if not vp:
        return out
    lvls = [vp["poc"], vp["vah"], vp["val"]]
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        pc = c["b5"][i - 1]["c"]
        for k, L in enumerate(lvls):
            if k in used:
                continue
            if pc > L and b["l"] <= L * (1 + TOL) and b["c"] > L and b["c"] > b["o"]:
                used.add(k)
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
            if pc < L and b["h"] >= L * (1 - TOL) and b["c"] < L and b["c"] < b["o"]:
                used.add(k)
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
