# FX-01 비용 민감도 (m082) — 규칙 변경 없음. 원문·V3 의 거래 성분(진입 원가·손절·청산가·손절 여부)을 한 번 뽑고 비용만 바꿔 R 재계산.
# 비용 = 스프레드·수수료 SP + 진입 미끄러짐 SE + (손절로 끝났을 때) 손절 미끄러짐 SS (단위: 엔, 1핍=0.010). 기준 = SP 1.0핍 · SE 0.3 · SS 0.3.
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np
df=pd.read_pickle(os.path.join(FX,"u1.pkl"))
days={d:g[["bm","o","h","l","c"]].to_numpy() for d,g in df.groupby("bd")}
dl=sorted(days); Hs={}
for d in dl:
    a=days[d]; r=a[(a[:,0]>=180)&(a[:,0]<360)]
    if len(r)>=150: Hs[d]=(r[:,2].max(),r[:,3].min())
hser=pd.Series({d:v[0]-v[1] for d,v in Hs.items()})
p80=hser.shift(1).rolling(20,min_periods=15).quantile(0.8)
rows=[]
for d in dl:
    if d not in Hs: continue
    hi,lo=Hs[d]
    if hi-lo<=0: continue
    a=days[d]; tr=a[(a[:,0]>=360)&(a[:,0]<1080)]
    if len(tr)<300: continue
    for i,(m,o,h,l,c) in enumerate(tr):
        up,dn=h>=hi,l<=lo
        if not(up or dn): continue
        s=(1 if abs(o-hi)<abs(o-lo) else -1) if (up and dn) else (1 if up else -1)
        e0=max(hi,o) if s>0 else min(lo,o); st=lo if s>0 else hi
        if (l<=st if s>0 else h>=st): ex,stopped=st,True
        else:
            ex,stopped=tr[-1,4],False
            for (m2,o2,h2,l2,c2) in tr[i+1:]:
                if (l2<=st if s>0 else h2>=st):
                    ex=min(st,o2) if s>0 else max(st,o2); stopped=True; break
        rows.append((pd.Timestamp(d),s,e0,st,ex,stopped,hser[d]<=p80.get(d,np.nan)))
        break
X=pd.DataFrame(rows,columns=["d","s","e0","st","ex","stp","v3"]).set_index("d")
X.to_pickle(os.path.join(FX,"fx01_comp.pkl"))
def R(x,SP,SE,SS):
    e=x.e0+x.s*SE; risk=(e-x.st).abs()
    return (x.s*(x.ex-e)-SP-np.where(x.stp,SS,0))/risk
def rep(nm,x,SP,SE,SS):
    o=[]
    for a,b in (("2016-01-01","2021-07-01"),("2021-07-01","2026-09-23")):
        y=R(x[(x.index>=a)&(x.index<b)],SP,SE,SS); o.append(f"{len(y)}회 {y.mean():+.3f}R")
    return f"{nm} SP{SP/0.01:.1f} SE{SE/0.01:.1f} SS{SS/0.01:.1f}핍 | 앞 {o[0]} | 뒤 {o[1]}"
for nm,x in (("원문",X),("V3",X[X.v3])):
    for SP,SE,SS in [(1,.3,.3),(1.5,.3,.3),(2,.3,.3),(1,.8,.8),(1.5,.8,.8),(2,.8,.8),(2,1,1),(3,1,1),(0,0,0)]:
        print(rep(nm,x,SP*.01,SE*.01,SS*.01))
# 손익분기: 앞 기간 평균 R 이 +0.05R 아래가 되는 SP (SE=SS=0.3 고정)·(SP=1 고정, SE=SS 증가)
for nm,x in (("원문",X),("V3",X[X.v3])):
    for tag,f in (("SP",lambda v:(v*.01,.003,.003)),("SE=SS",lambda v:(.01,v*.01,v*.01))):
        out={}
        for per,(a,b) in {"앞":("2016-01-01","2021-07-01"),"뒤":("2021-07-01","2026-09-23")}.items():
            xs=x[(x.index>=a)&(x.index<b)]
            for t in (0.05,0.0):
                v=0.0
                while v<10 and R(xs,*f(v)).mean()>t: v+=0.05
                out[(per,t)]=round(v,2)
        print(nm,tag,"핍 — 평균R가 +0.05R 아래/0 아래가 되는 값:",out)
