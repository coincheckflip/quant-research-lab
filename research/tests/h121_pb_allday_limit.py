# -*- coding: utf-8 -*-
"""
h121_pb_allday_limit — ② 신호 시간대를 종일(신호 봉 시작 10:00~15:00)로 넓힌 지정가 (트랙 H 새 계열: 매매 수 확보)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-PB-ALLDAY-LIMIT   (1번째)
  규칙: ② 신호(pull_at: 시가 +2% 이동 · VWAP 위 3봉 · VWAP±0.3% 터치 · 양봉)를 그대로 쓰되 신호 봉 시작 허용 시간만 10:00~12:00(t1=150)에서 10:00~15:00(t1=330)으로.
        신호 봉 마감에 종가 −0.1%(롱)/+0.1%(숏) 지정가, 유효 15분, 손절 신호 봉 저점(고점) 1.5~3%, 익절 +3%, 보유 120분(15:55 강제 청산), 하루 1회, 방향별 첫 신호.
        (d005_pc_union_allday 가 트랙 D 에서 종일 확장으로 통과했던 아이디어 — 여기서는 ② 신호원 그대로, 지정가·0.08%.)
  값의 출처: ② 값 + 시간대 확장(t1=330 = 신호 봉 시작 15:00, 15:30 진입 금지 안에 들어감). 지정가 0.1%·15분은 h113 과 같다.
  왜 통할 것 같은가: 오전에 신호가 안 난 추세 날도 오후에 눌림이 오면 같은 근거가 서고, 하루 1회라 오전 신호가 있던 날은 그대로다(추가분은 오전에 신호 없던 날 뿐).
  왜 안 통할 것 같은가: 오후 눌림은 추세 소진 구간이라 질이 낮을 수 있다(② 의 t1 을 정할 때 이유가 있었을 것). 오후엔 보유 120분을 못 채우고 15:55 에 청산된다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import harness as H   # noqa: E402

M = H.M
FAMILY = "H-PB-ALLDAY-LIMIT"
OFFSET, VALID, TP, HOLD = 0.001, 15, 0.03, 120
SMIN, SMAX = 0.015, 0.03
RULE = dict(M.RULE, t1=330)


def day_trades(by, d):
    b1, b5, vw = C.ctx(by, d)

    def cands():
        for i, side, ref in C.pull_cands(b5, vw, d, rule=RULE):
            b = b5[i]
            yield dict(m_place=b["m"] + 5, side=side, limit=b["c"] * (1 - side * OFFSET), stop=ref)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
