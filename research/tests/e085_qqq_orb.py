# -*- coding: utf-8 -*-
"""
e085_qqq_orb — SOXL 15분 오프닝 레인지 돌파를 QQQ 같은 방향 돌파로 확인 (지지·저항: 돌파 추종 + 시장 확인)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-QQQ-ORB
  규칙: e001 과 같은 SOXL 15분 오프닝 레인지 돌파(5분봉 종가가 레인지 밖). 단 같은 5분봉 시점에 QQQ 종가도 QQQ 의 15분 오프닝 레인지 밖(같은 방향)일 때만.
        신호 09:45~11:30(m 15~120), 다음 봉 시가 진입, 손절 = SOXL 레인지 중간, 익절 = 진입 + 레인지 폭, 보유 120분, 하루 1회. (QQQ 데이터가 없는 날은 패스 — 과거 1년은 QQQ 가 없을 수 있음)
  값의 출처: '시장(지수) 확인' — 데이트레이더가 섹터 ETF 돌파 시 지수 돌파로 교차 확인하는 관행.
  왜 통할 것 같은가: 개별 레버리지 ETF 돌파가 지수 방향과 같으면 진짜 추세일 가능성이 높음.
  왜 안 통할 것 같은가: e001(−0.06R)보다 매매 수만 줄고 평균은 그대로일 가능성. QQQ 선행·후행(e056) 0.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-QQQ-ORB"
OR_MIN = 15
WIN_A, WIN_B = 15, 120
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    orr = T.opening_range(c["b1"], d, OR_MIN)
    qby, _ = H.all_days("QQQ")
    if not orr or d not in qby:
        return out
    qo = T.opening_range(qby[d], d, OR_MIN)
    q5 = {b["m"]: b for b in T.bars(qby[d], d, 5)}
    if not qo:
        return out
    mid, width = (orr["h"] + orr["l"]) / 2, orr["h"] - orr["l"]
    for i, b in enumerate(c["b5"]):
        if out:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        side = 1 if b["c"] > orr["h"] else (-1 if b["c"] < orr["l"] else 0)
        q = q5.get(b["m"])
        if not side or q is None:
            continue
        qs = 1 if q["c"] > qo["h"] else (-1 if q["c"] < qo["l"] else 0)
        if qs != side:
            continue
        e = E.next_open(c, i)
        if e is None:
            continue
        E.enter(out, c, i, side, stop=mid, target=e + side * width, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
