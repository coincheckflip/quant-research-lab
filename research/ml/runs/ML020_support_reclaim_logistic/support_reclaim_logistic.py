# -*- coding: utf-8 -*-
"""SOXX local-support retest/reclaim candidates with a frozen logistic filter."""
import csv, math, random, statistics, sys
from collections import defaultdict
from datetime import date
from pathlib import Path
import numpy as np

RUN=Path(__file__).resolve().parent; ROOT=RUN.parents[3]
ML001=ROOT/"research"/"ml"/"runs"/"ML001_entrysearch"
ML003=ROOT/"research"/"ml"/"runs"/"ML003_bigmove_model"
sys.path.insert(0,str(ML001));sys.path.insert(0,str(ML003))
import search as S
import study as P

START,TRAIN_END=date(2024,10,3),date(2025,9,30)
DEV_END,VAL_END,HOLD_END,NEW_END=date(2026,2,27),date(2026,6,30),date(2026,9,22),date(2026,10,16)
WINDOW,TOL,GAP,BOUNCE,MAX_AGE,CONFIRM=12,.004,1,.005,6,.010
HORIZON,ALPHA,N_RANDOM,N_BOOT,SEED=150,10.,500,10000,20020


def period(d):
    if d<=TRAIN_END:return "train"
    if d<=DEV_END:return "development"
    if d<=VAL_END:return "validation"
    if d<=HOLD_END:return "holdout"
    return "exposed_new_dates_diagnostic"


def write_csv(name,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (RUN/name).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)


def build_support_events(sdays,common):
    bars={d:S.M.rth_5m(sdays[d],d) for d in common};out=[];last_day=None;last_m=None
    for di,d in enumerate(common):
        s5=bars[d];vwap=S.M.vwap_series(s5)
        for i in range(WINDOW,len(s5)):
            m=s5[i]["m"]+5
            if not 30<=m<=300:continue
            window=s5[i-WINDOW:i];support=min(b["l"] for b in window)
            raw=[j for j,b in enumerate(window) if b["l"]<=support*(1+TOL)]
            touches=[]
            for j in raw:
                if not touches or j-touches[-1]>=GAP:touches.append(j)
            if len(touches)<3:continue
            age=len(window)-1-touches[-1]
            if age>MAX_AGE:continue
            if any(max(b["h"] for b in window[a:bidx+1])/support-1<BOUNCE
                   for a,bidx in zip(touches[:-1],touches[1:])):continue
            bar=s5[i]
            if bar["c"]<=bar["o"] or bar["c"]<support*(1+CONFIRM):continue
            prior=[x for x in common[:di] if len(bars[x])>i][-20:]
            if len(prior)<20:continue
            refvol=statistics.mean(bars[x][i]["v"] for x in prior)
            vol_mult=bar["v"]/refvol if refvol>0 else 0.
            if d==last_day and m-last_m<HORIZON:continue
            tr30=bar["c"]/s5[i-6]["c"]-1 if i>=6 and s5[i-6]["c"] else 0.
            rng=max(bar["h"]-bar["l"],1e-12)
            body=(bar["c"]-bar["o"])/rng
            feats=[float(len(touches)),float(age),bar["c"]/support-1,tr30,
                   bar["c"]/vwap[i]-1 if vwap[i] else 0.,math.log(max(vol_mult,1e-9)),body]
            out.append({"date":d,"m":m,"side":1,"uid":f"{d.isoformat()}_{m}","f":feats,
                        "period":period(d),"touches":len(touches),"age":age,"support":support,
                        "reclaim":bar["c"]/support-1,"vol_mult":vol_mult})
            last_day,last_m=d,m
    return out


def fit_logistic(X,y):
    X,med=S.medfill(np.asarray(X,float));y=np.asarray(y,float)
    mu,sd=X.mean(0),X.std(0);sd[sd<1e-9]=1.
    A=np.column_stack([np.ones(len(X)),(X-mu)/sd]);prior=float(np.clip(y.mean(),1e-5,1-1e-5))
    beta=np.zeros(A.shape[1]);beta[0]=math.log(prior/(1-prior));pen=np.eye(A.shape[1])*ALPHA;pen[0,0]=0.
    for _ in range(60):
        p=1/(1+np.exp(-np.clip(A@beta,-30,30)));w=np.maximum(p*(1-p),1e-6)
        grad=A.T@(p-y)+pen@beta;hess=(A.T*w)@A+pen+np.eye(A.shape[1])*1e-8
        step=np.linalg.solve(hess,grad);beta-=step
        if np.linalg.norm(step)<1e-7:break
    return med,mu,sd,beta


