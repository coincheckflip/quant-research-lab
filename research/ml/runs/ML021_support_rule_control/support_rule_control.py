# -*- coding: utf-8 -*-
"""Matched-random audit for the frozen ML020 SOXX support-reclaim entry rule."""
import csv, random, statistics, sys
from collections import defaultdict
from datetime import date
from pathlib import Path
import numpy as np

RUN=Path(__file__).resolve().parent;ROOT=RUN.parents[3]
ML001=ROOT/"research"/"ml"/"runs"/"ML001_entrysearch"
ML003=ROOT/"research"/"ml"/"runs"/"ML003_bigmove_model"
ML020=ROOT/"research"/"ml"/"runs"/"ML020_support_reclaim_logistic"
sys.path.insert(0,str(ML001));sys.path.insert(0,str(ML003));sys.path.insert(0,str(ML020))
import search as S
import study as P
from support_reclaim_logistic import build_support_events

START=date(2024,10,3);DEV0=date(2025,9,30);DEV1=date(2026,2,27);VAL1=date(2026,6,30);HOLD1=date(2026,9,22);NEW1=date(2026,10,16)
REPS,SEED,BOOT=500,21021,10000


def write(name,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (RUN/name).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)


def stats(ts):
    if not ts:return {"n":0,"mean_R":0.,"sum_R":0.,"maxdd_R":0.}
    rs=[t["R"] for t in ts];eq=peak=0.;dd=0.
    for r in rs:eq+=r;peak=max(peak,eq);dd=min(dd,eq-peak)
    return {"n":len(rs),"mean_R":statistics.mean(rs),"sum_R":sum(rs),"maxdd_R":dd}


def bootstrap(base,combined,days):
    a=defaultdict(float);b=defaultdict(float)
    for t in combined:a[t["date"]]+=t["R"]
    for t in base:b[t["date"]]+=t["R"]
    diffs=[a[d]-b[d] for d in days];n=len(diffs);block=min(5,n);rng=random.Random(SEED+1);vals=[]
    for _ in range(BOOT):
        x=[]
        while len(x)<n:
            st=rng.randrange(n);x.extend(diffs[(st+k)%n] for k in range(block))
        vals.append(sum(x[:n]))
    vals.sort();return {"delta_q025_R":vals[int(.025*(BOOT-1))],"delta_q975_R":vals[int(.975*(BOOT-1))],
                        "positive_share":sum(v>0 for v in vals)/BOOT}


def main():
    sd,_=S.load("SOXX");xd,_=S.load("SOXL")
    common=sorted(d for d in set(sd)&set(xd) if START<=d<=NEW1)
    support=build_support_events(sd,common)
    all_events,baseall,dropped=S.build_events(sd,xd,common)
    execmap={id(e):P.execute_big(e,xd[e["date"]]) for e in all_events+baseall+support}
    bounds={"development":(DEV0,DEV1),"validation":(DEV1,VAL1),"holdout":(VAL1,HOLD1),"exposed_new_dates_diagnostic":(HOLD1,NEW1)}
    metric_rows=[];random_rows=[];boot_rows=[];detail=[]
    for name,(lo,hi) in bounds.items():
        rule=[e for e in support if lo<e["date"]<=hi]
        base=[e for e in baseall if lo<e["date"]<=hi]
        combined,btr,added,rejected=S.portfolio_mix(base,rule,execmap)
        base_only,_=S.portfolio(base,execmap)
        rule_only,_=S.portfolio(rule,execmap)
        bs,as_,cs=stats(base_only),stats(added),stats(combined)
        metric_rows.append({"period":name,"events":len(rule),"baseline_n":bs["n"],"baseline_sum_R":bs["sum_R"],
            "rule_standalone_n":len(rule_only),"rule_standalone_sum_R":sum(t["R"] for t in rule_only),
            "baseline_retained_n":len(btr),"added_n":as_["n"],"added_mean_R":as_["mean_R"],"added_sum_R":as_["sum_R"],
            "added_target_n":sum(t["why"]=="target" for t in added),"added_stop_n":sum(t["why"]=="stop" for t in added),
            "added_time_n":sum(t["why"]=="time" for t in added),"combined_sum_R":cs["sum_R"],
            "combined_delta_vs_2_R":cs["sum_R"]-bs["sum_R"],"combined_maxdd_R":cs["maxdd_R"],"overlap_rejections":rejected})
        for t in rule_only:detail.append({"period":name,"strategy":"frozen_support_rule",**t})
        if name in ("validation","holdout"):boot_rows.append({"period":name,**bootstrap(base_only,combined,[d for d in common if lo<d<=hi])})
        if name=="holdout":
            bygroup=defaultdict(int)
            for t in added:bygroup[(t["side"],t["m"]//30)]+=1
            baseids={id(e) for e in base};candidates=defaultdict(list)
            for e in all_events:
                if lo<e["date"]<=hi and id(e) not in baseids and execmap.get(id(e)) is not None:
                    candidates[(e["side"],e["m"]//30)].append(e)
            rng=random.Random(SEED);brows=[];base_sum=bs["sum_R"]
            for rep in range(REPS):
                sample=[]
                for g,n in bygroup.items():
                    if candidates[g]:sample.extend(rng.sample(candidates[g],min(n,len(candidates[g]))))
                mix,_,atr,rej=S.portfolio_mix(base,sample,execmap)
                brows.append({"rep":rep,"random_added_n":len(atr),"random_added_sum_R":sum(t["R"] for t in atr),
                              "random_delta_vs_2_R":sum(t["R"] for t in mix)-base_sum,"overlap_rejections":rej})
            random_rows.extend({"period":name,**r} for r in brows)
    write("metrics.csv",metric_rows);write("matched_random_controls.csv",random_rows)
    write("hold_block_bootstrap.csv",boot_rows);write("trade_detail.csv",detail)
    print(f"sessions={len(common)}; support_events={len(support)}; baseline_events={len(baseall)}; dropped={dropped}")
    for r in metric_rows:print("RESULT",r)
    if random_rows:
        vals=[r["random_delta_vs_2_R"] for r in random_rows]
        actual=next(r["combined_delta_vs_2_R"] for r in metric_rows if r["period"]=="holdout")
        print(f"hold_controls={len(vals)} median={statistics.median(vals):.4f} q95={np.quantile(vals,.95):.4f} share_ge_actual={sum(v>=actual for v in vals)/len(vals):.4f}")
    print("BOOTSTRAP",boot_rows)


if __name__=="__main__":main()
