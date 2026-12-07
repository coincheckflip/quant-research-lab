# FX-01 엔 선물(CME 6J) 근사 (m083) — 규칙 변경 없음. USDJPY 신호 그대로, 체결만 6J(1/USDJPY) 틱(0.0000005=$6.25, 계약 1250만엔)으로 반올림.
# 휴장(CT 16~17시 = ET 17~18시 = 브로커 00:00~01:00)과 주말은 신호 구간(브로커 03:00~18:00)과 안 겹침 → 영향 없음(확인: bm 180~1080 만 사용).
# 사전 고정 시나리오: 슬리피지 = 진입 스톱 체결 +k틱, 손절 스톱 체결 +k틱, 시장가 청산(18:00) +0.5틱(불리), 수수료·거래소 왕복 $5/계약.
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np
X=pd.read_pickle(os.path.join(FX,"fx01_comp.pkl")); TK=5e-7; N=12.5e6
def sim(x,k,comm):
    s6=-x.s.to_numpy()                      # 6J 방향: USDJPY 롱 = 6J 숏
    e6=1/x.e0.to_numpy(); st6=1/x.st.to_numpy(); ex6=1/x.ex.to_numpy()
    # 진입: 불리한 쪽 틱으로 반올림 + k틱 (6J 숏이면 낮은 가격이 불리, 롱이면 높은 가격)
    ent=np.where(s6<0,np.floor(e6/TK)*TK-k*TK,np.ceil(e6/TK)*TK+k*TK)
    stp=np.where(s6<0,np.ceil(st6/TK)*TK,np.floor(st6/TK)*TK)          # 손절 주문 레벨(반올림은 우리에게 불리하지 않게 안쪽)
    stopped=x.stp.to_numpy()
    exi=np.where(stopped,np.where(s6<0,np.ceil(ex6/TK)*TK+k*TK,np.floor(ex6/TK)*TK-k*TK),
                 np.where(s6<0,np.ceil(ex6/TK)*TK+0.5*TK,np.floor(ex6/TK)*TK-0.5*TK))
    pnl=s6*(exi-ent)*N-comm
    risk=np.abs(ent-stp)*N
    ok=risk>0
    return pd.Series(np.where(ok,pnl/np.where(ok,risk,1),np.nan),index=x.index).dropna(), pd.Series(risk,index=x.index)[ok]
for nm,x in (("원문",X),("V3",X[X.v3])):
    for k,comm in [(0,0),(0,5),(1,5),(1,7),(2,5)]:
        r,rk=sim(x,k,comm); o=[]
        for a,b in (("2016-01-01","2021-07-01"),("2021-07-01","2026-09-23")):
            y=r[(r.index>=a)&(r.index<b)]; o.append(f"{len(y)}회 {y.mean():+.3f}R")
        y=r[r.index>="2021-07-01"]
        print(f"{nm} 슬립{k}틱 수수료${comm} | 앞 {o[0]} | 뒤 {o[1]} | 평균 손절위험 ${rk.mean():.0f}/계약")
