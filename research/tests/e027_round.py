# -*- coding: utf-8 -*-
"""
e027_round — 라운드 넘버 첫 터치 반등/거부 (지지·저항: 심리적 가격대 × 첫 터치)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ROUND
  규칙: 라운드 넘버 = 가격대별 간격의 배수(가격 <25: $0.5, <50: $1, <100: $2.5, 그 이상: $5; 간격은 시가 기준으로 그날 고정, 시가 위아래 4개씩).
        그날 시가 아래의 라운드 넘버 L(지지): 5분봉이 시가보다 위에서 열려 저가가 L×1.001 이하까지 내려온 첫 봉이 L 위에서 양봉 마감 → 롱.
        시가 위의 라운드 넘버 L(저항): 5분봉이 L 아래서 열려 고가가 L×0.999 이상 올라온 첫 봉이 L 아래서 음봉 마감 → 숏.
        각 레벨의 첫 터치만 센다(조건을 못 채워도 소모). 터치는 신호 창(10:00~15:00) 안에서만 센다 — 10:00 이전 터치는 무시하고 10:00 부터 '새 레벨'로 본다(e016 에서 개장 봉 터치가 창 밖이라 매매 수가 0 에 가까웠던 구조를 피하는 설계, 시험 전 고정). 손절 = 봉 반대 끝 ∓0.1%, 익절 2R, 보유 120분.
        터치 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회.
  값의 출처: 심리적 라운드 가격대가 지지·저항이 된다는 통념(대기열 값: 가격의 약 2.5% 간격).
  왜 통할 것 같은가: 주문이 정수 가격에 몰림.
  왜 안 통할 것 같은가: 레버리지 ETF 는 간격 2.5% 안에서 변동이 커서 한 레벨을 몇 번이나 지남.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ROUND"
WIN_A, WIN_B = 30, 330
HOLD = 120
BUF = 0.001
TOUCH = 0.001


def step_of(p):
    return 0.5 if p < 25 else 1.0 if p < 50 else 2.5 if p < 100 else 5.0


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    o = c["open"]
    st = step_of(o)
    lv = [x for x in T.round_levels(o, st, 4) if x > 0]
    out = []
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= 2:
            break
        for L in lv:
            if L in used:
                continue
            if not (WIN_A <= b["m"] <= WIN_B):
                continue
            if L < o and b["o"] > L and b["l"] <= L * (1 + TOUCH):
                used.add(L)
                if b["c"] > L and b["c"] > b["o"]:
                    E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            elif L > o and b["o"] < L and b["h"] >= L * (1 - TOUCH):
                used.add(L)
                if b["c"] < L and b["c"] < b["o"]:
                    E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            if len(out) >= 2:
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
