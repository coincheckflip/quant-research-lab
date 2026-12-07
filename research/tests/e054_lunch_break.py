# -*- coding: utf-8 -*-
"""
e054_lunch_break — 점심 횡보 구간 돌파 (지지·저항: 돌파 추종 / 레벨 = 11:30~12:30 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-LUNCH-BREAK
  규칙: 레벨 = 11:30~12:30 ET(m 120~179)의 5분봉 고가 H·저가 L. 12:30~14:30(m 180~300) 5분봉 종가가 H 위로 마감 → 롱, L 아래로 마감 → 숏.
        다음 봉 시가 진입, 손절 = 구간 중간값 (H+L)/2, 익절 = 돌파 방향으로 구간 폭(H−L)만큼 더 간 가격(측정 이동), 보유 120분, 하루 1회.
  값의 출처: 장 중반 저변동 구간 후 '점심 후 돌파'(미국 데이트레이더의 midday range/lunch hour break). 시간대는 시험 전 고정.
  왜 통할 것 같은가: 거래가 얇은 구간의 압축 뒤 방향 확대.
  왜 안 통할 것 같은가: e036(IB 이탈)·e001(ORB) 과 같은 '레인지 돌파' 계열 −0.06~+0.02R.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-LUNCH-BREAK"
R_A, R_B = 120, 179
WIN_A, WIN_B = 180, 300
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    rng = [b for b in c["b5"] if R_A <= b["m"] <= R_B]
    if len(rng) < 10:
        return out
    H, L = max(b["h"] for b in rng), min(b["l"] for b in rng)
    mid, w = (H + L) / 2, H - L
    for i, b in enumerate(c["b5"]):
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if b["c"] > H:
            side, tgt = 1, H + w
        elif b["c"] < L:
            side, tgt = -1, L - w
        else:
            continue
        if E.enter(out, c, i, side, stop=mid, target=tgt, hold=HOLD, tag=FAMILY):
            break
        break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
