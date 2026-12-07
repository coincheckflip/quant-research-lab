# FX-01 국면 진단 (m088) — 규칙 불변. 날 d 의 신호 방향(롱/숏)별 평균R 을, 직전 60거래일 USDJPY 종가 수익률(그날 이전 값만) 부호·크기로 나눔.
# 문턱은 실행 전 고정: 60일 수익률 > +2% 상승 / < −2% 하락 / 그 사이 횡보. 정보용(필터 제안 아님).
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np
X=pd.read_pickle(os.path.join(FX,"fx01_comp.pkl"))
df=pd.read_pickle(os.path.join(FX,"u1.pkl"))
cl=df.groupby("bd").c.last(); cl.index=pd.to_datetime(cl.index)
ret60=(cl/cl.shift(60)-1).shift(1)          # 어제까지의 60거래일 수익률 (shift(1): 오늘 제외)
e=X.e0+X.s*0.003; risk=(e-X.st).abs()
X["R"]=(X.s*(X.ex-e)-0.010-np.where(X.stp,0.003,0))/risk
X["r60"]=ret60.reindex(X.index)
X["reg"]=np.where(X.r60>0.02,"상승",np.where(X.r60<-0.02,"하락","횡보"))
X["per"]=np.where(X.index<"2021-07-01","앞","뒤")
for nm,x in (("원문",X),("V3",X[X.v3])):
    print("==",nm)
    for per in ("앞","뒤"):
        for reg in ("상승","횡보","하락"):
            y=x[(x.per==per)&(x.reg==reg)]
            if len(y)==0: continue
            L=y[y.s>0].R; S=y[y.s<0].R
            print(f"{per} {reg}: {len(y)}회 {y.R.mean():+.3f}R | 롱 {len(L)}회 {L.mean():+.3f} 숏 {len(S)}회 {S.mean():+.3f}")
