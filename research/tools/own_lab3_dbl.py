# -*- coding: utf-8 -*-
"""
L16 개장 급락 뒤 쌍바닥 (사용자 9/29·10/9 판단을 규칙으로, 2026-10-09 결과 보기 전에 고정)
  · 롱: 10:45 ET 까지 그날 저가가 시가 대비 −2.5% 이하(급락). 첫 저점(L1) 뒤 L1 대비 +1.0% 이상 반등(넥라인 N = 그 반등 고점).
    그 뒤 두 번째 저점 L2 가 L1 의 −0.5% ~ +1.0% 범위(L1 을 0.5% 넘게 깨지 않음)이고 L1 과 15분 이상 떨어짐.
    L2 이후 첫 5분봉 양봉이 L2 봉 고가 위로 마감하면 진입. 손절 = L2 −0.2% (1~2.5% 로 자름). 숏(쌍봉)은 대칭.
  · 신호 봉 10:00~14:25 ET, 하루 첫 신호 하나. 청산 X3·X5. 비용 0.08%.
"""
import numpy as np, pandas as pd
from datetime import date
import own_lab as OL

def sig(x):
    b=x["b"]; o0=x["o"][0]
    for s in (1,-1):
        pass
    best=None
    for s in (1,-1):
        L1=None; i1=None; N=None; L2=None; i2=None
        for i in range(len(b["m"])):
            lo=b["l"][i] if s>0 else b["h"][i]; hi=b["h"][i] if s>0 else b["l"][i]
            if L1 is None:
                if b["m"][i]<=75 and s*(o0-lo)/o0>=0.025:
                    L1=lo;i1=i
                continue
            if N is None:
                if s*(lo-L1)<0: L1=lo;i1=i; continue
                if s*(hi-L1)/L1>=0.01: N=hi
                continue
            if L2 is None:
                if s*(hi-N)>0: N=hi
                if s*(L1-lo)/L1>0.005:   # L1 을 0.5% 넘게 깸 → 다시 시작
                    L1=lo;i1=i;N=None;continue
                if s*(lo-L1)/L1<=0.01 and b["m"][i]-b["m"][i1]>=15:
                    L2=lo;i2=i
                continue
            if s*(L1-lo)/L1>0.005: break
            if s*(lo-L2)<0: L2=lo;i2=i;continue
            if OL.T0<=b["m"][i]<=OL.T1 and s*(b["c"][i]-b["o"][i])>0 and s*(b["c"][i]-(b["h"][i2] if s>0 else b["l"][i2]))>0:
                sd=OL.clip_sd(s*(b["c"][i]-L2*(1-s*0.002))/b["c"][i])
                if best is None or i<best[0]: best=(i,s,sd)
                break
            if b["m"][i]>OL.T1: break
    return best
days=OL.load(); rows=[]
for x in days:
    sg=sig(x)
    if not sg: continue
    for ex,(tp,h) in OL.EXITS.items():
        t=OL.trade(x,*sg,tp,h)
        if t: t["ex"]=ex; rows.append(t)
T=pd.DataFrame(rows)
for ex,g in T.groupby("ex"):
    for nm,y in [("앞",g[g.d<=OL.A_END]),("뒤",g[(g.d>OL.A_END)&(g.d<=OL.B_END)]),("9/1~",g[g.d>date(2026,8,31)])]:
        print(ex,nm,len(y),f"{(y.R>0).mean():.0%}" if len(y) else "",round(y.R.mean(),2) if len(y) else "",round(y.R.sum(),1))
    print(ex,"롱/숏",g.groupby("side").R.agg(["count","mean"]).round(2).to_dict())
print(T[T.ex=="X3"].tail(6)[["d","side","m_in","R"]])
