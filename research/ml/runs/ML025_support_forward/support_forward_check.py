# -*- coding: utf-8 -*-
"""One-time forward check for the frozen ML021 support-reclaim rule."""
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

CUTOFF=date(2026,10,16);START=date(2024,10,3);REPS,BOOT,SEED=500,10000,25025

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
    ds=[a[d]-b[d] for d in days];n=len(ds);block=min(5,n);rng=random.Random(SEED);vals=[]
    for _ in range(BOOT):
        x=[]
        while len(x)<n:
            st=rng.randrange(n);x.extend(ds[(st+j)%n] for j in range(block))
        vals.append(sum(x[:n]))
    vals.sort()
    return {"days":n,"delta_q025_R":vals[int(.025*(BOOT-1))],"delta_q975_R":vals[int(.975*(BOOT-1))],
            "positive_share":sum(x>0 for x in vals)/BOOT}

def main():
    if (RUN/"forward_summary.csv").exists():
        raise SystemExit("This frozen run already has outputs; create a new run directory for a new evaluation.")
    sd,_=S.load("SOXX");xd,_=S.load("SOXL")
    common=sorted(d for d in set(sd)&set(xd) if START<=d<=max(sd.keys()))
    complete=[]
    for d in common:
        if d<=CUTOFF:continue
        a=S.M.rth_5m(sd[d],d);b=S.M.rth_5m(xd[d],d)
        if len(a)==78 and len(b)==78 and a[-1]["m"]==385 and b[-1]["m"]==385:complete.append(d)
    if not complete:
        print("STATUS insufficient_forward_data; no complete common RTH sessions after 2026-10-16; no evaluation or experiment-log append")
        return
    support=[e for e in build_support_events(sd,common) if e["date"] in set(complete)]
    all_events,baseall,dropped=S.build_events(sd,xd,common)
    all_events=[e for e in all_events if e["date"] in set(complete)]
    baseall=[e for e in baseall if e["date"] in set(complete)]
    execmap={id(e):P.execute_big(e,xd[e["date"]]) for e in all_events+baseall+support}
    usable=[e for e in support if execmap.get(id(e)) is not None]
    if len(usable)<20:
        print(f"STATUS insufficient_forward_trades; complete_sessions={len(complete)}; usable_support_events={len(usable)}; threshold=20; no performance verdict or experiment-log append")
        return
    base=[e for e in baseall if execmap.get(id(e)) is not None]
    mix,btr,added,rejected=S.portfolio_mix(base,usable,execmap)
    bs,as_,cs=stats(S.portfolio(base,execmap)[0]),stats(added),stats(mix)
    boot=bootstrap(S.portfolio(base,execmap)[0],mix,complete)
    bygroup=defaultdict(int)
    for t in added:bygroup[(t["side"],t["m"]//30)]+=1
    baseids={id(e) for e in base};pool=defaultdict(list)
    for e in all_events:
        if id(e) not in baseids and execmap.get(id(e)) is not None:pool[(e["side"],e["m"]//30)].append(e)
    rng=random.Random(SEED);control=[]
    for rep in range(REPS):
        sample=[]
        for g,n in bygroup.items():
            if pool[g]:sample.extend(rng.sample(pool[g],min(n,len(pool[g]))))
        cmix,_,cadd,crej=S.portfolio_mix(base,sample,execmap)
        control.append({"rep":rep,"random_added_n":len(cadd),"random_added_sum_R":sum(t["R"] for t in cadd),
                        "random_delta_vs_2_R":sum(t["R"] for t in cmix)-bs["sum_R"],"overlap_rejections":crej})
    vals=[r["random_delta_vs_2_R"] for r in control];actual=cs["sum_R"]-bs["sum_R"]
    equal_or_better=sum(x>=actual for x in vals)/len(vals)
    gate=(as_["n"]>=20 and as_["mean_R"]>0 and actual>0 and boot["delta_q025_R"]>0 and equal_or_better<=.05)
    summary=[{"complete_sessions":len(complete),"first_date":min(complete),"last_date":max(complete),
        "support_events":len(support),"baseline_trades":bs["n"],"added_trades":as_["n"],"added_mean_R":as_["mean_R"],
        "added_sum_R":as_["sum_R"],"baseline_sum_R":bs["sum_R"],"combined_sum_R":cs["sum_R"],
        "combined_delta_vs_2_R":actual,"maxdd_R":cs["maxdd_R"],"overlap_rejections":rejected,
        "bootstrap_q025_R":boot["delta_q025_R"],"bootstrap_q975_R":boot["delta_q975_R"],
        "random_equal_or_better_share":equal_or_better,"gate":"PASS_RESEARCH_CANDIDATE" if gate else "FAIL_STRICT_FORWARD_GATE"}]
    detail=[{"strategy":"frozen_support_rule",**t} for t in added]
    write("forward_summary.csv",summary);write("forward_trades.csv",detail);write("forward_matched_random_controls.csv",control)
    print("SUMMARY",summary[0]);print("BOOTSTRAP",boot)

if __name__=="__main__":main()
