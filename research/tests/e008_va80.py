# -*- coding: utf-8 -*-
"""
e008_va80 — 거래량 프로파일 80% 룰 (지지·저항: 가치영역 VAH/VAL / 반응 = 영역 안으로 복귀 후 반대 경계로)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-VA80
  규칙: 전일 정규장 거래량 프로파일의 가치영역(70%, lib_ta.volume_profile 기본 칸폭 0.2%)을 VAL~VAH 로 둔다.
        그날 시가가 VAH 위 또는 VAL 아래에서 열렸을 때, 5분봉 2개가 연속으로 가치영역 안(VAL ≤ 종가 ≤ VAH)에서 마감하면
        반대쪽 경계 방향으로 진입(시가 > VAH 면 숏 → 목표 VAL, 시가 < VAL 이면 롱 → 목표 VAH).
        두 번째 봉 시작 09:35~13:00, 진입 = 그 다음 봉 시가. 손절 = 직전 2봉의 극값(숏은 고가, 롱은 저가), 익절 = 반대 경계 가격. 보유 120분. 하루 1회.
  값의 출처: 80% 룰(James Dalton 'Mind Over Markets'), 가치영역 70%
  왜 통할 것 같은가: 가치영역으로 되돌아 들어오면 반대쪽 경계까지 간다는 80% 통계가 있음.
  왜 안 통할 것 같은가: 지수 선물 얘기이고 SOXL 은 갭·추세가 강함. 손절이 두 봉 극값이라 넓고 목표 경계가 가깝거나 멀 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-VA80"
WIN_A, WIN_B = 5, 210   # 두 번째 봉의 시작 분
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["prev_d"]:
        return out
    vp = T.volume_profile(by_day[c["prev_d"]])
    if not vp:
        return out
    vah, val, o = vp["vah"], vp["val"], c["open"]
    if val <= o <= vah:
        return out
    side = -1 if o > vah else 1
    b5 = c["b5"]
    for i in range(1, len(b5)):
        if out:
            break
        if not (WIN_A <= b5[i]["m"] <= WIN_B):
            continue
        if not all(val <= x["c"] <= vah for x in (b5[i - 1], b5[i])):
            continue
        if side < 0:
            stop, tgt = max(b5[i - 1]["h"], b5[i]["h"]), val
        else:
            stop, tgt = min(b5[i - 1]["l"], b5[i]["l"]), vah
        E.enter(out, c, i, side, stop=stop, target=tgt, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
