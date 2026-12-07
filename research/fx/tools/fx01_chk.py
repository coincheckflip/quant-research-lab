# 위치: SOXL_cloud/research/fx/tools — 실행: python research/fx/tools/fx01_load.py (repo 루트에서)
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np
res=pd.read_pickle(os.path.join(FX,"res.pkl"))
for v in ("base","V3"):
    x=res[v].R
    y=x.groupby(x.index.year).agg(["count","mean","sum"])
    print(v); print(y.round(3).T.to_string())
    for risk in (1,2):
        r=x[x.index>="2021-07-01"]; eq=(1+r*risk/100).cumprod(); yrs=(r.index[-1]-r.index[0]).days/365
        print(f"  뒤 기간 위험{risk}%: {eq.iloc[-1]:.2f}배 연 {(eq.iloc[-1]**(1/yrs)-1)*100:+.0f}% 최대낙폭 {((eq/eq.cummax())-1).min()*100:.0f}%")
    eq=(1+x/100).cumprod(); print(f"  10년 전체 위험1%: {eq.iloc[-1]:.2f}배 최대낙폭 {((eq/eq.cummax())-1).min()*100:.0f}%")
