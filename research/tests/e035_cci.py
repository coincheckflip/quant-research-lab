# -*- coding: utf-8 -*-
"""
e035_cci — CCI(20) ±100 복귀 반전 (보조지표: 상품채널지수)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CCI
  규칙: 5분봉 CCI(20) = (대표가 − SMA20(대표가)) / (0.015 × 평균편차), 대표가 = (고+저+종)/3.
        롱: CCI 가 −100 이하였다가 이번 봉 종가에서 −100 위로 복귀(직전 ≤ −100, 이번 > −100). 숏: +100 이상이었다가 +100 아래로 복귀.
        손절 = 최근 5개 5분봉 극값, 익절 2R, 보유 120분, 진입 = 다음 봉 시가. 신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회. 직전 3거래일 봉으로 예열.
  값의 출처: Donald Lambert 의 CCI — 기간 20, ±100 이 표준.
  왜 통할 것 같은가: 극단 이탈 후 복귀는 평균회귀 매수/매도 신호.
  왜 안 통할 것 같은가: 오실레이터 역추세 계열(e004·e014·e030)이 모두 마이너스였음. 추세일에 연속 역방향 진입.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CCI"
WIN_A, WIN_B = 30, 330
HOLD = 120
N = 20
MAX_PER_DAY = 2


def cci(bs, n=N):
    tp = [(b["h"] + b["l"] + b["c"]) / 3 for b in bs]
    out = [None] * len(bs)
    for i in range(n - 1, len(bs)):
        w = tp[i - n + 1:i + 1]
        m = sum(w) / n
        md = sum(abs(x - m) for x in w) / n
        out[i] = (tp[i] - m) / (0.015 * md) if md > 0 else 0.0
    return out


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    cc = cci(bs)
    b5 = c["b5"]
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        j = i0 + i
        if cc[j] is None or cc[j - 1] is None:
            continue
        side = 0
        if cc[j - 1] <= -100 and cc[j] > -100:
            side = 1
        elif cc[j - 1] >= 100 and cc[j] < 100:
            side = -1
        if not side:
            continue
        w = b5[max(0, i - 4):i + 1]
        stop = min(x["l"] for x in w) if side > 0 else max(x["h"] for x in w)
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
