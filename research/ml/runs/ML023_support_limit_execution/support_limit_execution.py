# -*- coding: utf-8 -*-
"""Paired execution-style replay for frozen SOXX support-reclaim events."""
import csv, random, statistics, sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

RUN=Path(__file__).resolve().parent;ROOT=RUN.parents[3]
ML001=ROOT/"research"/"ml"/"runs"/"ML001_entrysearch"
ML003=ROOT/"research"/"ml"/"runs"/"ML003_bigmove_model"
ML020=ROOT/"research"/"ml"/"runs"/"ML020_support_reclaim_logistic"
sys.path[:0]=[str(ML001),str(ML003),str(ML020)]
import search as S
import study as P
from support_reclaim_logistic import build_support_events

START=date(2024,10,3);TRAIN_END=date(2025,9,30);DEV_END=date(2026,2,27)
VAL_END=date(2026,6,30);HOLD_END=date(2026,9,22);NEW_END=date(2026,10,16)
COST,RISK,TARGET,HORIZON,CLOSE_M=.0008,.025,.05,150,385
BOOT,SEED=10000,23023

def write(name,rows):
    if not rows:return
    with (RUN/name).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),extrasaction="ignore")
        w.writeheader();w.writerows(rows)

def period(d):
    if d<=TRAIN_END:return "initial_history"
    if d<=DEV_END:return "development"
    if d<=VAL_END:return "validation"
    if d<=HOLD_END:return "holdout"
    return "exposed_new_dates_diagnostic"

def limit_trade(e,b1):
    t0=S.utc(e["date"],e["m"]);start=S.bar_idx(b1,t0)
    if start is None or b1[start][0]>=S.utc(e["date"],360):return None
    signal_bar=S.bar_idx(b1,S.utc(e["date"],e["m"]-1))
    if signal_bar is None or b1[signal_bar][0]!=S.utc(e["date"],e["m"]-1):return None
    limit=b1[signal_bar][4];expiry=t0+timedelta(minutes=5);fill=None
    for j in range(start,len(b1)):
        t,o,h,l,c,v=b1[j]
        if t>=expiry or t>=S.utc(e["date"],360):break
        if o<=limit or l<=limit:
            fill=(j,o if o<=limit else limit,t);break
    if fill is None:return None
    i0,entry,entry_t=fill;stop=entry*(1-RISK);target=entry*(1+TARGET)
    end=min(entry_t+timedelta(minutes=HORIZON),S.utc(e["date"],CLOSE_M))
    last=None;exit_px=exit_t=None;why="time"
    for j in range(i0,len(b1)):
        t,o,h,l,c,v=b1[j]
        if t>=end:break
        if l<=stop:
            exit_px=min(o,stop);exit_t=t;why="stop";break
        if h>=target:
            exit_px=target;exit_t=t;why="target";break
        last=(t,c)
    if exit_px is None:
        if last is None:return None
        exit_t,exit_px=last
    net=exit_px/entry-1-COST
    return {"date":e["date"],"m":e["m"],"entry":entry,"exit":exit_px,"entry_t":entry_t,
            "exit_t":exit_t,"net_pct":net*100,"R":net/RISK,"why":why,"limit":limit}

def block_ci(rows):
    by_day=defaultdict(float)
    for r in rows:by_day[r["date"]]+=r["limit_opportunity_R"]-r["market_R"]
    vals=list(by_day.values());n=len(vals);block=min(5,n);rng=random.Random(SEED);boot=[]
    for _ in range(BOOT):
        x=[]
        while len(x)<n:
            k=rng.randrange(n);x.extend(vals[(k+j)%n] for j in range(block))
        boot.append(sum(x[:n]))
    boot.sort()
    return {"days":n,"delta_q025_R":boot[int(.025*(BOOT-1))],"delta_q975_R":boot[int(.975*(BOOT-1))],
            "positive_share":sum(x>0 for x in boot)/BOOT}

def main():
    sd,_=S.load("SOXX");xd,_=S.load("SOXL")
    common=sorted(d for d in set(sd)&set(xd) if START<=d<=NEW_END)
    events=build_support_events(sd,common);details=[]
    for e in events:
        b=P.execute_big(e,xd[e["date"]]);a=limit_trade(e,xd[e["date"]])
        if b is None:continue
        details.append({"date":e["date"],"period":period(e["date"]),"minute_et":e["m"],"market_R":b["R"],
                        "market_reason":b["why"],"limit_filled":int(a is not None),
                        "limit_R":a["R"] if a else "","limit_reason":a["why"] if a else "unfilled",
                        "limit_opportunity_R":a["R"] if a else 0.,
                        "delta_opportunity_R":(a["R"] if a else 0.)-b["R"],
                        "both_filled_delta_R":a["R"]-b["R"] if a else ""})
    bounds={"initial_history":(date.min,TRAIN_END),"development":(TRAIN_END,DEV_END),
            "validation":(DEV_END,VAL_END),"holdout":(VAL_END,HOLD_END),
            "exposed_new_dates_diagnostic":(HOLD_END,NEW_END)}
    metrics=[];boots=[]
    for name,(lo,hi) in bounds.items():
        rr=[r for r in details if lo<r["date"]<=hi]
        if not rr:continue
        filled=[r for r in rr if r["limit_filled"]]
        both=[r for r in rr if r["limit_filled"]]
        metrics.append({"period":name,"signal_opportunities":len(rr),"market_trades":len(rr),"limit_fills":len(filled),
                        "limit_fill_rate":len(filled)/len(rr),"market_mean_R":statistics.mean(r["market_R"] for r in rr),
                        "market_sum_R":sum(r["market_R"] for r in rr),
                        "limit_filled_mean_R":statistics.mean(r["limit_R"] for r in filled) if filled else 0.,
                        "limit_filled_sum_R":sum(r["limit_R"] for r in filled),
                        "limit_opportunity_mean_R":statistics.mean(r["limit_opportunity_R"] for r in rr),
                        "limit_opportunity_sum_R":sum(r["limit_opportunity_R"] for r in rr),
                        "mean_opportunity_delta_R":statistics.mean(r["delta_opportunity_R"] for r in rr),
                        "sum_opportunity_delta_R":sum(r["delta_opportunity_R"] for r in rr),
                        "both_filled_n":len(both),
                        "both_filled_mean_delta_R":statistics.mean(r["both_filled_delta_R"] for r in both) if both else 0.})
        if name in ("validation","holdout"):boots.append({"period":name,**block_ci(rr)})
    write("metrics.csv",metrics);write("trade_opportunity_detail.csv",details);write("opportunity_block_bootstrap.csv",boots)
    print(f"sessions={len(common)}; events={len(events)}; comparable_market_trades={len(details)}")
    for x in metrics:print("RESULT",x)
    print("BOOTSTRAP",boots)

if __name__=="__main__":main()
