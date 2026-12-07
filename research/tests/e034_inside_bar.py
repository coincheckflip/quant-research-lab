# -*- coding: utf-8 -*-
"""
e034_inside_bar — 인사이드 바(마더 바) 돌파 (프라이스 액션: 직전 봉 고저가 단기 지지·저항)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-INSIDE-BAR
  규칙: 5분봉 i 가 직전 봉 i−1(마더 바)의 고저 안에 완전히 들어가면(고가 ≤ 마더 고가, 저가 ≥ 마더 저가) 인사이드 바.
        바로 다음 봉 i+1 의 종가가 마더 바 고가 위면 롱, 마더 바 저가 아래면 숏(그 봉 다음 봉 시가 진입). 두 방향 다 아니면 신호 없음.
        손절 = 마더 바 반대 끝(롱 마더 저가 / 숏 마더 고가), 익절 2R, 보유 120분. 마더 바 범위가 0.3% 미만이면 제외(노이즈).
        신호(돌파) 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회.
  값의 출처: Price action 의 inside bar breakout(Al Brooks, Nial Fuller). 0.3% 최소 범위는 시험 전에 고정한 노이즈 제거 값.
  왜 통할 것 같은가: 압축 후 확장 — 한 봉 짜리 최소 단위의 변동성 수축.
  왜 안 통할 것 같은가: 5분봉 인사이드 바는 하루 수십 번 나오는 노이즈. 마더 바 반대 끝 손절은 SOXL 에서 0.5~1.5% 로 가까움.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-INSIDE-BAR"
WIN_A, WIN_B = 30, 330
HOLD = 120
MIN_RANGE = 0.003
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    b5 = c["b5"]
    out = []
    for i in range(2, len(b5)):
        if len(out) >= MAX_PER_DAY:
            break
        b, ib, mo = b5[i], b5[i - 1], b5[i - 2]
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if not (ib["h"] <= mo["h"] and ib["l"] >= mo["l"]) or (mo["h"] - mo["l"]) / mo["l"] < MIN_RANGE:
            continue
        if b["c"] > mo["h"]:
            E.enter(out, c, i, 1, stop=mo["l"], tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif b["c"] < mo["l"]:
            E.enter(out, c, i, -1, stop=mo["h"], tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
