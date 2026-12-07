# 위치: SOXL_cloud/research/fx/tools — 실행: python research/fx/tools/fx01_load.py (repo 루트에서)
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np
df=pd.read_pickle(os.path.join(FX,"u1.pkl"))
SP=0.010; SL=0.003
days={}
for d,g in df.groupby("bd"):
    days[d]=g[["bm","o","h","l","c"]].to_numpy()
dl=sorted(days)
Hs={}
for d in dl:
    a=days[d]; r=a[(a[:,0]>=180)&(a[:,0]<360)]
    if len(r)>=150: Hs[d]=(r[:,2].max(),r[:,3].min())
hser=pd.Series({d:v[0]-v[1] for d,v in Hs.items()})
p80=hser.shift(1).rolling(20,min_periods=15).quantile(0.8)
def run(var):
    out=[]
    for d in dl:
        if d not in Hs: continue
        hi,lo=Hs[d]; H=hi-lo
        if H<=0: continue
        if var=="V3" and not (hser[d]<=p80.get(d,np.nan)): continue
        a=days[d]; tr=a[(a[:,0]>=360)&(a[:,0]<1080)]
        if len(tr)<300: continue
        pos=None
        for i,(m,o,h,l,c) in enumerate(tr):
            if pos is None:
                up,dn=h>=hi,l<=lo
                if not(up or dn): continue
                if up and dn:
                    s=1 if abs(o-hi)<abs(o-lo) else -1
                else: s=1 if up else -1
                e=max(hi,o) if s>0 else min(lo,o)
                e+= s*SL
                st=(lo if s>0 else hi) if var!="V1" else (hi+lo)/2
                risk=abs(e-st)
                if risk<=0: break
                be=False
                pos=(s,e,st,risk)
                # 같은 분 손절
                if (l<=st if s>0 else h>=st):
                    out.append((d,(-risk-SP-SL)/risk,risk)); pos="done"; break
                continue
            s,e,st,risk=pos
            if (l<=st if s>0 else h>=st):
                fill=min(st,o) if s>0 else max(st,o)
                out.append((d,(s*(fill-e)-SP-SL)/risk,risk)); pos="done"; break
            if var=="V2" and st!=e and (h>=e+risk if s>0 else l<=e-risk):
                pos=(s,e,e,risk)
        if pos is not None and pos!="done":
            s,e,st,risk=pos
            out.append((d,(s*(tr[-1,4]-e)-SP)/risk,risk))
    x=pd.DataFrame(out,columns=["d","R","risk"]); x["d"]=pd.to_datetime(x.d); return x.set_index("d")
def rep(name,x):
    print(f"[{name}]  평균 손절폭 {x.risk.mean()*100:.1f}핍")
    for a,b,n in [("2016-01-01","2021-07-01","앞 16~21.6"),("2021-07-01","2026-09-23","뒤 21.7~26.9"),("2026-09-23","2027-01-01","새 9/23~")]:
        y=x[(x.index>=a)&(x.index<b)].R
        if len(y)==0: continue
        L=M=0
        for v in y: L=L+1 if v<0 else 0; M=max(M,L)
        pf=y[y>0].sum()/-y[y<=0].sum()
        print(f"   {n}: {len(y)}회 승률 {(y>0).mean()*100:.0f}% 평균 {y.mean():+.3f}R PF {pf:.2f} 최대연패 {M}")
res={}
for v,n in [("base","원문"),("V1","V1 손절=범위중간"),("V2","V2 +1R 본전이동"),("V3","V3 넓은범위 제외")]:
    res[v]=run(v); rep(n,res[v])
pd.to_pickle(res,os.path.join(FX,"res.pkl"))
