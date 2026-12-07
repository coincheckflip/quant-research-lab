# -*- coding: utf-8 -*-
"""Paired SOXL exit replay for frozen SOXX support-reclaim entries."""
import csv, random, statistics, sys
from collections import defaultdict
from datetime import date, timedelta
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
RISK,TARGET,COST,ARM,HORIZON,CLOSE_M=.025,.05,.0008,.025,150,385
STRUCTURE_BARS=3;BOOT,SEED=10000,22022


def write(name,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (RUN/name).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)


def custom_exit(e,x1,s5):
    t0=S.utc(e["date"],e["m"]);i0=S.bar_idx(x1,t0)
    if i0 is None or x1[i0][0]>=S.utc(e["date"],360):return None
    entry_t,entry=x1[i0][0],x1[i0][1]
    arm_px=entry*(1+ARM);target=entry*(1+TARGET);stop=entry*(1-RISK);be=entry*(1+COST)
    end=min(entry_t+timedelta(minutes=HORIZON),S.utc(e["date"],CLOSE_M))
    breaks={}
    for j in range(STRUCTURE_BARS,len(s5)):
        b=s5[j];tm=S.utc(e["date"],b["m"]+5)
        prior_low=min(z["l"] for z in s5[j-STRUCTURE_BARS:j])
        if b["c"]<prior_low:breaks[tm]=prior_low
    armed=False;last=None;exit_px=exit_t=None;why="time"
    for j in range(i0,len(x1)):
        t,o,h,l,c,v=x1[j]
        if t>=end:break
        if armed and t in breaks:
            exit_px=o;exit_t=t;why="structure";break
        active_stop=be if armed else stop
        if l<=active_stop:
            exit_px=min(o,active_stop);exit_t=t;why="breakeven" if armed else "stop";break
        if h>=target:
            exit_px=target;exit_t=t;why="target";break
        last=(t,c)
        if h>=arm_px:armed=True
    if exit_px is None:
        if last is None:return None
        exit_t,exit_px=last
    net=exit_px/entry-1-COST
    return {"date":e["date"],"m":e["m"],"side":1,"entry":entry,"exit":exit_px,
            "entry_t":entry_t,"exit_t":exit_t,"net_pct":net*100,"R":net/RISK,"sd":RISK,"why":why,
            "armed":int(armed)}


def stats(trades):
    if not trades:return {"n":0,"mean_R":0.,"sum_R":0.,"maxdd_R":0.}
    rs=[t["R"] for t in trades];eq=peak=0.;dd=0.
    for r in rs:eq+=r;peak=max(peak,eq);dd=min(dd,eq-peak)
    return {"n":len(rs),"mean_R":statistics.mean(rs),"sum_R":sum(rs),"maxdd_R":dd}


def paired_bootstrap(pairs):
    by_day=defaultdict(float)
    for b,a in pairs:by_day[b["date"]]+=a["R"]-b["R"]
    diffs=list(by_day.values());n=len(diffs);block=min(5,n);rng=random.Random(SEED);vals=[]
    for _ in range(BOOT):
        sample=[]
        while len(sample)<n:
            st=rng.randrange(n);sample.extend(diffs[(st+k)%n] for k in range(block))
        vals.append(sum(sample[:n]))
    vals.sort()
    return {"delta_q025_R":vals[int(.025*(BOOT-1))],"delta_q975_R":vals[int(.975*(BOOT-1))],
            "positive_share":sum(v>0 for v in vals)/BOOT}


def main():
    sd,_=S.load("SOXX");xd,_=S.load("SOXL")
    common=sorted(d for d in set(sd)&set(xd) if START<=d<=NEW1)
    entries=build_support_events(sd,common);bars={d:S.M.rth_5m(sd[d],d) for d in common}
    rows=[];detail=[]
    bounds={"development":(DEV0,DEV1),"validation":(DEV1,VAL1),"holdout":(VAL1,HOLD1),"exposed_new_dates_diagnostic":(HOLD1,NEW1)}
    for e in entries:
        base=P.execute_big(e,xd[e["date"]]);alt=custom_exit(e,xd[e["date"]],bars[e["date"]])
        if base is None or alt is None:continue
        detail.append({"date":e["date"],"minute_et":e["m"],"entry":base["entry"],"baseline_exit":base["exit"],
                       "baseline_R":base["R"],"baseline_reason":base["why"],"structure_exit":alt["exit"],
                       "structure_R":alt["R"],"structure_reason":alt["why"],"trail_armed":alt["armed"],
                       "delta_R":alt["R"]-base["R"]})
    metrics=[];bootrows=[]
    for name,(lo,hi) in bounds.items():
        chosen=[r for r in detail if lo<r["date"]<=hi]
        pairs=[]
        for r in chosen:
            # Recover the exact simulated trade dictionaries from the detail row for paired statistics.
            e=next(e for e in entries if e["date"]==r["date"] and e["m"]==int(r["minute_et"]))
            b=P.execute_big(e,xd[e["date"]]);a=custom_exit(e,xd[e["date"]],bars[e["date"]]);pairs.append((b,a))
        base=[b for b,a in pairs];alt=[a for b,a in pairs];bs,as_=stats(base),stats(alt)
        deltas=[a["R"]-b["R"] for b,a in pairs]
        metrics.append({"period":name,"paired_trades":len(pairs),"baseline_mean_R":bs["mean_R"],"baseline_sum_R":bs["sum_R"],
                        "structure_mean_R":as_["mean_R"],"structure_sum_R":as_["sum_R"],"mean_delta_R":statistics.mean(deltas) if deltas else 0.,
                        "sum_delta_R":sum(deltas),"baseline_maxdd_R":bs["maxdd_R"],"structure_maxdd_R":as_["maxdd_R"],
                        "baseline_target_n":sum(t["why"]=="target" for t in base),"structure_target_n":sum(t["why"]=="target" for t in alt),
                        "structure_stop_n":sum(t["why"]=="stop" for t in alt),"breakeven_n":sum(t["why"]=="breakeven" for t in alt),
                        "structure_exit_n":sum(t["why"]=="structure" for t in alt),"structure_time_n":sum(t["why"]=="time" for t in alt)})
        if name in ("validation","holdout"):bootrows.append({"period":name,**paired_bootstrap(pairs)})
    write("metrics.csv",metrics);write("paired_trade_detail.csv",detail);write("paired_block_bootstrap.csv",bootrows)
    print(f"sessions={len(common)}; entry_events={len(entries)}; paired={len(detail)}")
    for r in metrics:print("RESULT",r)
    print("BOOTSTRAP",bootrows)


if __name__=="__main__":main()
