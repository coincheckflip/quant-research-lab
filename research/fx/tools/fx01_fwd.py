# FX-01 전진 시험 기록 (m084) — 2026-09-23 이후 날짜만. 규칙·비용은 PREREG(SP1.0/SE0.3/SS0.3핍) 그대로. 새 달 데이터를 research/fx/data 에 넣고 fx01_load.py → fx01_cost.py 뒤 실행.
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np
X=pd.read_pickle(os.path.join(FX,"fx01_comp.pkl"))
e=X.e0+X.s*0.003; risk=(e-X.st).abs()
X["R"]=(X.s*(X.ex-e)-0.010-np.where(X.stp,0.003,0))/risk; X["risk_pip"]=risk*100
N=X[X.index>="2026-09-23"]
print("날짜 방향 진입 손절 청산 손절여부 R V3통과")
for d,r in N.iterrows(): print(d.date(),"롱" if r.s>0 else "숏",f"{r.e0:.3f} {r.st:.3f} {r.ex:.3f}","손절" if r.stp else "18시청산",f"{r.R:+.2f}R", "예" if r.v3 else "쉼(넓은범위)")
for nm,x in (("원문",N),("V3",N[N.v3])):
    print(f"{nm}: {len(x)}회 합계 {x.R.sum():+.2f}R 평균 {x.R.mean():+.3f}R 승률 {(x.R>0).mean():.0%}")
print("마지막 데이터 날짜:",X.index.max().date())
