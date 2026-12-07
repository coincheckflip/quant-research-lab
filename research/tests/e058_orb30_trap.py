# -*- coding: utf-8 -*-
"""
e058_orb30_trap — 개장 30분 레인지 가짜 돌파 반대 (지지·저항: 가짜 돌파 반대 / 레벨 = 개장 30분 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-ORB30-TRAP
  규칙: 레벨 = 개장 30분(09:30~10:00) 고가 H30 / 저가 L30. 10:00 이후 5분봉 종가가 H30 위로 마감한 봉 k 가 '돌파'.
        k 포함 이후 3봉(k+1~k+3, 15분) 안에 5분봉 종가가 H30 아래로 되돌아 마감하면 → 숏 (L30 아래 돌파 후 3봉 안에 L30 위로 마감하면 롱).
        다음 봉 시가 진입, 신호 10:00~14:30(m 30~300), 손절 = 돌파 이후 극값(숏은 돌파 구간 최고 고가) ±0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 'failed breakout / trap' 의 표준형(ORB30 의 반대 매매). 3봉 허용은 시험 전 고정.
  왜 통할 것 같은가: 돌파 추종자 손절 물량이 추가 하락 연료.
  왜 안 통할 것 같은가: e011(PDH/PM 가짜 돌파 반대) −0.07R, e044 터틀 수프 −0.25R.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-ORB30-TRAP"
WIN_A, WIN_B = 30, 300
WITHIN = 3
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    first = [b for b in b5 if b["m"] < 30]
    if len(first) < 6:
        return out
    H30, L30 = max(b["h"] for b in first), min(b["l"] for b in first)
    brk = {1: None, -1: None}      # 돌파 시작 인덱스
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if b["m"] < 30:
            continue
        if b["m"] > WIN_B:
            break
        sig = 0
        if brk[1] is not None and b["c"] < H30:
            if i - brk[1] <= WITHIN:
                sig = -1
                ext = max(x["h"] for x in b5[brk[1]:i + 1])
            brk[1] = None
        if brk[-1] is not None and b["c"] > L30:
            if i - brk[-1] <= WITHIN:
                sig = 1
                ext = min(x["l"] for x in b5[brk[-1]:i + 1])
            brk[-1] = None
        if b["c"] > H30 and brk[1] is None:
            brk[1] = i
        if b["c"] < L30 and brk[-1] is None:
            brk[-1] = i
        if sig:
            stop = ext * (1 + BUF) if sig < 0 else ext * (1 - BUF)
            E.enter(out, c, i, sig, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
