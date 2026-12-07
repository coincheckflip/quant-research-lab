# -*- coding: utf-8 -*-
"""n_search_selftest.py — sim() 를 느린 단순 루프와 3000개 무작위 조합으로 비교(0 불일치여야 함). python3.13 research/tools/n_search_selftest.py"""
import sys; sys.path.insert(0, __file__.rsplit("/",1)[0])
import numpy as np, n_search as N
days=N.L0.load()
def naive(x,j,s,tp,sl,be,ts):
    m=x['m'];e=x['o'][j];stp=-sl;bem=False
    for k in range(j,len(m)):
        if m[k]>=385: px=s*(x['o'][k]/e-1);return px-N.COST
        if ts and m[k]>=ts and (k==j or m[k-1]<ts) and s*(x['o'][k]/e-1)<0: return s*(x['o'][k]/e-1)-N.COST
        h,l=x['h'][k],x['l'][k]
        adv=(1-l/e) if s>0 else (h/e-1); fav=(h/e-1) if s>0 else (1-l/e)
        cur_stop = 0 if bem else -sl
        if bem and adv>=0: return -N.COST
        if adv>=sl: return -sl-N.COST
        if fav>=tp: return tp-N.COST
        if be and fav>=0.005: bem=True
    return s*(x['c'][-1]/e-1)-N.COST
import random
random.seed(1);bad=0;tot=0
for _ in range(300):
    x=random.choice(days);T=random.choice(N.TIMES);s=random.choice([1,-1])
    j=int(np.searchsorted(x['m'],T))
    if j>=len(x['m']) or x['m'][j]-T>2: continue
    r=N.sim(x,j,s)
    for ci in random.sample(range(N.NC),10):
        tp,sl,be,ts=N.CB[ci]; n=naive(x,j,s,tp,sl,be,ts); tot+=1
        if abs(n-r[ci])>1e-9: bad+=1; 
        if abs(n-r[ci])>1e-9 and bad<6: print(x['d'],T,s,N.CB[ci],n,r[ci])
print(bad,tot)
