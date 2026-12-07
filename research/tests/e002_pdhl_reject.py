# -*- coding: utf-8 -*-
"""
e002_pdhl_reject — 전일 고가/저가 첫 터치 거부 (지지·저항: 첫 터치 반등/거부 / 레벨 = 전일 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PDHL-REJECT
  규칙: 그날 처음 전일 고가(PDH)에 닿은 5분봉(고가 ≥ PDH)이 PDH 아래에서 음봉으로 마감하면 숏.
        전일 저가(PDL)는 대칭(처음 닿은 봉이 PDL 위에서 양봉 마감 → 롱). '처음'은 개장부터 센다(10:00 전에 첫 터치가 났으면 그 레벨은 쓰지 않음).
        신호 봉 시작 10:00~15:00. 진입 = 다음 봉 시가. 손절 = 그 봉 고가(저가) ±0.1%.
        익절 = 진입가에서 VWAP 까지의 거리와 2R 중 더 먼 쪽(VWAP 이 반대편이거나 2R 보다 가까우면 2R). 보유 120분. 하루 최대 2회(레벨 둘).
  값의 출처: 전일 고저는 가장 흔한 지지·저항, 첫 터치 거부는 레벨 트레이딩의 기본형 (대기열 교과서 값)
  왜 통할 것 같은가: 전일 극값은 많은 사람이 보는 가격이라 첫 시험에서 매물이 나옴.
  왜 안 통할 것 같은가: 상승장에선 PDH 가 뚫려 올라가는 날이 많아 숏이 계속 당함. 손절이 봉 극값 + 0.1% 라 좁은 날은 4% 안이어도 노이즈에 털림.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PDHL-REJECT"
WIN_A, WIN_B = 30, 330
HOLD = 120
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    pdh, pdl = c["pd"]["h"], c["pd"]["l"]
    done = {1: False, -1: False}   # 그 레벨의 첫 터치가 이미 지나갔나
    for i, b in enumerate(c["b5"]):
        if len(out) >= 2:
            break
        for lvl in (1, -1):        # 1: PDH 거부(숏), -1: PDL 거부(롱)
            if done[lvl]:
                continue
            touch = b["h"] >= pdh if lvl == 1 else b["l"] <= pdl
            if not touch:
                continue
            done[lvl] = True
            if not (WIN_A <= b["m"] <= WIN_B):
                continue
            if lvl == 1 and not (b["c"] < pdh and b["c"] < b["o"]):
                continue
            if lvl == -1 and not (b["c"] > pdl and b["c"] > b["o"]):
                continue
            side = -lvl
            e = E.next_open(c, i)
            if e is None:
                continue
            stop = b["h"] * (1 + BUF) if side < 0 else b["l"] * (1 - BUF)
            sd = side * (e - stop) / e
            if sd <= 0:
                continue
            sd_eff = max(sd, 0.005)
            tgt = e * (1 + side * 2 * sd_eff)
            v = c["vw"][i]
            if v is not None and side * (v - e) > 0 and side * (v - tgt) > 0:
                tgt = v
            E.enter(out, c, i, side, stop=stop, target=tgt, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
