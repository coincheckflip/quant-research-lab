# -*- coding: utf-8 -*-
"""
h105_trend_day_pb — 추세 날 VWAP 눌림 지정가 (트랙 H B계열: 손절 3% · 익절 2% · 하루 1회 · 장중 청산)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-TREND-DAY-PB   (1번째)
  규칙: 전일 종가가 직전 50거래일 종가 평균 위인 날만 롱(아래인 날은 숏, 대칭). 10:30(m=60) 에 완성된 5분봉(10:25 봉까지)으로 판단:
        롱 조건 = 마지막 종가 > 그날 시가 · 마지막 종가 > VWAP · 첫 60분 저가 > 전일 종가.  (숏: 마지막 종가 < 시가 · < VWAP · 첫 60분 고가 < 전일 종가)
        조건이 서면 그 시점 VWAP 가격에 지정가(롱 매수/숏 매도) — 12:30 까지 유효(120분). 체결되면 손절 3% 고정, 익절 +2%, 15:55 강제 청산(최대 보유 제한 없음).
        하루 1회, 조건이 안 서면 그날은 쉼.
  값의 출처: queue_h.md 사전 값(사용자 조건: 손절 2~3% · 익절 1~2%) · 50일선·VWAP 는 E·F 트랙의 표준 값.
  왜 통할 것 같은가: 상승 추세의 날(전일 종가 위에서 계속 올라가는 날) VWAP 은 기관 평균단가 — 눌림 때 지지되고 2% 반등은 SOXL 변동성에서 흔하다.
  왜 안 통할 것 같은가: 손절 3% : 익절 2% 면 승률 62% 이상이어야 평균 > 0. 조건이 까다로워 매매가 110회 미만일 수 있다(역선택: 안 깨지는 날만 안 닿음).
  사후 착시 위험: 낮음 (사용자 조건 그대로, 값 사전 정의).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-TREND-DAY-PB"
M_PLACE, VALID = 60, 120
SD, TP = 0.03, 0.02


def day_trades(by, d):
    tr = C.trend50(d)
    pc = T.prev_ohlc(d)
    if tr == 0 or pc is None:
        return None
    b1, b5, vw = C.ctx(by, d)
    k = [i for i, b in enumerate(b5) if b["m"] + 5 <= M_PLACE]
    if len(k) < 10 or vw[k[-1]] != vw[k[-1]]:
        return None
    i = k[-1]
    c = b5[i]["c"]
    if tr > 0:
        ok = c > b5[0]["o"] and c > vw[i] and min(b5[j]["l"] for j in k) > pc["c"]
    else:
        ok = c < b5[0]["o"] and c < vw[i] and max(b5[j]["h"] for j in k) < pc["c"]
    if not ok:
        return None
    cands = [dict(m_place=M_PLACE, side=tr, limit=vw[i])]
    return C.one_per_day(b1, d, cands, tag=FAMILY, valid=VALID, sd=SD, tp=TP, hold=600, smin=SD, smax=SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
