# 위치: SOXL_cloud/research/fx/tools — 실행: python research/fx/tools/fx01_load.py (repo 루트에서)
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np
df=pd.read_pickle(os.path.join(FX,"u1.pkl")); SP=0.010; SL=0.003
days={d:g[["bm","o","h","l","c"]].to_numpy() for d,g in df.groupby("bd")}
rng=np.random.default_rng(7); avgs=[]
pre=[]
for d,a in days.items():
    r=a[(a[:,0]>=180)&(a[:,0]<360)]; tr=a[(a[:,0]>=360)&(a[:,0]<1080)]
    if len(r)<150 or len(tr)<300: continue
    pre.append((d,r[:,2].max()-r[:,3].min(),tr))
for k in range(40):
    out=[]
    for d,H,tr in pre:
        if H<=0: continue
        s=rng.choice([1,-1]); i=rng.integers(0,len(tr)//2); e=tr[i,1]+s*SL; st=e-s*H; res=None
        for m,o,h,l,c in tr[i:]:
            if (l<=st if s>0 else h>=st): res=(s*((min(st,o) if s>0 else max(st,o))-e)-SP-SL)/H; break
        if res is None: res=(s*(tr[-1,4]-e)-SP)/H
        out.append(res)
    avgs.append(np.mean(out))
avgs=np.array(avgs); print("무작위 방향·시각 40회: 평균R 분포 평균 %+.3f, 95%% 선 %+.3f, 최대 %+.3f"%(avgs.mean(),np.percentile(avgs,95),avgs.max()))
