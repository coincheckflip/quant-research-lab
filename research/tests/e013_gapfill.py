# -*- coding: utf-8 -*-
"""
e013_gapfill — 전일 종가 갭 메우기 (지지·저항: 전일 종가 = 갭 레벨 / 반응 = 갭 방향 실패 후 반대 돌파)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-GAPFILL
  규칙: 시가가 전일 종가 대비 +1%~+4%(갭업) 또는 −1%~−4%(갭다운).
        개장 30분(m 0~29) 중 '뒤 15분(m 15~29)의 극값(갭업=고가, 갭다운=저가)이 앞 15분(m 0~14)의 극값을 넘지 못함'(갭 방향 연장 실패).
        10:00 이후(m ≥ 30) 5분봉 종가가 30분 레인지 반대쪽을 깨면(갭업: 30분 저가 아래 / 갭다운: 30분 고가 위) 전일 종가 방향 진입.
        손절 = 30분 레인지 반대 끝(갭업 숏: 30분 고가 +0.1% / 갭다운 롱: 30분 저가 −0.1%), 익절 = 전일 종가(목표가), 보유 180분.
        신호 봉 시작 m 30~180, 하루 1회.
  값의 출처: 'gap fill' 교과서 규칙(갭 후 첫 30분 실패 → 갭 메우기). 1~4% 는 대기열 값.
  왜 통할 것 같은가: 갭이 성장하지 못하면 갭 추종자가 갇혀 되돌림이 전일 종가까지 가는 경향.
  왜 안 통할 것 같은가: SOXL 갭은 대개 뉴스·섹터 이동이라 메워지지 않음. 목표(전일 종가)가 멀면 120분 안에 못 감.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-GAPFILL"
GAP_MIN, GAP_MAX = 0.01, 0.04
WIN_A, WIN_B = 30, 180
HOLD = 180
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    pc = c["pd"]["c"]
    gap = c["open"] / pc - 1
    if not (GAP_MIN <= abs(gap) <= GAP_MAX):
        return out
    g = 1 if gap > 0 else -1
    b5 = c["b5"]
    first = [b for b in b5 if 0 <= b["m"] < 15]
    second = [b for b in b5 if 15 <= b["m"] < 30]
    if not first or not second:
        return out
    if g > 0:
        if max(b["h"] for b in second) > max(b["h"] for b in first):
            return out
    else:
        if min(b["l"] for b in second) < min(b["l"] for b in first):
            return out
    rng = [b for b in b5 if 0 <= b["m"] < 30]
    hi, lo = max(b["h"] for b in rng), min(b["l"] for b in rng)
    for i, b in enumerate(b5):
        if out:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if g > 0 and b["c"] < lo:
            E.enter(out, c, i, -1, stop=hi * (1 + BUF), target=pc, hold=HOLD, tag=FAMILY)
        elif g < 0 and b["c"] > hi:
            E.enter(out, c, i, 1, stop=lo * (1 - BUF), target=pc, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
