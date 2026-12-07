import pandas as pd, numpy as np
from nq1 import period
SPL={'XLK':('2025-12-05',2),'SMH':('2023-05-05',2),'SOXX':('2024-03-07',3)}
O={};C={}
for s in ['QQQ','SPY','IWM','XLK','SMH','SOXX']:
    df=pd.read_pickle(f'data/{s}.pkl'); r=df[(df.tmin>=570)&(df.tmin<960)]
    g=r.groupby('date'); o=g.open.first(); c=g.close.last()
    if s in SPL:
        dt,k=SPL[s]; m=pd.to_datetime(o.index)<pd.Timestamp(dt); o[m]/=k; c[m]/=k
    O[s]=o; C[s]=c
O=pd.DataFrame(O); C=pd.DataFrame(C)
O.index=pd.to_datetime(O.index); C.index=pd.to_datetime(C.index)
r20=C/C.shift(20)-1
rows=[]
dates=C.index
for i in range(20,len(dates)-5):
    d=dates[i]; x=r20.iloc[i].dropna()
    if len(x)<6: continue
    top=x.idxmax(); bot=x.idxmin()
    lo=C[top].iloc[i+5]/O[top].iloc[i+1]-1; sh=C[bot].iloc[i+5]/O[bot].iloc[i+1]-1
    rows.append(dict(date=d,top=top,bot=bot,long=lo*100,short=-sh*100,gross=(lo-sh)*100,phase=i%5))
t=pd.DataFrame(rows); t['P']=t.date.dt.date.map(period); t['yr']=t.date.dt.year
COST=0.20; FUNDC=14*0.03  # 보수적: 롱 다리만 펀딩 냄(5거래일 ≈ 14번)
t['net']=t.gross-COST; t['net_cons']=t.gross-COST-FUNDC
print('건수',len(t),' 비용 전 쌍 +%.3f%%  롱 다리 %.3f  숏 다리 %.3f'%(t.gross.mean(),t.long.mean(),t.short.mean()))
print('비용 후(펀딩 상쇄) %.3f  비용 후(보수: 롱 펀딩만) %.3f'%(t.net.mean(),t.net_cons.mean()))
print(t.groupby('P')[['gross','net','net_cons']].mean().round(3))
print(t.groupby('yr').gross.mean().round(3).to_string())
print('최근 2026-06~', t[t.date>='2026-06-01'].gross.mean().round(3), len(t[t.date>='2026-06-01']))
print(pd.crosstab(t.top,t.bot))
# 겹치지 않는 5일 묶음(phase 0) 낙폭
p0=t[t.phase==0].copy(); eq=p0.net.cumsum(); dd=(eq-eq.cummax()).min()
print('겹치지 않는 묶음 %d번, 누적 비용 후 %.1f%%, 최대 낙폭 %.1f%%p, 최악 묶음 %.2f%%'%(len(p0),eq.iloc[-1],dd,p0.net.min()))
t.to_pickle('c7_trades.pkl')
