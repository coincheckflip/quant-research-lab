# -*- coding: utf-8 -*-
"""
h115_ema20_limit — 추세 방향 5분봉 20EMA 눌림에 미리 건 지정가 (트랙 H 새 계열: 이평 눌림 지정가)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-EMA20-LIMIT   (1번째)
  규칙: 전일 종가가 50일 평균 위인 날은 롱만(아래인 날은 숏만, 대칭). 5분봉(직전 3거래일 예열 포함)의 EMA9 · EMA20. 5분봉 i 마감 때(주문 시각 m_place = 봉 시작+5, 10:00~12:30 = 30~180):
        롱 조건 = EMA9 > EMA20 · EMA20 이 3봉 전보다 높음 · 봉 종가 > 그날 VWAP(M.vwap_series) · 봉 종가 > EMA20×(1+0.3%) (아직 눌리지 않았을 때만).  숏은 부등호 반대.
        조건이 서면 EMA20_i 값에 지정가(롱 매수/숏 매도), 유효 5분(다음 봉 마감에 새 EMA 로 다시). 체결되면 손절 2.5% 고정, 익절 +2%, 15:55 청산, 하루 1회.
  값의 출처: 데이트레이더 표준 EMA 9·20(Raschke 'Holy Grail' 의 20EMA 눌림, Warrior Trading 9/20 EMA 눌림). 0.3%·5분·2.5%·2% 는 사전 고정(사용자 조건).
  왜 통할 것 같은가: 추세 날 20EMA 는 눌림 지지선으로 가장 널리 쓰이는 선. 미리 걸면 반등 확인 전에 싸게 산다.
  왜 안 통할 것 같은가: E 트랙 e020(EMA 구름)·e053(Holy Grail)이 불통과. 20EMA 까지 오는 눌림은 ② 의 VWAP 터치+양봉 확인이 없어 h102 처럼 확인 없는 매수 = 평균 0 일 수 있다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

M = H.M
FAMILY = "H-EMA20-LIMIT"
NEAR, VALID, SD, TP = 0.003, 5, 0.025, 0.02
M_FIRST, M_LAST_PLACE = 30, 180
_days = {}


def day_trades(by, d):
    tr = C.trend50(d)
    if tr == 0:
        return None
    if "all" not in _days:
        _days["all"] = sorted(by)
    bs, i0 = T.bars_hist(by, _days["all"], d, n=5, back=3)
    if i0 >= len(bs):
        return None
    cl = [b["c"] for b in bs]
    e9, e20 = T.ema(cl, 9), T.ema(cl, 20)
    b1, b5, vw = C.ctx(by, d)
    if len(b5) != len(bs) - i0:
        return None

    def cands():
        for k in range(3, len(b5) - 1):
            j = i0 + k
            b = b5[k]
            mp = b["m"] + 5
            if mp < M_FIRST or mp > M_LAST_PLACE or vw[k] != vw[k] or None in (e9[j], e20[j], e20[j - 3]):
                continue
            if (e9[j] - e20[j]) * tr <= 0 or (e20[j] - e20[j - 3]) * tr <= 0:
                continue
            if (b["c"] - vw[k]) * tr <= 0:
                continue
            if (b["c"] / e20[j] - 1) * tr < NEAR:
                continue
            yield dict(m_place=mp, side=tr, limit=e20[j])
    return C.one_per_day(b1, d, cands(), tag=FAMILY, valid=VALID, sd=SD, tp=TP, hold=600, smin=SD, smax=SD)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
