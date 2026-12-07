# -*- coding: utf-8 -*-
"""
e037_heikin — 헤이킨아시 추세 전환 확인 (보조지표: 평균봉)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-HEIKIN
  규칙: 5분봉으로 헤이킨아시(HA) 캔들 — HA종가 = (시+고+저+종)/4, HA시가 = (직전 HA시가 + 직전 HA종가)/2 (직전 3거래일 봉부터 이어서 계산), HA고가 = max(고, HA시가, HA종가), HA저가 = min(저, HA시가, HA종가).
        롱: 두 봉 전 HA 가 음봉(HA종가<HA시가)이고, 직전 봉과 이번 봉이 모두 양봉이며 둘 다 아랫꼬리가 없을 때(실제 저가 ≥ HA시가) → 이번 봉 마감 후 다음 봉 시가 진입.
        숏은 대칭(두 봉 전 양봉, 직전·이번 음봉이며 둘 다 윗꼬리 없음: 실제 고가 ≤ HA시가).
        손절 = 최근 5개 HA 봉 극값(롱 HA저가 최저 / 숏 HA고가 최고), 청산 = HA 봉 색이 반대로 마감하면 그 봉 종가에 청산(지표 청산), 익절 없음, 보유 120분.
        신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회.
  값의 출처: 헤이킨아시(Munehisa Homma 계열 평균봉) — '꼬리 없는 연속 봉 = 강한 추세' 표준 해석.
  왜 통할 것 같은가: 평균봉이 휩쏘를 평활해 추세 구간을 잡아 줌.
  왜 안 통할 것 같은가: 신호가 늦고 e003·e010·e020 처럼 지표 청산이 작은 손실을 반복할 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-HEIKIN"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
EPS = 1e-9
ONE = timedelta(minutes=1)


def heikin(bs):
    out = []
    for k, b in enumerate(bs):
        c = (b["o"] + b["h"] + b["l"] + b["c"]) / 4
        o = (b["o"] + b["c"]) / 2 if k == 0 else (out[-1]["o"] + out[-1]["c"]) / 2
        out.append(dict(o=o, c=c, h=max(b["h"], o, c), l=min(b["l"], o, c)))
    return out


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    ha = heikin(bs)
    b5 = c["b5"]
    n = len(b5)
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        j = i0 + i
        h0, h1, h2 = ha[j - 2], ha[j - 1], ha[j]
        side = 0
        if h0["c"] < h0["o"] and h1["c"] > h1["o"] and h2["c"] > h2["o"] \
                and bs[j - 1]["l"] >= h1["o"] - EPS and bs[j]["l"] >= h2["o"] - EPS:
            side = 1
        elif h0["c"] > h0["o"] and h1["c"] < h1["o"] and h2["c"] < h2["o"] \
                and bs[j - 1]["h"] <= h1["o"] + EPS and bs[j]["h"] <= h2["o"] + EPS:
            side = -1
        if not side:
            continue
        w = ha[max(0, j - 4):j + 1]
        stop = min(x["l"] for x in w) if side > 0 else max(x["h"] for x in w)
        ends = {T.t_utc(d, b5[k]["m"] + 5) for k in range(i + 1, n)
                if (side > 0 and ha[i0 + k]["c"] < ha[i0 + k]["o"]) or (side < 0 and ha[i0 + k]["c"] > ha[i0 + k]["o"])}
        E.enter(out, c, i, side, stop=stop, hold=HOLD, tag=FAMILY,
                exit_fn=lambda k, x, ends=ends: (x[0] + ONE) in ends)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
