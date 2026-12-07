# -*- coding: utf-8 -*-
"""
e028_vwap_1sd — VWAP ±1σ 밴드 추세 따라가기 (보조지표/지지·저항: VWAP 표준편차 밴드의 첫 눌림)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-VWAP-1SD-TREND
  규칙: 그날 5분봉 VWAP 과 거래량 가중 표준편차 σ(lib_ta.vwap_bands). 상승 상태 = 5분봉 종가가 VWAP+1σ 위에서 3봉 연속 마감.
        상승 상태에서 어떤 봉의 저가가 VWAP+1σ 이하로 내려왔다가 종가가 VWAP+1σ 위에서 양봉으로 마감하면 롱(진입 다음 봉 시가).
        상승 상태는 종가가 VWAP 아래로 마감하면 해제. 하락 상태/숏은 대칭(VWAP−1σ 아래 3봉 연속, 고가가 VWAP−1σ 이상으로 올라왔다가 아래서 음봉 마감 → 숏).
        손절 = 신호 봉 반대 끝 ∓0.1%, 익절 2R, 보유 120분, 신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회.
  값의 출처: VWAP 표준편차 밴드 추세 매매(Brian Shannon 등). 1σ·3봉은 대기열 값. ② 의 'VWAP 터치'가 아니라 '+1σ 터치'이며 시가 대비 ±2% 조건 없음.
  왜 통할 것 같은가: 추세일에는 가격이 +1σ 위에 머물고 +1σ 가 동적 지지.
  왜 안 통할 것 같은가: 개장 직후는 σ 가 작아 밴드가 VWAP 에 붙어 신호가 노이즈. ② 과 겹치는 날이 많을 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-VWAP-1SD-TREND"
WIN_A, WIN_B = 30, 330
HOLD = 120
BUF = 0.001
RUN = 3
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    b5, vw, vs = c["b5"], c["vw"], c["vsd"]
    out = []
    up_run = dn_run = 0
    up_state = dn_state = False
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if vw[i] is None or vs[i] is None:
            continue
        ub, lb = vw[i] + vs[i], vw[i] - vs[i]
        side = 0
        if WIN_A <= b["m"] <= WIN_B:
            # 상태는 이전 봉들까지의 값
            if up_state and b["l"] <= ub and b["c"] > ub and b["c"] > b["o"]:
                side = 1
            elif dn_state and b["h"] >= lb and b["c"] < lb and b["c"] < b["o"]:
                side = -1
        # 상태 갱신 (이 봉 종가까지)
        up_run = up_run + 1 if b["c"] > ub else 0
        dn_run = dn_run + 1 if b["c"] < lb else 0
        if up_run >= RUN:
            up_state = True
        if dn_run >= RUN:
            dn_state = True
        if b["c"] < vw[i]:
            up_state = False
        if b["c"] > vw[i]:
            dn_state = False
        if not side:
            continue
        stop = b["l"] * (1 - BUF) if side > 0 else b["h"] * (1 + BUF)
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
