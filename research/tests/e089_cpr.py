# -*- coding: utf-8 -*-
"""
e089_cpr — 센트럴 피벗 레인지(CPR) 폭이 좁은 날 CPR 돌파 추종 (지지·저항: 돌파 추종 / 레벨 = CPR 상·하단)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CPR
  규칙: 전일 H·L·C 로 P=(H+L+C)/3, BC=(H+L)/2, TC=2P−BC. CPR 폭% = |TC−BC|/P. 폭%가 '직전 20거래일 폭% 의 중앙값'보다 작은 날(= 좁은 CPR, 추세일 기대)만.
        5분봉 종가가 TC 위로 마감(직전 5분봉 종가는 TC 이하) → 롱, BC 아래로 마감(직전은 BC 이상) → 숏. 신호 09:45~13:00(m 15~210), 다음 봉 시가 진입,
        손절 = P(피벗 중심), 익절 2R, 보유 120분, 하루 1회.
  값의 출처: Frank Ochoa 'Secrets of a Pivot Boss' 의 CPR 룰(좁은 CPR → 추세, 넓은 CPR → 횡보). 문턱은 과거 20일 중앙값(미래 정보 아님).
  왜 통할 것 같은가: 전일 레인지가 압축됐으면 다음날 변동성 확대 가설(NR 계열과 같은 논리).
  왜 안 통할 것 같은가: e026·e055(NR7·압축 후 돌파) 모두 마이너스. CPR 은 전일 H·L·C 만의 함수.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CPR"
WIN_A, WIN_B = 15, 210
HOLD = 120


def cpr_w(dl, x):
    q = dl[x]
    p = (q["h"] + q["l"] + q["c"]) / 3
    bc = (q["h"] + q["l"]) / 2
    tc = 2 * p - bc
    return p, bc, tc, abs(tc - bc) / p


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    dl = T.daily()[0]
    pv = T.prev_days(d, 21)
    if len(pv) < 21:
        return out
    p, bc, tc, w = cpr_w(dl, pv[-1])
    ws = sorted(cpr_w(dl, x)[3] for x in pv[:-1])
    med = (ws[9] + ws[10]) / 2
    if w >= med:
        return out
    top, bot = max(tc, bc), min(tc, bc)
    for i, b in enumerate(c["b5"]):
        if out or not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        pc = c["b5"][i - 1]["c"]
        if b["c"] > top and pc <= top:
            E.enter(out, c, i, 1, stop=p, tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
        if b["c"] < bot and pc >= bot:
            E.enter(out, c, i, -1, stop=p, tp_R=2.0, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
