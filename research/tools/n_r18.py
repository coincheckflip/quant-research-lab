# -*- coding: utf-8 -*-
"""n_r18.py — m068 국면 점검(정보): 앞·뒤에서 '반대(R)' 규칙이 앞만 좋고 뒤에서 뒤집히는 현상이 변동성 국면 때문인지.
[고정] 분기별: 12:00→15:55 수익률 평균·표준편차, 12:00 직전 60분 수익률과 이후 12:00→15:55 수익률의 상관(음=되돌림, 양=이어감), 일중 범위 평균.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
rows = []
for D in R2.load_days():
    r = D["rth"]; a = r[r.t == 659]; b = r[r.t == 719]; c = r[r.t == 720]
    if a.empty or b.empty or c.empty: continue
    d = D["d"]
    rows.append(dict(q=f"{d.year}Q{(d.month-1)//3+1}", pre=float(b.close.iloc[0]) / float(r[r.t == 660].open.iloc[0]) - 1,
                     post=float(r.close.iloc[-1]) / float(c.open.iloc[0]) - 1, rng=(r.high.max() - r.low.min()) / float(r.open.iloc[0])))
df = pd.DataFrame(rows)
g = df.groupby("q").apply(lambda x: pd.Series(dict(n=len(x), post_mean=x.post.mean() * 100, post_sd=x.post.std() * 100, corr=x.pre.corr(x.post), rng=x.rng.mean() * 100)))
print(g.round(2).to_string())
