# -*- coding: utf-8 -*-
"""
h102_pb_vwap_limit — ② 의 '추세 + VWAP 위 3봉' 조건이 서면 VWAP 근처에 미리 지정가를 걸어 둔다 (트랙 H, 비용 0.08%)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-PB-VWAP-LIMIT   (1번째)
  규칙: 5분봉 i 마감 때 ② 의 앞 3조건이 서 있으면(롱: (종가/시가−1) ≥ +2% · 직전 3봉 i−3..i−1 종가가 VWAP 위 · i 봉 종가도 VWAP 위. 숏 대칭 −2% · 아래)
        VWAP_i ×(1+0.1%)(롱) / ×(1−0.1%)(숏)에 지정가를 낸다(유효 5분 — 다음 5분봉이 마감하면 새 VWAP 으로 다시 건다).
        주문은 신호 봉 시작 10:00(m=30)부터 마감 시각 12:30(m_place ≤ 180) 까지만. 손절 고정 2.5%, 익절 +3%, 보유 120분, 15:55 청산, 하루 1회 체결.
        (② 의 '터치 + 양봉' 확인은 안 함 — 확인 전에 걸어 두는 것이 이 가설의 요점)
  값의 출처: ② 값(2%·3봉·0.3%) + queue_h.md 사전 값(VWAP+0.1%·손절 2.5%·익절 3%·12:30).
  왜 통할 것 같은가: 추세 날 VWAP 은 가장 많이 반응하는 가격. 미리 걸면 확인 봉이 끝난 뒤 오르기 시작한 뒤가 아니라 눌림 바닥에서 산다.
  왜 안 통할 것 같은가: 확인(양봉)이 없으니 VWAP 을 깨고 내려가는 날도 산다. 손절 2.5% 가 ② 의 눌림 봉 저점 손절(1.5~2.5%)보다 깊다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402

FAMILY = "H-PB-VWAP-LIMIT"
MOVE, NABOVE, OFF = 0.02, 3, 0.001
STOP_SD, TP, HOLD, VALID = 0.025, 0.03, 120, 5
M_FIRST, M_LAST_PLACE = 30, 180


def day_trades(by, d):
    b1, b5, vw = C.ctx(by, d)

    def cands():
        for i in range(NABOVE, len(b5) - 1):
            b = b5[i]
            mp = b["m"] + 5
            if b["m"] < M_FIRST or mp > M_LAST_PLACE or vw[i] != vw[i]:
                continue
            for side in (1, -1):
                if (b["c"] / b5[0]["o"] - 1) * side < MOVE:
                    continue
                if not all((b5[k]["c"] - vw[k]) * side > 0 for k in range(i - NABOVE, i + 1)):
                    continue
                yield dict(m_place=mp, side=side, limit=vw[i] * (1 + side * OFF), sd=STOP_SD)
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, tp=TP, hold=HOLD, smin=STOP_SD, smax=STOP_SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
