# -*- coding: utf-8 -*-
"""
e103_pinbar_extreme — 장중 고점·저점 갱신 봉이 핀바(긴 꼬리)로 마감 (지지·저항: 가짜 돌파·거부 / 레벨 = 그날 현재까지 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PINBAR-EXTREME
  규칙: 5분봉 i (완성). 그날 직전까지 저가(LOD)를 이번 봉이 갱신(저가 < LOD)했고 아랫꼬리 ≥ 봉 범위의 60% 이며 꼬리 ≥ 몸통×2, 종가가 봉 범위 위쪽 40% 안, 봉 거래량 ≥ 직전 12봉 평균 → 롱.
        고점(HOD) 갱신 + 윗꼬리 같은 조건 → 숏. 다음 봉 시가 진입, 손절 = 핀바 극값 ∓0.1%, 익절 2R, 보유 120분, 신호 10:00~14:30, 하루 최대 2회.
  값의 출처: Al Brooks/Nial Fuller 프라이스 액션 '핀바 at 지지·저항' — 극값을 갱신하고도 되돌아온 봉은 가짜 돌파(스톱 사냥) 신호.
  왜 통할 것 같은가: 장중 극값 너머 손절 물량을 훑고 되돌아온 흔적. 거래량 확인이 있어 흡수 가능성.
  왜 안 통할 것 같은가: e044 터틀 수프·e058 가짜 돌파 계열이 마이너스. 핀바 조건이 까다로워 표본이 작을 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PINBAR-EXTREME"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < 12:
            continue
        rng = b["h"] - b["l"]
        if rng <= 0:
            continue
        body = abs(b["c"] - b["o"])
        lod = min(x["l"] for x in b5[:i])
        hod = max(x["h"] for x in b5[:i])
        va = sum(x["v"] for x in b5[i - 12:i]) / 12
        if b["v"] < va:
            continue
        lw = min(b["o"], b["c"]) - b["l"]
        uw = b["h"] - max(b["o"], b["c"])
        if b["l"] < lod and lw >= 0.6 * rng and lw >= 2 * body and b["c"] >= b["l"] + 0.6 * rng:
            E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif b["h"] > hod and uw >= 0.6 * rng and uw >= 2 * body and b["c"] <= b["h"] - 0.6 * rng:
            E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
