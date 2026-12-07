# -*- coding: utf-8 -*-
"""
e019_squeeze — TTM 스퀴즈 해제 (보조지표: 변동성 압축 → 확장)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-SQUEEZE
  규칙: 5분봉 볼린저(20, 2σ)가 켈트너(EMA 20, ATR 20 × 1.5) 안에 있으면 '스퀴즈 중'.
        6봉 연속 스퀴즈 중이다가 볼린저가 켈트너 밖으로 나온 봉(해제 봉)이 끝났을 때, 모멘텀 = 종가 − SMA(20) 의 부호 방향으로 진입(다음 봉 시가).
        손절 = 켈트너 반대편 밴드(롱: 하단 / 숏: 상단), 익절 2R, 보유 120분. 신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회.
        직전 3거래일 5분봉으로 예열.
  값의 출처: John Carter TTM Squeeze 표준 파라미터(BB 20·2, KC 20·1.5), 6봉 최소 압축은 대기열 값.
  왜 통할 것 같은가: 변동성이 줄었다 늘 때 방향성이 생김.
  왜 안 통할 것 같은가: 3배 ETF 5분봉은 압축이 드물고, 해제 직후 이미 한 번 움직인 뒤라 늦음. 켈트너 반대편 손절이 멀어 2R 이 안 닿음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-SQUEEZE"
WIN_A, WIN_B = 30, 330
HOLD = 120
MIN_SQ = 6
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    cl = [b["c"] for b in bs]
    bm, bu, bl = T.bbands(cl, 20, 2.0)
    km, ku, kl = T.keltner(bs, 20, 1.5)
    ma = T.sma(cl, 20)
    sq = [None if None in (bu[j], bl[j], ku[j], kl[j]) else (bu[j] < ku[j] and bl[j] > kl[j]) for j in range(len(bs))]
    out = []
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        j = i0 + i
        if j < MIN_SQ or sq[j] is not False or any(s is not True for s in sq[j - MIN_SQ:j]) or ma[j] is None:
            continue
        mom = cl[j] - ma[j]
        if mom == 0:
            continue
        side = 1 if mom > 0 else -1
        stop = kl[j] if side > 0 else ku[j]
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
