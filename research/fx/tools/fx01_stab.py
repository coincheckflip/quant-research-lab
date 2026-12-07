# FX-01 안정성·복리 (m087) — 규칙·비용 불변(진단). R 은 PREREG 비용(1.0/0.3/0.3핍). 6J 계약 단위 계좌는 fx01_fut 의 시나리오(슬립1틱·$5) R 사용.
import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE); sys.path.insert(0,HERE)
import pandas as pd, numpy as np
X=pd.read_pickle(os.path.join(FX,"fx01_comp.pkl"))
e=X.e0+X.s*0.003; risk=(e-X.st).abs()
X["R"]=(X.s*(X.ex-e)-0.010-np.where(X.stp,0.003,0))/risk
for nm,x in (("원문",X),("V3",X[X.v3])):
    print(f"== {nm}")
    print("요일별(월=0):",{int(k):(int(v['count']),round(v['mean'],3)) for k,v in x.R.groupby(x.index.dayofweek).agg(['count','mean']).iterrows()})
    hy=x.R.groupby([x.index.year,(x.index.month-1)//6]).agg(['count','mean'])
    print("반기별 평균R:"," ".join(f"{a}H{b+1}:{r['mean']:+.2f}" for (a,b),r in hy.iterrows()))
    print("양수 반기:",(hy['mean']>0).sum(),"/",len(hy))
    print("롱/숏:",{s:(int((x.s==s).sum()),round(float(x.R[x.s==s].mean()),3)) for s in (1,-1)})
    print("연간 매매 수(평균):",round(len(x)/10.75,0),"손절로 끝난 비율",round(float(x.stp.mean()),2),"승률",round(float((x.R>0).mean()),2))
    # 최대 연패/낙폭(R 합)
    cum=x.R.cumsum(); print("R 누적 최대낙폭(R):",round(float((cum-cum.cummax()).min()),1),"합계",round(float(x.R.sum()),1))
# 6J 정수 계약 계좌

