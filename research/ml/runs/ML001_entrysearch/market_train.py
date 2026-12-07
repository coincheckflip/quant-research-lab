# -*- coding: utf-8 -*-
"""Paired ML entry search trained for next-minute market fills at the user's 0.08% cost."""
import csv, math, random, statistics
from datetime import date, timedelta
from pathlib import Path
import numpy as np
import search as S

OUT=Path(__file__).resolve().parent
def write(name,rows):
    if not rows:return
    cols=[]
    for r in rows:
        for k in r:
            if k not in cols: cols.append(k)
    with (OUT/name).open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)

def pred(name,model,X): return S.model_predict(name,model,X)

def main():
    sdays,sd=S.load("SOXX"); xdays,xd=S.load("SOXL")
    common=sorted(d for d in set(sd)&set(xd) if S.START<=d<=S.HOLD_END)
    events,base,dropped=S.build_events(sdays,xdays,common)
    mexec={}; lexec={}; leopt={}; m12={}; labels=[]
    for e in events:
        b1=xdays[e["date"]]
        mt=S.execute(e,b1,"market",S.COST_LIMIT)
        mexec[id(e)]=mt; lexec[id(e)]=S.execute(e,b1,"limit",S.COST_LIMIT,True); leopt[id(e)]=S.execute(e,b1,"limit",S.COST_LIMIT,False)
        m12[id(e)]=S.execute(e,b1,"market",S.COST_MARKET)
        e["label_market"]=mt["R"] if mt is not None else 0.0
    train=[e for e in events if e["date"]<=S.TRAIN_END]; dev=[e for e in events if S.TRAIN_END<e["date"]<=S.DEV_END]; hold=[e for e in events if S.DEV_END<e["date"]<=S.HOLD_END]
    Xtr=np.array([e["f"] for e in train]); ytr=np.array([e["label_market"] for e in train]); Xdev=np.array([e["f"] for e in dev]); Xhold=np.array([e["f"] for e in hold])
    models={"ridge":S.fit_ridge(Xtr,ytr),"logistic_ev":S.fit_logistic_ev(Xtr,ytr),"tree_d2":S.fit_tree(Xtr,ytr)}
    rows=[];cuts=[];controls=[]
    for p,lo,hi in (("dev",S.TRAIN_END+timedelta(days=1),S.DEV_END),("hold",S.DEV_END+timedelta(days=1),S.HOLD_END)):
        bs=[e for e in base if lo<=e["date"]<=hi]
        tr,_=S.portfolio(bs,mexec); rows.append({"period":p,"model":"baseline_2","style":"market_008","threshold_pct":"","threshold_R":"",**S.stats(tr)})
        tr,_=S.portfolio(bs,lexec); rows.append({"period":p,"model":"baseline_2","style":"limit_008_conservative","threshold_pct":"","threshold_R":"",**S.stats(tr)})
    for name,model in models.items():
        pd=pred(name,model,Xdev); choices=[]
        for q in (.5,.6,.7,.8,.9):
            cut=float(np.quantile(pd,q)); sel=[e for e,v in zip(dev,pd) if v>=cut];tr,st=S.portfolio(sel,mexec);met=S.stats(tr)
            row={"model":name,"quantile":q,"cutoff_R":cut,"selected_events":len(sel),**met,**st};cuts.append(row)
            choices.append((met["sum_R"] if met["n"]>=20 else -1e9,q,cut,sel))
        _,q,cut,sel=max(choices,key=lambda z:z[0]); ph=pred(name,model,Xhold); hs=[e for e,v in zip(hold,ph) if v>=cut]
        hb=[e for e in base if S.DEV_END<e["date"]<=S.HOLD_END];hbids={id(e) for e in hb}; add=[e for e in hs if id(e) not in hbids]
        for style,em in (("market_008",mexec),("market_012",m12),("limit_008_conservative",lexec),("limit_008_optimistic_fillbar",leopt)):
            tr,st=S.portfolio(hs,em); rows.append({"period":"hold","model":name,"style":style,"threshold_pct":q,"threshold_R":cut,**S.stats(tr),**st})
        mix,btr,atr,rejected=S.portfolio_mix(hb,add,mexec)
        rows.append({"period":"hold","model":name,"style":"market_008_incremental","threshold_pct":q,"threshold_R":cut,"baseline_trades":len(btr),"baseline_sum_R":S.stats(btr)["sum_R"],"incremental_trades":len(atr),"incremental_sum_R":S.stats(atr)["sum_R"],"incremental_mean_R":S.stats(atr)["mean_R"],"incremental_win":S.stats(atr)["win"],"combined_trades":len(mix),"combined_sum_R":S.stats(mix)["sum_R"],"combined_win":S.stats(mix)["win"],"combined_maxdd_R":S.stats(mix)["maxdd_R"],"overlap_rejections":rejected})
        fullsel=[e for e,v in zip(dev,pd) if v>=cut]+hs;fullbase=[e for e in base if S.TRAIN_END<e["date"]<=S.HOLD_END]
        ftr,_=S.portfolio(fullsel,mexec);rows.append({"period":"D_full","model":name,"style":"market_008","threshold_pct":q,"threshold_R":cut,**S.stats(ftr)})
        _,fb,fa,fr=S.portfolio_mix(fullbase,[e for e in fullsel if id(e) not in {id(b) for b in fullbase}],mexec)
        rows.append({"period":"D_full","model":name,"style":"market_008_incremental","threshold_pct":q,"threshold_R":cut,"baseline_trades":len(fb),"baseline_sum_R":S.stats(fb)["sum_R"],"incremental_trades":len(fa),"incremental_sum_R":S.stats(fa)["sum_R"],"incremental_mean_R":S.stats(fa)["mean_R"],"incremental_win":S.stats(fa)["win"],"combined_trades":len(fb)+len(fa),"combined_sum_R":S.stats(fb+fa)["sum_R"],"combined_win":S.stats(fb+fa)["win"],"combined_maxdd_R":S.stats(S.portfolio_mix(fullbase,[e for e in fullsel if id(e) not in {id(b) for b in fullbase}],mexec)[0])["maxdd_R"],"overlap_rejections":fr})
        rng=random.Random(20317); pool=[e for e in hold if id(e) not in hbids]; vals=[]; exact=[]
        for _ in range(200):
            rand=rng.sample(pool,min(len(pool),math.ceil(max(1,len(add))*1.15)));_,_,ra,_=S.portfolio_mix(hb,rand,mexec);vals.append(S.stats(ra)["sum_R"])
            if len(ra)>=len(atr): exact.append(S.stats(ra[:len(atr)])["sum_R"])
        controls.append({"model":name,"period":"hold","target_incremental_trades":len(atr),"candidate_events_selected":len(add),"random_replications":len(vals),"matched_trade_count_replications":len(exact),"random_median_sum_R":statistics.median(vals),"random_p95_sum_R":sorted(vals)[int(.95*(len(vals)-1))],"random_plus1_p":(1+sum(v>=S.stats(atr)["sum_R"] for v in vals))/(1+len(vals)),"exact_count_median_sum_R":statistics.median(exact) if exact else None,"exact_count_p95_sum_R":sorted(exact)[int(.95*(len(exact)-1))] if exact else None,"exact_count_plus1_p":(1+sum(v>=S.stats(atr)["sum_R"] for v in exact))/(1+len(exact)) if exact else None})
    write("market_train_metrics.csv",rows);write("market_train_thresholds.csv",cuts);write("market_train_random_controls.csv",controls)
    print("MARKET TRAIN RESULTS")
    for r in rows:
        if (r.get("period"),r.get("style")) in (("hold","market_008"),("hold","market_008_incremental"),("D_full","market_008"),("D_full","market_008_incremental")):print(r)
    print("CONTROLS",controls)

if __name__=="__main__":main()
