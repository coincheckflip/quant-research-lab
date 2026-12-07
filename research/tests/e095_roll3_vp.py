# -*- coding: utf-8 -*-
"""
e095_roll3_vp — 직전 3거래일 합산 거래량 프로파일(POC·VAH·VAL) 첫 터치 반등/거부 (지지·저항: 첫 터치 / 레벨 = 3일 복합 프로파일)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ROLL3-VP
  규칙: 레벨 = 직전 3거래일 1분봉을 합쳐 만든 프로파일(칸 0.2%, 가치영역 70%)의 POC·VAH·VAL (전날까지 확정). 그날 각 레벨 첫 터치만:
        직전 5분봉 종가가 레벨 위였고 이번 봉 저가 ≤ 레벨×1.002, 종가 > 레벨, 양봉 → 롱. 직전 종가가 아래였고 고가 ≥ 레벨×0.998, 종가 < 레벨, 음봉 → 숏.
        신호 10:00~14:30, 다음 봉 시가 진입, 손절 = 봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 마켓 프로파일(Dalton) 멀티데이 '복합 프로파일' — 며칠 합친 POC·가치영역이 더 단단한 균형가라는 관행. e008 은 전일 하루 프로파일(E-POC-BOUNCE).
  왜 통할 것 같은가: 하루 프로파일보다 표본이 두꺼워 우연한 극값이 덜함.
  왜 안 통할 것 같은가: 하루 프로파일(e007 VA80·e008 POC) 이 이미 0 이하. 3일 사이 가격이 크게 움직이면 POC 가 현재가와 멀어 터치가 드묾.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ROLL3-VP"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.002
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    days_all = sorted(by_day)
    k = days_all.index(d)
    if k < 3:
        return out
    b1 = []
    for dd in days_all[k - 3:k]:
        b1 += by_day[dd]
    vp = T.volume_profile(b1)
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
        for q, L in enumerate(lvls):
            if q in used:
                continue
            if pc > L and b["l"] <= L * (1 + TOL) and b["c"] > L and b["c"] > b["o"]:
                used.add(q)
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
            if pc < L and b["h"] >= L * (1 - TOL) and b["c"] < L and b["c"] < b["o"]:
                used.add(q)
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
