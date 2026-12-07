# -*- coding: utf-8 -*-
"""n_r9.py — m045 PM2 무효 확인. 2026-10-13. (m043 점검을 통과했지만 NVDA·MU·QQQ 에서 같은 규칙이 승률 90~100% → 데이터 오염 의심)
[고정] ① 프리마켓 1분봉 시각별 평균 폭 (고−저)/시가 와 '고가·저가가 전일 종가와 정확히 같은 비율' 을 시각별로 본다 (SOXL·NVDA).
② 프리마켓(04:00~09:29) 봉의 고가·저가를 몸통(시가·종가 최대/최소)으로 바꿔 PM2 를 다시 돌린다 (익절·손절은 몸통 터치만 인정). 나머지 규칙·숫자는 m041 과 같음.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import n_r5 as R5, n_r2 as R2


def body(day):
    d = day.copy(); pre = d.t < 570
    d.loc[pre, "high"] = np.maximum(d.loc[pre, "open"], d.loc[pre, "close"]); d.loc[pre, "low"] = np.minimum(d.loc[pre, "open"], d.loc[pre, "close"])
    return d


if __name__ == "__main__":
    for sym in ("SOXL", "NVDA"):
        S = R5.load_full(sym)
        allp = pd.concat([D["day"][D["day"].t < 570].assign(pc=D["pc"]) for D in S.values()])
        allp["rng"] = (allp.high - allp.low) / allp.open
        allp["touch_pc"] = (allp.high == allp.pc) | (allp.low == allp.pc)
        g = allp.groupby("t").agg(rng=("rng", "mean"), touch=("touch_pc", "mean"))
        print(sym, "폭 중앙(시각별) %.4f%%" % (g.rng.median() * 100)); print((g.loc[[475, 479, 480, 481, 482, 485]] * 100).round(3).to_string())
    for sym, th, tp in (("SOXL", .03, .03), ("NVDA", .03, .03), ("QQQ", .01, .01)):
        S = R5.load_full(sym)
        for T in (360, 450):
            for xn, tend in (("X1", 565), ("X2", 955)):
                v = []
                for d, D in S.items():
                    day = body(D["day"]); p = day[day.t == T - 1]
                    if p.empty:
                        continue
                    x = float(p.close.iloc[0]) / D["pc"] - 1
                    if abs(x) < th:
                        continue
                    r = R5.sim(day, T, -int(np.sign(x)), tp, tp, tend)
                    if r is not None:
                        v.append((d, r))
                print(sym, T, xn, " | ".join(f"{p} {R2.fmt([r for d, r in v if R2.per(d) == p])}" for p in ("앞", "뒤", "새")))
