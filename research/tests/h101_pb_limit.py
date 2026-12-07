# -*- coding: utf-8 -*-
"""
h101_pb_limit — ② 신호를 '시장가 다음 봉 시가' 대신 '신호 봉 종가 −0.2% 지정가'로 (트랙 H, 비용 0.08%)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-PB-LIMIT   (1번째)
  규칙: ② 신호(soxl_monitor.pull_at 기본 RULE: 시가 +2% 이동 + VWAP 위 3봉 + VWAP±0.3% 터치 + 양봉, 신호 봉 시작 10:00~12:00, 방향별 첫 신호)가 5분봉 마감에 서면,
        그 봉 종가 −0.2%(롱)/+0.2%(숏)에 지정가를 낸다. 유효 15분(1분봉 저가/고가가 닿아야 체결, 시가가 더 유리하면 시가 체결).
        손절 = 신호 봉 저점(고점) (체결가 대비 1.5%~3%, 3% 넘으면 그 주문은 없던 것), 익절 +3%, 보유 120분, 15:55 강제 청산. 하루 최대 1회 체결.
        체결 안 된 주문이 유효한 동안엔 새 주문 없음, 만료되면 다음 신호가 새 주문을 낼 수 있음.
  값의 출처: ② 규칙 그대로(사용자 실전 규칙), 지정가 −0.2%·유효 15분은 queue_h.md 의 사전 값. 비용 0.08% (lib_h.COST_H).
  왜 통할 것 같은가: 눌림 반등 신호 뒤에는 보통 한 번 더 흔들리므로 0.2% 아래 지정가는 더 싸게 사고 손절폭도 상대적으로 작아진다. 비용도 0.15→0.08%.
  왜 안 통할 것 같은가: 가장 강한 반등은 바로 올라가서 지정가가 안 닿는다(놓치는 매매 = 이길 매매). 닿은 것만 사면 '안 올라가는 것'을 고르는 역선택.
  사후 착시 위험: 낮음 (고정 규칙, 값 사전 정의).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-PB-LIMIT"
OFFSET, VALID, TP, HOLD = 0.002, 15, 0.03, 120
SMIN, SMAX = 0.015, 0.03


def day_trades(by, d):
    b1, b5, vw = C.ctx(by, d)

    def cands():
        for i, side, ref in C.pull_cands(b5, vw, d):
            b = b5[i]
            yield dict(m_place=b["m"] + 5, side=side, limit=b["c"] * (1 - side * OFFSET), stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
