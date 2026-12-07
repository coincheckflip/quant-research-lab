# -*- coding: utf-8 -*-
"""
g002_vwap_flip — 'VWAP Holy Grail'(QQQ·TQQQ 원문, Zarattini·Aziz 2024 'Volume Weighted Average Price (VWAP) The Holy Grail for Day Trading Systems') 항상 포지션 방식

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-VWAP-FLIP
  규칙: 09:35 첫 5분봉 종가가 VWAP(09:30 부터 누적, 1분봉 대표가×거래량) 위면 롱·아래면 숏(같으면 안 함), 09:35 봉 시가 진입.
        이후 1분봉 종가가 VWAP 를 반대로 넘으면(롱: 종가 < VWAP, 숏: 종가 > VWAP) 그 봉 종가에 청산하고 다음 봉 시가에 반대 방향 진입(항상 포지션). 진입은 15:30 까지, 15:55 강제 청산.
        R 의 sd = 진입 직전 봉 종가 시점 VWAP 와 진입가의 거리(최소 0.5%, 4% 넘으면 그 진입 건너뜀). 손절선 없음(반전이 곧 청산).
  값의 출처: Zarattini·Aziz (2024), SSRN 4631351. 원문 값 그대로(원문은 QQQ 에 5분봉 시가 ATR 기반 손절 없이 VWAP 반전, 롱·숏 모두).
  왜 통할 것 같은가: VWAP 는 기관 체결 기준선 — 위에서는 매수우위·아래서는 매도우위 라는 추세 편향.
  왜 안 통할 것 같은가: 반전이 하루 여러 번 → 왕복 비용 0.15% 가 쌓인다(원문은 QQQ 거의 무비용 가정). SOXL 은 VWAP 부근에서 잔파도가 많다.
  사후 착시 위험: 낮음 (고정 규칙).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-VWAP-FLIP"


def day_trades(by_day, d):
    b1 = by_day[d]
    bars = T.bars(b1, d, 1)
    if len(bars) < 10:
        return []
    bm = {b["m"]: b for b in bars}
    vw = {}
    pv = vv = 0.0
    for b in bars:
        pv += (b["h"] + b["l"] + b["c"]) / 3 * b["v"]
        vv += b["v"]
        vw[b["m"]] = pv / vv if vv > 0 else None
    if 4 not in bm or vw.get(4) is None or 0 not in bm:
        return []
    b5c = bm[4]["c"]
    side = 1 if b5c > vw[4] else (-1 if b5c < vw[4] else 0)
    if not side:
        return []
    out = []
    m_in = 5
    while m_in <= T.LAST_ENTRY_M and side:
        if (m_in - 1) not in vw or vw[m_in - 1] is None or m_in not in bm:
            break
        e = bm[m_in]["o"]
        sd = abs(e - vw[m_in - 1]) / e
        sd = max(sd, 0.005)

        def exit_fn(k, x, side=side):
            v = vw.get(G.bar_m(x))
            return v is not None and ((x[4] < v) if side > 0 else (x[4] > v))
        t = G.sim(b1, d, m_in, side, sd, exit_fn, tag=FAMILY)
        if not t:
            break
        out.append(t)
        if t["why"] != "지표 청산":
            break
        m_in = G.bar_m((t["t_out"], 0, 0, 0, 0, 0)) + 1
        side = -side
    return out


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
