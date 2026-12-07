# -*- coding: utf-8 -*-
"""
e009_pivot — 플로어 피벗 첫 터치 반등/거부 (지지·저항: 피벗 P·S1·R1 / 반응 = 첫 터치 반등)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PIVOT
  규칙: 전일 고·저·종가로 플로어 피벗(P, R1, S1) 계산.
        시가 > P → 롱만: P 또는 S1 에 '처음' 닿은 5분봉(저가 ≤ 레벨)이 레벨 위에서 양봉으로 마감 → 롱. 익절 = 진입 위쪽 다음 레벨(S1 터치 → P, P 터치 → R1), 손절 = 그 봉 저가 −0.1%.
        시가 < P → 숏만: P 또는 R1 에 처음 닿은 5분봉(고가 ≥ 레벨)이 레벨 아래에서 음봉 마감 → 숏. 익절 = 아래쪽 다음 레벨(R1 터치 → P, P 터치 → S1), 손절 = 그 봉 고가 +0.1%.
        '처음'은 10:00 이후 봉부터 센다(e006 에서 배운 점: 개장 30분 터치는 첫 터치로 안 침 — 구조 결정이고 결과를 본 값 아님).
        신호 봉 시작 10:00~14:30, 진입 = 다음 봉 시가, 보유 120분. 하루 최대 2회(레벨 둘).
        목표가 진입가에서 손절폭의 0.5배보다 가까우면 매매 안 함 → 아님: 그런 필터 없음(규칙 그대로. 목표가 진입 방향 쪽이 아니면 lib_ta 가 거른다).
  값의 출처: 플로어 피벗 (대기열 교과서 값)
  왜 통할 것 같은가: 피벗은 많은 트레이더가 보는 레벨이고 시가 방향과 같은 쪽 반등만 취하므로 추세에 순응.
  왜 안 통할 것 같은가: 목표가 다음 레벨이라 가까울 수 있고 손절은 봉 극값이라 R 이 작음. 상승 추세에선 숏이 약함.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PIVOT"
WIN_A, WIN_B = 30, 300
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    pv = T.floor_pivots(c["pd"]["h"], c["pd"]["l"], c["pd"]["c"])
    o = c["open"]
    if o == pv["P"]:
        return out
    long_day = o > pv["P"]
    # (레벨 이름, 목표 이름)
    pairs = [("S1", "P"), ("P", "R1")] if long_day else [("R1", "P"), ("P", "S1")]
    seen = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= 2:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        for lv, tg in pairs:
            if lv in seen:
                continue
            L = pv[lv]
            if long_day:
                if b["l"] > L:
                    continue
                seen.add(lv)
                if b["c"] > L and b["c"] > b["o"]:
                    E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), target=pv[tg], hold=HOLD, tag=FAMILY)
            else:
                if b["h"] < L:
                    continue
                seen.add(lv)
                if b["c"] < L and b["c"] < b["o"]:
                    E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), target=pv[tg], hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
