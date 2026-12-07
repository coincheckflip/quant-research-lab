# -*- coding: utf-8 -*-
"""
g022_org_ce — ICT Opening Range Gap 의 'Consequent Encroachment'(갭 중간 50%) 지지·저항

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ORG-CE
  규칙: 갭 = 개장 시가 − 전일 정규장 종가. |갭| ≥ 직전 14일 일봉 ATR(가격 단위)의 20% 인 날만. 갭 중간 CE = (시가 + 전일 종가)/2.
        갭업: 5분봉 i(시작 m 5~145)의 저가 ≤ CE 이고 종가 > CE 이고 양봉이면(CE 에서 지지) → 롱, 다음 봉 시가 진입. 갭다운은 대칭(고가 ≥ CE, 종가 < CE, 음봉 → 숏).
        손절 = 전일 종가(갭이 완전히 메워지면 손절), 익절 = 손절폭의 2배(tp_R=2), 15:55 강제 청산(손절폭 0.5%~4% 밖이면 건너뜀). 하루 1회.
  값의 출처: ICT(Inner Circle Trader) Opening Range Gap / NWOG·NDOG — 갭의 50%(Consequent Encroachment)가 지지·저항으로 작용. 'ATR 20%' 는 출처에 수치가 없어 SOXL 변동성에 맞춰 '의미 있는 갭' 을 정한 값(결과 보기 전에 정함).
  왜 통할 것 같은가: 갭 중간에서 지지받으면 갭 방향 연장, 갭의 절반이 '공정가' 라는 스마트머니 가설.
  왜 안 통할 것 같은가: e013·e076 에서 갭 레벨 반응은 우위 없음. 손절(전일 종가)이 CE 의 갭 절반만큼 떨어져 있어 갭이 작으면 손절이 짧아 노이즈에 걸린다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-ORG-CE"
ATR_FRAC = 0.2
SIG_A, SIG_B = 5, 145


def day_trades(by_day, d):
    pd_ = T.prev_ohlc(d)
    atr = T.daily_atr(d, 14)
    if pd_ is None or atr is None:
        return []
    b1 = by_day[d]
    op, pc = b1[0][1], pd_["c"]
    gap = op - pc
    if abs(gap) < ATR_FRAC * atr:
        return []
    ce = (op + pc) / 2
    up = gap > 0
    b5 = T.bars(b1, d, 5)
    for i in range(len(b5) - 1):
        b = b5[i]
        if not (SIG_A <= b["m"] <= SIG_B):
            continue
        if up and b["l"] <= ce and b["c"] > ce and b["c"] > b["o"]:
            side = 1
        elif (not up) and b["h"] >= ce and b["c"] < ce and b["c"] < b["o"]:
            side = -1
        else:
            continue
        t = T.trade(b1, d, b["m"] + 5, side, stop=pc, tp_R=2.0, hold=400, tag=FAMILY)
        return [t] if t else []
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
