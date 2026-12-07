# -*- coding: utf-8 -*-
"""Frozen SOXX trend-alignment ablation for support-reclaim entries."""
import csv,random,statistics,sys
from collections import defaultdict
from datetime import date
from pathlib import Path
import numpy as np

RUN=Path(__file__).resolve().parent;ROOT=RUN.parents[3]
ML001=ROOT/"research"/"ml"/"runs"/"ML001_entrysearch"
ML003=ROOT/"research"/"ml"/"runs"/"ML003_bigmove_model"
ML020=ROOT/"research"/"ml"/"runs"/"ML020_support_reclaim_logistic"
sys.path[:0]=[str(ML001),str(ML003),str(ML020)]
import search as S
import study as P
from support_reclaim_logistic import build_support_events

START=date(2024,10,3);DEV0=date(2025,9,30);DEV1=date(2026,2,27)
VAL1=date(2026,6,30);HOLD1=date(2026,9,22);NEW1=date(2026,10,16)
REPS,SEED,BOOT=500,24024,10000

def write(name,rows):
    if not rows:return
    with (RUN/name).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),extrasaction="ignore")
        w.writeheader();w.writerows(rows)

def stats(ts):
    if not ts:return {"n":0,"mean_R":0.,"sum_R":0.,"maxdd_R":0.}
    rs=[t["R"] for t in ts];eq=peak=0.;dd=0.
    for r in rs:eq+=r;peak=max(peak,eq);dd=min(dd,eq-peak)
    return {"n":len(rs),"mean_R":statistics.mean(rs),"sum_R":sum(rs),"maxdd_R":dd}

def bootstrap(base,mix,days):
    a=defaultdict(float);b=defaultdict(float)
    for t in mix:a[t["date"]]+=t["R"]
    for t in base:b[t["date"]]+=t["R"]
    ds=[a[d]-b[d] for d in days];n=len(ds);block=min(5,n);rng=random.Random(SEED+1);vals=[]
    for _ in range(BOOT):
        x=[]
        while len(x)<n:
            st=rng.randrange(n);x.extend(ds[(st+j)%n] for j in range(block))
        vals.append(sum(x[:n]))
    vals.sort()
    return {"delta_q025_R":vals[int(.025*(BOOT-1))],"delta_q975_R":vals[int(.975*(BOOT-1))],
            "positive_share":sum(x>0 for x in vals)/BOOT}

def main():
    sd,_=S.load("SOXX");xd,_=S.load("SOXL")
    common=sorted(d for d in set(sd)&set(xd) if START<=d<=NEW1)
    support=build_support_events(sd,common)
    candidates,baseall,dropped=S.build_events(sd,xd,common)
    selected=[e for e in support if e["f"][4]>0 and e["f"][3]>0]
    execmap={id(e):P.execute_big(e,xd[e["date"]]) for e in candidates+baseall+selected}
    bounds={"development":(DEV0,DEV1),"validation":(DEV1,VAL1),"holdout":(VAL1,HOLD1),
            "exposed_new_dates_diagnostic":(HOLD1,NEW1)}
    metrics=[];boots=[];details=[];controls=[]
    for name,(lo,hi) in bounds.items():
        rule=[e for e in selected if lo<e["date"]<=hi]
        base=[e for e in baseall if lo<e["date"]<=hi]
        mix,btr,added,rejected=S.portfolio_mix(base,rule,execmap)
        bonly,_=S.portfolio(base,execmap);r_only,_=S.portfolio(rule,execmap)
        bs,as_,cs=stats(bonly),stats(added),stats(mix)
        metrics.append({"period":name,"selected_events":len(rule),"baseline_n":bs["n"],"baseline_sum_R":bs["sum_R"],
            "selected_standalone_n":len(r_only),"selected_standalone_sum_R":sum(t["R"] for t in r_only),
            "baseline_retained_n":len(btr),"added_n":as_["n"],"added_mean_R":as_["mean_R"],"added_sum_R":as_["sum_R"],
            "combined_sum_R":cs["sum_R"],"combined_delta_vs_2_R":cs["sum_R"]-bs["sum_R"],
            "combined_maxdd_R":cs["maxdd_R"],"overlap_rejections":rejected})
        for t in added:details.append({"period":name,"strategy":"trend_aligned_support","filtered_events":len(rule),**t})
        if name in ("validation","holdout"):
            boots.append({"period":name,**bootstrap(bonly,mix,[d for d in common if lo<d<=hi])})
        if name=="holdout":
            bygroup=defaultdict(int)
            for t in added:bygroup[(t["side"],t["m"]//30)]+=1
            baseids={id(e) for e in base};pool=defaultdict(list)
            for e in candidates:
                if lo<e["date"]<=hi and id(e) not in baseids and execmap.get(id(e)) is not None:
                    pool[(e["side"],e["m"]//30)].append(e)
            rng=random.Random(SEED);bsum=bs["sum_R"]
            for rep in range(REPS):
                sample=[]
                for g,n in bygroup.items():
                    if pool[g]:sample.extend(rng.sample(pool[g],min(n,len(pool[g]))))
                rmix,_,radd,rej=S.portfolio_mix(base,sample,execmap)
                controls.append({"period":name,"rep":rep,"random_added_n":len(radd),
                    "random_added_sum_R":sum(t["R"] for t in radd),"random_delta_vs_2_R":sum(t["R"] for t in rmix)-bsum,
                    "overlap_rejections":rej})
    write("metrics.csv",metrics);write("trade_detail.csv",details);write("hold_block_bootstrap.csv",boots)
    write("matched_random_controls.csv",controls)
    print(f"sessions={len(common)}; support={len(support)}; trend_aligned={len(selected)}; candidate_events={len(candidates)}; dropped={dropped}")
    for r in metrics:print("RESULT",r)
    if controls:
        vals=[r["random_delta_vs_2_R"] for r in controls];actual=next(r["combined_delta_vs_2_R"] for r in metrics if r["period"]=="holdout")
        print(f"CONTROL n={len(vals)} median={statistics.median(vals):.4f} q95={np.quantile(vals,.95):.4f} share_ge_actual={sum(x>=actual for x in vals)/len(vals):.4f}")
    print("BOOTSTRAP",boots)

if __name__=="__main__":main()