def predict(model,X):
    med,mu,sd,beta=model;X,_=S.medfill(np.asarray(X,float),med)
    A=np.column_stack([np.ones(len(X)),(X-mu)/sd]);return 1/(1+np.exp(-np.clip(A@beta,-30,30)))


def stats(trades):
    if not trades:return {"n":0,"mean_R":0.,"sum_R":0.,"maxdd_R":0.}
    rs=[t["R"] for t in trades];eq=peak=0.;dd=0.
    for r in rs:eq+=r;peak=max(peak,eq);dd=min(dd,eq-peak)
    return {"n":len(rs),"mean_R":statistics.mean(rs),"sum_R":sum(rs),"maxdd_R":dd}


def controls(base,pool,actual,execmap):
    counts=defaultdict(int);baseids={id(e) for e in base}
    for e in actual:counts[e["m"]//30]+=1
    opts=defaultdict(list)
    for e in pool:
        if id(e) not in baseids and execmap.get(id(e)) is not None:opts[e["m"]//30].append(e)
    btr,_=S.portfolio(base,execmap);bsum=sum(t["R"] for t in btr);rng=random.Random(SEED);rows=[]
    for rep in range(N_RANDOM):
        sample=[]
        for g,n in counts.items():
            if opts[g]:sample.extend(rng.sample(opts[g],min(n,len(opts[g]))))
        mixed,_,added,rejected=S.portfolio_mix(base,sample,execmap)
        rows.append({"rep":rep,"random_added_n":len(added),"random_added_sum_R":sum(t["R"] for t in added),
                     "random_delta_vs_2_R":sum(t["R"] for t in mixed)-bsum,"overlap_rejections":rejected})
    return rows


def bootstrap(base,combined,days):
    x=defaultdict(float);y=defaultdict(float)
    for t in combined:x[t["date"]]+=t["R"]
    for t in base:y[t["date"]]+=t["R"]
    ds=[x[d]-y[d] for d in days];n=len(ds);block=min(5,n);rng=random.Random(SEED+1);vals=[]
    for _ in range(N_BOOT):
        a=[]
        while len(a)<n:
            st=rng.randrange(n);a.extend(ds[(st+k)%n] for k in range(block))
        vals.append(sum(a[:n]))
    vals.sort();return {"delta_q025_R":vals[int(.025*(N_BOOT-1))],"delta_q975_R":vals[int(.975*(N_BOOT-1))],
                       "positive_share":sum(v>0 for v in vals)/N_BOOT}


def main():
    sdays,_=S.load("SOXX");xdays,_=S.load("SOXL")
    common=sorted(d for d in set(sdays)&set(xdays) if START<=d<=NEW_END)
    events=build_support_events(sdays,common);_,baseall,dropped=S.build_events(sdays,xdays,common)
    for e in baseall:e["period"]=period(e["date"])
    execmap={id(e):P.execute_big(e,xdays[e["date"]]) for e in events+baseall}
    train=[e for e in events if e["date"]<=TRAIN_END]
    y=np.asarray([int(execmap[id(e)] is not None and execmap[id(e)]["why"]=="target") for e in train],float)
    yr=np.asarray([execmap[id(e)]["R"] if execmap[id(e)] else 0. for e in train],float)
    model=fit_logistic([e["f"] for e in train],y)
    mean1=float(yr[y==1].mean()) if np.any(y==1) else 0.;mean0=float(yr[y==0].mean()) if np.any(y==0) else 0.
    cutoff=-mean0/(mean1-mean0) if mean1!=mean0 else 1.
    if train:
        ps=predict(model,[e["f"] for e in train]);
        for e,p in zip(train,ps):e["prob"]=float(p)
    rest=[e for e in events if e["date"]>TRAIN_END]
    if rest:
        for e,p in zip(rest,predict(model,[e["f"] for e in rest])):e["prob"]=float(p)
    bounds={"development":(TRAIN_END,DEV_END),"validation":(DEV_END,VAL_END),"holdout":(VAL_END,HOLD_END),
            "exposed_new_dates_diagnostic":(HOLD_END,NEW_END)}
    metrics=[];controlrows=[];boots=[];details=[];scores=[]
    for e in events:
        t=execmap[id(e)];scores.append({"date":e["date"],"minute_et":e["m"],"period":e["period"],"side":1,
            "touch_count":e["touches"],"bars_after_touch":e["age"],"reclaim_pct":e["reclaim"]*100,
            "volume_multiple":e["vol_mult"],"prob_target_first":e.get("prob",None),
            "target_first":int(t is not None and t["why"]=="target"),"realized_R":t["R"] if t else "",
            "exit_reason":t["why"] if t else "no_fill"})
    for name,(lo,hi) in bounds.items():
        pool=[e for e in events if lo<e["date"]<=hi];base=[e for e in baseall if lo<e["date"]<=hi]
        selected=[e for e in pool if e.get("prob",-1)>cutoff]
        for policy,candidates in (("support_reclaim",pool),("logistic_filter",selected)):
            mixed,bmix,added,rejected=S.portfolio_mix(base,[e for e in candidates if id(e) not in {id(x) for x in base}],execmap)
            standalone,_=S.portfolio(candidates,execmap);btr,_=S.portfolio(base,execmap)
            ast=stats(added);mst=stats(mixed);sst=stats(standalone)
            metrics.append({"period":name,"policy":policy,"events":len(pool),"selected":len(candidates),
                "baseline_n":len(btr),"baseline_sum_R":sum(t["R"] for t in btr),"standalone_n":sst["n"],
                "standalone_sum_R":sst["sum_R"],"baseline_retained_n":len(bmix),"added_n":ast["n"],
                "added_mean_R":ast["mean_R"],"added_sum_R":ast["sum_R"],
                "added_target_n":sum(t["why"]=="target" for t in added),"added_stop_n":sum(t["why"]=="stop" for t in added),
                "added_time_n":sum(t["why"]=="time" for t in added),"combined_sum_R":mst["sum_R"],
                "combined_delta_vs_2_R":mst["sum_R"]-sum(t["R"] for t in btr),"combined_maxdd_R":mst["maxdd_R"],
                "overlap_rejections":rejected})
            for t in standalone:details.append({"period":name,"policy":policy,**t})
            if policy=="logistic_filter" and name in ("validation","holdout"):
                if name=="holdout":controlrows.extend({"period":name,**r} for r in controls(base,pool,added,execmap))
                days=[d for d in common if lo<d<=hi];boots.append({"period":name,**bootstrap(btr,mixed,days)})
    names=["touch_count","bars_after_touch","reclaim_pct","ret30_soxx","vwap_dist_soxx","log_volume_multiple","bull_body_ratio"]
    params=[{"parameter":"train_events","value":len(train)},{"parameter":"target_first_rate","value":float(y.mean()) if len(y) else 0.},
            {"parameter":"mean_R_target_first","value":mean1},{"parameter":"mean_R_other","value":mean0},
            {"parameter":"break_even_probability","value":cutoff},{"parameter":"alpha","value":ALPHA}]
    params.extend({"parameter":f"weight_{n}","value":float(w)} for n,w in zip(names,model[3][1:]))
    trainrows=[{"date":e["date"],"minute_et":e["m"],"touches":e["touches"],"age":e["age"],
                "target_first":int(execmap[id(e)] is not None and execmap[id(e)]["why"]=="target"),
                "net_R":execmap[id(e)]["R"] if execmap[id(e)] else 0.,"features":str(e["f"])} for e in train]
    write_csv("metrics.csv",metrics);write_csv("event_predictions.csv",scores);write_csv("trade_detail.csv",details)
    write_csv("matched_random_controls.csv",controlrows);write_csv("hold_block_bootstrap.csv",boots)
    write_csv("model_parameters.csv",params);write_csv("training_rows.csv",trainrows)
    print(f"sessions={len(common)}; events={len(events)}; train_events={len(train)}; target_rate={y.mean() if len(y) else 0:.4f}; class_mean_R={mean1:.4f}/{mean0:.4f}; cutoff={cutoff:.8f}; baseline_events={len(baseall)}; dropped={dropped}")
    for r in metrics:print("RESULT",r)
    if controlrows:
        ds=[r["random_delta_vs_2_R"] for r in controlrows];mr=next(r for r in metrics if r["period"]=="holdout" and r["policy"]=="logistic_filter")
        print(f"random_controls={len(ds)} median={statistics.median(ds):.4f} q95={np.quantile(ds,.95):.4f} share_ge_model={sum(x>=mr['combined_delta_vs_2_R'] for x in ds)/len(ds):.4f}")
    print("BOOTSTRAP",boots)


if __name__=="__main__":main()
