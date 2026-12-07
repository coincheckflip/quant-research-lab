# FX-01 대조 시험 (m086) — 같은 규칙(범위 3시간 고저 → 다음 시각부터 양쪽 스톱 → 손절 범위 반대편 → 브로커 18:00 청산)을 범위 시작 시각만 옮겨 돌린다.
# 목적: 엣지가 '03:00~06:00 브로커(뉴욕 20~23시, 아시아 시간)' 창에만 있는지, 아무 창에서나 나오는 일반 현상인지. 규칙 변경 아님(진단). 비용 PREREG 그대로.
# 창 시작 브로커 시각: 03:00(원문) 04:00 05:00 06:00 07:00 08:00 → 주문 시작 = 창 끝, 청산 18:00 고정. 숫자는 실행 전 고정.
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np
df=pd.read_pickle(os.path.join(FX,"u1.pkl")); SP=0.010; SL=0.003
days={d:g[["bm","o","h","l","c"]].to_numpy() for d,g in df.groupby("bd")}
def run(a0):
    out=[]
    for d,a in days.items():
        bm=a[:,0]; r=a[(bm>=a0)&(bm<a0+180)]; tr=a[(bm>=a0+180)&(bm<1080)]
        if len(r)<150 or len(tr)<(1080-a0-180)*0.8: continue
        hi,lo=r[:,2].max(),r[:,3].min(); H=hi-lo
        if H<=0: continue
        up=tr[:,2]>=hi; dn=tr[:,3]<=lo; hit=up|dn
        if not hit.any(): continue
        i=int(hit.argmax()); o=tr[i,1]
        s=(1 if abs(o-hi)<abs(o-lo) else -1) if (up[i] and dn[i]) else (1 if up[i] else -1)
        e=(max(hi,o) if s>0 else min(lo,o))+s*SL; st=lo if s>0 else hi; risk=abs(e-st)
        if risk<=0: continue
        if (tr[i,3]<=st if s>0 else tr[i,2]>=st): out.append((pd.Timestamp(d),(-risk-SP-SL)/risk)); continue
        rest=tr[i+1:]; stp=(rest[:,3]<=st) if s>0 else (rest[:,2]>=st)
        if stp.any():
            j=int(stp.argmax()); fill=min(st,rest[j,1]) if s>0 else max(st,rest[j,1]); out.append((pd.Timestamp(d),(s*(fill-e)-SP-SL)/risk))
        else: out.append((pd.Timestamp(d),(s*(tr[-1,4]-e)-SP)/risk))
    return pd.Series(dict(out))
print("창 시작(브로커)  | 앞 2016~21.6 | 뒤 21.7~26.9")
for a0 in (180,240,300,360,420,480):
    x=run(a0); o=[]
    for a,b in (("2016-01-01","2021-07-01"),("2021-07-01","2026-09-23")):
        y=x[(x.index>=a)&(x.index<b)]; se=y.std()/np.sqrt(len(y)); o.append(f"{len(y)}회 {y.mean():+.3f}R (표준오차 {se:.3f})")
    print(f"{a0//60:02d}:{a0%60:02d} | {o[0]} | {o[1]}")
