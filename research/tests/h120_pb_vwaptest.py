# -*- coding: utf-8 -*-
"""
h120_pb_vwaptest — ② 신호 뒤 '신호 봉 종가 −%' 대신 VWAP 재시험(VWAP+0.1%)에 지정가 (트랙 H 새 계열: 구조 기준 지정가)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-PB-VWAPTEST   (1번째)
  규칙: ② 신호(pull_at 기본 RULE, 방향별 첫 신호)가 5분봉 마감에 서면 그 봉 마감 시점 VWAP_i ×(1+0.1%)(롱)/×(1−0.1%)(숏)에 지정가(신호 봉은 VWAP 을 터치하고 위로 마감한 봉이므로 VWAP 의 재시험).
        단 주문가가 신호 봉 종가보다 낮을(롱)/높을(숏) 때만 낸다(아니면 시장가와 같아지므로 그 신호는 건너뜀·방향의 첫 신호를 소모). 유효 15분.
        손절 = 신호 봉 저점(고점) 1.5~3%, 익절 +3%, 120분, 15:55 청산, 하루 1회.
  값의 출처: ② 값 + VWAP 재시험(0.1% 호가 여유) — h101 의 '종가 −0.2%' 퍼센트 대신 가격 구조(VWAP)를 기준으로 한 지정가. 값 하나도 결과를 보고 고르지 않음.
  왜 통할 것 같은가: 눌림 신호 봉 뒤 VWAP 을 한 번 더 시험하는 가격은 ② 의 근거 레벨 그 자체 — 퍼센트 값보다 의미 있는 체결가.
  왜 안 통할 것 같은가: VWAP 은 신호 봉 저점 가까이 있어 손절이 너무 가까워(smin 1.5% 로 확대) 체결 직후 흔들려 손절될 수 있다. 되돌림이 얕은 강한 신호가 안 닿는다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-PB-VWAPTEST"
OFF, VALID, TP, HOLD = 0.001, 15, 0.03, 120
SMIN, SMAX = 0.015, 0.03


def day_trades(by, d):
    b1, b5, vw = C.ctx(by, d)

    def cands():
        for i, side, ref in C.pull_cands(b5, vw, d):
            b = b5[i]
            lim = vw[i] * (1 + side * OFF)
            if (b["c"] - lim) * side <= 0:
                continue
            yield dict(m_place=b["m"] + 5, side=side, limit=lim, stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
