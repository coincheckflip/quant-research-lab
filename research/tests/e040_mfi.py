# -*- coding: utf-8 -*-
"""
e040_mfi — 자금흐름지수 MFI(14) 과매도/과매수 복귀 (보조지표: 거래량 가중 오실레이터)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-MFI
  규칙: 5분봉 MFI(14): 대표가 = (고+저+종)/3, 자금흐름 = 대표가 × 거래량, 대표가가 직전보다 오르면 양(+) 흐름 / 내리면 음(−) 흐름, MFI = 100 − 100/(1 + 14봉 양흐름합/음흐름합).
        롱: MFI 가 20 이하였다가 이번 봉에서 20 위로 올라서는 봉. 숏: MFI 가 80 이상이었다가 80 아래로 내려오는 봉.
        (대기열 원문의 '50 위로 복귀'는 모호해 MFI 표준 해석인 20/80 복귀로 고정.)
        손절 = 최근 5개 5분봉 극값, 익절 2R, 보유 120분, 진입 = 다음 봉 시가. 신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회. 직전 3거래일 봉으로 예열.
  값의 출처: Gene Quong·Avrum Soudack MFI — 14기간, 20/80 표준.
  왜 통할 것 같은가: 거래량이 반영된 과매도 복귀 = 매도 소진.
  왜 안 통할 것 같은가: 오실레이터 역추세 4개(e004·e014·e030·e035)가 모두 마이너스. 거래량 가중도 크게 다르지 않을 것.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-MFI"
WIN_A, WIN_B = 30, 330
HOLD = 120
N = 14
MAX_PER_DAY = 2


def mfi(bs, n=N):
    tp = [(b["h"] + b["l"] + b["c"]) / 3 for b in bs]
    pos, neg = [0.0], [0.0]
    for i in range(1, len(bs)):
        f = tp[i] * bs[i]["v"]
        pos.append(f if tp[i] > tp[i - 1] else 0.0)
        neg.append(f if tp[i] < tp[i - 1] else 0.0)
    out = [None] * len(bs)
    for i in range(n, len(bs)):
        p, q = sum(pos[i - n + 1:i + 1]), sum(neg[i - n + 1:i + 1])
        out[i] = 100.0 if q == 0 else 100 - 100 / (1 + p / q)
    return out


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    m = mfi(bs)
    b5 = c["b5"]
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        j = i0 + i
        if m[j] is None or m[j - 1] is None:
            continue
        side = 0
        if m[j - 1] <= 20 and m[j] > 20:
            side = 1
        elif m[j - 1] >= 80 and m[j] < 80:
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
