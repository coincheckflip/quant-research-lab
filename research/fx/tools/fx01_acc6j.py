import sys,os
sys.path.insert(0,"research/fx/tools")
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import fx01_fut as F
import numpy as np, pandas as pd
X=F.X
for nm,x in (("원문",X),("V3",X[X.v3])):
    r,rk=F.sim(x,1,5)
    x=x.loc[r.index]; 
    for start in (30000,50000,100000):
        for a0 in ("2021-07-01",):
            m=r.index>=a0; eq=start; pk=eq; mdd=0
            for d,R in r[m].items():
                risk=rk[d]; n=max(1,int(eq*0.01//risk)); eq+=R*risk*n; pk=max(pk,eq); mdd=min(mdd,eq/pk-1)
            print(f"{nm} 6J 슬립1틱+$5 정수계약 위험1% 시작 ${start:,} (2021-07~): 끝 ${eq:,.0f} ({eq/start:.2f}배) 최대낙폭 {mdd:.0%}")
