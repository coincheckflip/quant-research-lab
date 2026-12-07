# -*- coding: utf-8 -*-
"""
e102_pm_volume — 프리마켓 거래량 급증(20일 평균 2배) + 갭 방향 첫 5분 레인지 돌파 (보조지표: 거래량 / 갭 앤 고)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-PM-VOLUME
  규칙: 프리마켓(04:00~09:29 ET) 총 거래량 ≥ 직전 20거래일 프리마켓 평균의 2배, 프리마켓 마지막 가격이 전일 종가 대비 ±1% 이상(갭 방향).
        첫 5분봉(09:30) 고가/저가를 레인지로: 갭업이면 이후 5분봉 종가 > 첫 봉 고가 → 롱, 갭다운이면 종가 < 첫 봉 저가 → 숏.
        신호 09:35~10:30(m 5~60), 다음 봉 시가 진입, 손절 = 첫 봉 반대 끝 ∓0.1%(4% 넘으면 패스), 익절 2R, 보유 120분, 하루 1회.
  값의 출처: Ross Cameron 류 'gap & go' 의 '프리마켓 상대거래량' 필터(관심 종목 기준 5배, 여기선 ETF 라 2배로 하향 — 결과 보기 전 고정).
  왜 통할 것 같은가: 프리마켓에서 거래가 몰린 갭은 정규장까지 이어질 재료가 있다는 관행.
  왜 안 통할 것 같은가: e041·e064·e086 갭 돌파 계열 마이너스. SOXL 프리마켓은 얇고 매일 변동.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-PM-VOLUME"
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    pm = c["pm"]
    if not pm or not c["pd"] or len(c["b5"]) < 4 or c["b5"][0]["m"] != 0:
        return out
    p = T.prev_days(d, 20)
    if len(p) < 20:
        return out
    vs = [T.premarket(x) for x in p]
    vs = [x["v"] for x in vs if x]
    if len(vs) < 15:
        return out
    if pm["v"] < 2 * sum(vs) / len(vs):
        return out
    gap = pm["last"] / c["pd"]["c"] - 1
    if abs(gap) < 0.01:
        return out
    H0, L0 = c["b5"][0]["h"], c["b5"][0]["l"]
    for i, b in enumerate(c["b5"]):
        if not (5 <= b["m"] <= 60):
            continue
        if gap > 0 and b["c"] > H0:
            E.enter(out, c, i, 1, stop=L0 * (1 - BUF), tp_R=2.0, hold=120, tag=FAMILY)
            break
        if gap < 0 and b["c"] < L0:
            E.enter(out, c, i, -1, stop=H0 * (1 + BUF), tp_R=2.0, hold=120, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
