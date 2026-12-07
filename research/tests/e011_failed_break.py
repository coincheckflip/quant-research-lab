# -*- coding: utf-8 -*-
"""
e011_failed_break — 가짜 돌파(트랩) 반대 진입 (지지·저항: 가짜 돌파 반대 / 레벨 = 전일 고·저 + 프리마켓 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-FAILED-BREAK
  규칙: 레벨 = 전일 고가(PDH)·전일 저가(PDL)·프리마켓 고가(PMH)·프리마켓 저가(PML) (프리마켓은 개장 전 값).
        위 레벨(PDH/PMH): 5분봉 고가가 레벨×1.002 이상으로 올라갔다가, 그 봉 또는 바로 다음 봉이 레벨 아래에서 마감하면 숏.
        아래 레벨(PDL/PML): 저가가 레벨×0.998 이하로 내려갔다가 같은 봉/다음 봉이 레벨 위에서 마감하면 롱.
        손절 = 돌파 극값(그 두 봉 중 최고/최저) ±0.1%, 익절 = VWAP 또는 2R 중 가까운 것(VWAP 이 진입 방향 쪽이고 2R 보다 가까울 때만 VWAP).
        신호 봉 시작 10:00~15:00(m 30~330), 진입 = 마감 봉 다음 봉 시가, 보유 120분, 같은 레벨 하루 1번만, 하루 최대 2회.
  값의 출처: 'failed breakout / bull trap·bear trap' 표준형. 0.2% 는 대기열 값.
  왜 통할 것 같은가: 돌파에 올라탄 쪽이 갇혀 청산하며 반대로 쏠림(스톱 헌팅 후 반전).
  왜 안 통할 것 같은가: SOXL 은 변동 큼 — 0.2% 는 노이즈, 진짜 돌파의 눌림을 가짜로 오인. 추세일에 역추세.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-FAILED-BREAK"
EXC = 0.002
WIN_A, WIN_B = 30, 330
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    levels = []   # (이름, 가격, +1 위 레벨 / -1 아래 레벨)
    if c["pd"]:
        levels += [("PDH", c["pd"]["h"], 1), ("PDL", c["pd"]["l"], -1)]
    if c["pm"]:
        levels += [("PMH", c["pm"]["h"], 1), ("PML", c["pm"]["l"], -1)]
    b5 = c["b5"]
    used = set()
    for i, b in enumerate(b5):
        if len(out) >= 2:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        for name, L, k in levels:
            if name in used:
                continue
            side = 0
            ext = None
            if k == 1:
                if b["h"] >= L * (1 + EXC) and b["c"] < L:
                    side, ext = -1, b["h"]
                elif i > 0 and b5[i - 1]["h"] >= L * (1 + EXC) and b5[i - 1]["c"] >= L and b["c"] < L:
                    side, ext = -1, max(b["h"], b5[i - 1]["h"])
            else:
                if b["l"] <= L * (1 - EXC) and b["c"] > L:
                    side, ext = 1, b["l"]
                elif i > 0 and b5[i - 1]["l"] <= L * (1 - EXC) and b5[i - 1]["c"] <= L and b["c"] > L:
                    side, ext = 1, min(b["l"], b5[i - 1]["l"])
            if not side:
                continue
            used.add(name)
            e = E.next_open(c, i)
            if e is None:
                continue
            stop = ext * (1 + BUF) if side < 0 else ext * (1 - BUF)
            sd = side * (e - stop) / e
            if sd <= 0:
                continue
            tgt = e * (1 + side * 2 * max(sd, 0.005))
            v = c["vw"][i]
            if v is not None and side * (v - e) > 0 and side * (v - tgt) < 0:
                tgt = v
            E.enter(out, c, i, side, stop=stop, target=tgt, hold=HOLD, tag=FAMILY)
            if len(out) >= 2:
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
