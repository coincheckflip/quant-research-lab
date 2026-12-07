# -*- coding: utf-8 -*-
"""d_base.py — D2·D3 무작위 기준선 (d_full.py 후보 확인). 같은 구간·같은 횟수의 무작위 진입 150회의 평균 분포 → 실제가 95선 위인지.
 D3 기준선: 종가>200일선인 날 무작위 진입, 종가>5일선이 될 때까지 보유(같은 청산). D2 기준선: 무작위 날 진입 후 3거래일 보유. 횟수는 d_full.py 출력의 구간별 횟수."""
import numpy as np, io, contextlib, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
with contextlib.redirect_stdout(io.StringIO()):
    import d_full as F
rng = np.random.default_rng(41)
def base(name, k, counts, kind):
    df = F.load(name); c = df.Close; dr = F.lev_daily(df, k); idx = df.index; sma5 = c.rolling(5).mean(); sma200 = c.rolling(200).mean(); out = []
    for (lab, a, b), n in zip(F.PER, counts):
        cand = [t for t in range(201, len(idx) - 15) if a <= idx[t] <= b and c.iloc[t] > sma200.iloc[t]] if kind == "D3" else [t for t in range(5, len(idx) - 6) if a <= idx[t] <= b]
        sims = []
        for _ in range(150):
            rs = []
            for t in rng.choice(cand, n, replace=False):
                if kind == "D3":
                    j = t + 1
                    while j < len(idx) - 1 and not (c.iloc[j] > sma5.iloc[j]): j += 1
                else: j = t + 3
                rs.append(float(np.prod(1 + dr.iloc[t + 1:j + 1].values) - 1) - F.COST)
            sims.append(np.mean(rs))
        out.append(f"{lab}: 무작위 평균 {np.mean(sims)*100:+.2f}% 95선 {np.percentile(sims,95)*100:+.2f}%")
    return " | ".join(out)
for name, k, lab, c3, c2 in (("QQQ", 1, "QQQ 1배", (64, 76, 72), (130, 96, 104)), ("SPY", 1, "SPY 1배", (123, 64, 78), (204, 96, 104)), ("SPY", 3, "SPY×3", (123, 64, 78), (204, 96, 104)), ("SOXX", 1, "SOXX 1배", (41, 64, 69), (102, 96, 104)), ("SOXX", 3, "SOXX×3", (41, 64, 69), (102, 96, 104))):
    print(lab, "D3 기준선:", base(name, k, c3, "D3")); print(lab, "D2 기준선:", base(name, k, c2, "D2"))
