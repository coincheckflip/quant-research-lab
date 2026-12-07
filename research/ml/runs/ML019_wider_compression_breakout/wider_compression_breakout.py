# -*- coding: utf-8 -*-
"""SOXX volatility-compression breakout events with a frozen logistic filter."""
import csv, math, random, statistics, sys
from collections import defaultdict
from datetime import date
from pathlib import Path
import numpy as np

RUN = Path(__file__).resolve().parent
ROOT = RUN.parents[3]
ML001 = ROOT / "research" / "ml" / "runs" / "ML001_entrysearch"
ML003 = ROOT / "research" / "ml" / "runs" / "ML003_bigmove_model"
sys.path.insert(0, str(ML001)); sys.path.insert(0, str(ML003))
import search as S
import study as P

START, TRAIN_END = date(2024, 10, 3), date(2025, 9, 30)
DEV_END, VAL_END, HOLD_END, NEW_END = date(2026, 2, 27), date(2026, 6, 30), date(2026, 9, 22), date(2026, 10, 16)
BREAK_BUFFER, COMPRESSION_MAX, DIR_MIN, VOL_MIN = .00025, .95, .0010, 1.25
HORIZON, ALPHA, N_RANDOM, N_BOOT, SEED = 150, 10., 500, 10000, 18018


def period(d):
    if d <= TRAIN_END: return "train"
    if d <= DEV_END: return "development"
    if d <= VAL_END: return "validation"
    if d <= HOLD_END: return "holdout"
    return "exposed_new_dates_diagnostic"


def write_csv(name, rows):
    if not rows: return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (RUN / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader(); w.writerows(rows)


def build_breakouts(sdays, common):
    bars = {d: S.M.rth_5m(sdays[d], d) for d in common}
    out = []; last_day = None; last_signal_m = None
    for di, d in enumerate(common):
        s5 = bars[d]; vwap = S.M.vwap_series(s5)
        trs = []
        for i, b in enumerate(s5):
            prev = s5[i-1]["c"] if i else b["o"]
            trs.append(max(b["h"]-b["l"], abs(b["h"]-prev), abs(b["l"]-prev)))
        for i in range(24, len(s5)):
            m = s5[i]["m"] + 5
            if not 30 <= m <= 295: continue
            prev12 = s5[i-12:i]; prev6 = s5[i-6:i]; prev18 = s5[i-24:i-6]
            hi = max(b["h"] for b in prev12); lo = min(b["l"] for b in prev12)
            if s5[i]["c"] >= hi * (1 + BREAK_BUFFER): side, level = 1, hi
            elif s5[i]["c"] <= lo * (1 - BREAK_BUFFER): side, level = -1, lo
            else: continue
            tr_ref = statistics.mean(trs[i-24:i-6])
            compression = statistics.mean(trs[i-6:i]) / tr_ref if tr_ref > 0 else float("inf")
            direction15 = side * (s5[i-1]["c"] / s5[i-4]["c"] - 1)
            prior = [x for x in common[:di] if len(bars[x]) > i][-20:]
            if len(prior) < 20: continue
            refvol = statistics.mean(bars[x][i]["v"] for x in prior)
            vol_mult = s5[i]["v"] / refvol if refvol > 0 else 0.
            if compression > COMPRESSION_MAX or direction15 < DIR_MIN or vol_mult < VOL_MIN: continue
            if d == last_day and m - last_signal_m < HORIZON: continue
            rg = max(s5[i]["h"] - s5[i]["l"], 1e-12)
            clv = (s5[i]["c"] - s5[i]["l"]) / rg
            feats = [compression, direction15, side * (s5[i]["c"] / level - 1),
                     math.log(max(vol_mult, 1e-9)), side * (s5[i]["c"] / vwap[i] - 1) if vwap[i] else 0.,
                     side * (clv - .5)]
            out.append({"date": d, "m": m, "side": side, "uid": f"{d.isoformat()}_{m}",
                        "f": feats, "period": period(d), "compression": compression,
                        "direction15": direction15, "break_distance": side * (s5[i]["c"] / level - 1),
                        "volume_multiple": vol_mult})
            last_day, last_signal_m = d, m
    return out


def fit_logistic(X, y, alpha):
    X, med = S.medfill(np.asarray(X, float)); y = np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0); sd[sd < 1e-9] = 1.
    A = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    prior = float(np.clip(y.mean(), 1e-5, 1-1e-5)); beta = np.zeros(A.shape[1]); beta[0] = math.log(prior/(1-prior))
    penalty = np.eye(A.shape[1]) * alpha; penalty[0,0] = 0.
    for _ in range(60):
        p = 1/(1+np.exp(-np.clip(A@beta,-30,30))); w = np.maximum(p*(1-p),1e-6)
        grad = A.T@(p-y) + penalty@beta; hess = (A.T*w)@A + penalty + np.eye(A.shape[1])*1e-8
        step = np.linalg.solve(hess,grad); beta -= step
        if np.linalg.norm(step) < 1e-7: break
    return med,mu,sd,beta


def predict(model, X):
    med,mu,sd,beta=model; X,_=S.medfill(np.asarray(X,float),med)
    A=np.column_stack([np.ones(len(X)),(X-mu)/sd])
    return 1/(1+np.exp(-np.clip(A@beta,-30,30)))


def stats(trades):
    if not trades: return {"n":0,"mean_R":0.,"sum_R":0.,"maxdd_R":0.}
    rs=[t["R"] for t in trades]; eq=peak=0.; dd=0.
    for r in rs: eq+=r; peak=max(peak,eq); dd=min(dd,eq-peak)
    return {"n":len(rs),"mean_R":statistics.mean(rs),"sum_R":sum(rs),"maxdd_R":dd}


def baseline_first(base, selected, execmap):
    base_ids={id(e) for e in base}; added=[e for e in selected if id(e) not in base_ids]
    return S.portfolio_mix(base,added,execmap)


def matched_controls(base,pool,actual_added,execmap):
    groups=defaultdict(int); base_ids={id(e) for e in base}
    for e in actual_added: groups[(e["side"],e["m"]//30)]+=1
    candidates=defaultdict(list)
    for e in pool:
        if id(e) not in base_ids and execmap.get(id(e)) is not None: candidates[(e["side"],e["m"]//30)].append(e)
    btr,_=S.portfolio(base,execmap); bsum=sum(t["R"] for t in btr); rng=random.Random(SEED); rows=[]
    for rep in range(N_RANDOM):
        sample=[]
        for g,n in groups.items():
            if candidates[g]: sample.extend(rng.sample(candidates[g],min(n,len(candidates[g]))))
        mixed,_,added,rejected=S.portfolio_mix(base,sample,execmap)
        rows.append({"rep":rep,"random_added_n":len(added),"random_added_sum_R":sum(t["R"] for t in added),
                     "random_delta_vs_2_R":sum(t["R"] for t in mixed)-bsum,"overlap_rejections":rejected})
    return rows


def bootstrap(base_trades,combined,days):
    d1=defaultdict(float);d0=defaultdict(float)
    for t in combined:d1[t["date"]]+=t["R"]
    for t in base_trades:d0[t["date"]]+=t["R"]
    diffs=[d1[d]-d0[d] for d in days]; rng=random.Random(SEED+1); n=len(diffs); block=min(5,n); vals=[]
    for _ in range(N_BOOT):
        x=[]
        while len(x)<n:
            st=rng.randrange(n);x.extend(diffs[(st+k)%n] for k in range(block))
        vals.append(sum(x[:n]))
    vals.sort()
    return {"delta_q025_R":vals[int(.025*(N_BOOT-1))],"delta_q975_R":vals[int(.975*(N_BOOT-1))],
            "positive_share":sum(v>0 for v in vals)/N_BOOT}


def main():
    sdays,_=S.load("SOXX"); xdays,_=S.load("SOXL")
    common=sorted(d for d in set(sdays)&set(xdays) if START<=d<=NEW_END)
    events=build_breakouts(sdays,common)
    _,base_all,dropped=S.build_events(sdays,xdays,common)
    execmap={id(e):P.execute_big(e,xdays[e["date"]]) for e in events+base_all}
    train=[e for e in events if e["date"]<=TRAIN_END]
    y=np.asarray([int(execmap[id(e)] is not None and execmap[id(e)]["why"]=="target") for e in train],float)
    trainr=np.asarray([execmap[id(e)]["R"] if execmap[id(e)] else 0. for e in train],float)
    model=fit_logistic([e["f"] for e in train],y,ALPHA)
    mean1=float(trainr[y==1].mean()) if np.any(y==1) else 0.
    mean0=float(trainr[y==0].mean()) if np.any(y==0) else 0.
    cutoff=-mean0/(mean1-mean0) if mean1!=mean0 else 1.
    for e,p in zip(train,predict(model,[e["f"] for e in train])): e["prob"] = float(p)
    for e,p in zip([e for e in events if e["date"]>TRAIN_END],predict(model,[e["f"] for e in events if e["date"]>TRAIN_END])): e["prob"] = float(p)
    # Development/validation/holdout scores are never used to change this cutoff.
    bounds={"development":(TRAIN_END,DEV_END),"validation":(DEV_END,VAL_END),"holdout":(VAL_END,HOLD_END),
            "exposed_new_dates_diagnostic":(HOLD_END,NEW_END)}
    metrics=[];controls=[];boots=[];tradesout=[];scores=[]
    for e in events:
        t=execmap[id(e)]
        scores.append({"date":e["date"],"minute_et":e["m"],"period":e["period"],"side":e["side"],
                       "compression_ratio":e["compression"],"direction15":e["direction15"],
                       "break_distance":e["break_distance"],"volume_multiple":e["volume_multiple"],
                       "prob_target_first":e["prob"],"target_first":int(t is not None and t["why"]=="target"),
                       "realized_R":t["R"] if t else "","exit_reason":t["why"] if t else "no_fill"})
    for name,(lo,hi) in bounds.items():
        pool=[e for e in events if lo<e["date"]<=hi];base=[e for e in base_all if lo<e["date"]<=hi]
        policies=[("compression_breakout",pool),("logistic_filter",[e for e in pool if e["prob"]>cutoff])]
        btr,_=S.portfolio(base,execmap)
        for policy,selected in policies:
            mix,bmix,added,rejected=baseline_first(base,selected,execmap)
            standalone,_=S.portfolio(selected,execmap); ast=stats(added); cst=stats(mix)
            row={"period":name,"policy":policy,"events":len(pool),"selected_events":len(selected),
                 "baseline_n":len(btr),"baseline_sum_R":sum(t["R"] for t in btr),
                 "standalone_n":len(standalone),"standalone_sum_R":sum(t["R"] for t in standalone),
                 "baseline_retained_n":len(bmix),"added_n":ast["n"],"added_mean_R":ast["mean_R"],"added_sum_R":ast["sum_R"],
                 "added_target_n":sum(t["why"]=="target" for t in added),"added_stop_n":sum(t["why"]=="stop" for t in added),
                 "added_time_n":sum(t["why"]=="time" for t in added),"combined_sum_R":cst["sum_R"],
                 "combined_delta_vs_2_R":cst["sum_R"]-sum(t["R"] for t in btr),"combined_maxdd_R":cst["maxdd_R"],
                 "overlap_rejections":rejected}
            metrics.append(row)
            for t in standalone: tradesout.append({"period":name,"policy":policy,**t})
            if policy=="logistic_filter" and name in ("validation","holdout"):
                if name=="holdout": controls.extend({"period":name,**x} for x in matched_controls(base,pool,added,execmap))
                days=[d for d in common if lo<d<=hi]
                boots.append({"period":name,**bootstrap(btr,mix,days)})
    params=[{"parameter":"candidate_events_train","value":len(train)},
            {"parameter":"target_first_rate_train","value":float(y.mean()) if len(y) else 0.},
            {"parameter":"mean_R_target_first_train","value":mean1},
            {"parameter":"mean_R_other_train","value":mean0},
            {"parameter":"break_even_probability","value":cutoff},{"parameter":"logistic_alpha","value":ALPHA}]
    params.extend({"parameter":f"weight_{n}","value":float(w)} for n,w in zip(
        ["compression_ratio","direction15","break_distance","log_volume_multiple","side_vwap_dist","side_clv30"],model[3][1:]))
    trainrows=[{"date":e["date"],"minute_et":e["m"],"side":e["side"],"target_first":int(execmap[id(e)] is not None and execmap[id(e)]["why"]=="target"),
                "net_R":execmap[id(e)]["R"] if execmap[id(e)] else 0.,"features":str(e["f"])} for e in train]
    write_csv("metrics.csv",metrics);write_csv("event_predictions.csv",scores);write_csv("trade_detail.csv",tradesout)
    write_csv("matched_random_controls.csv",controls);write_csv("hold_block_bootstrap.csv",boots)
    write_csv("model_parameters.csv",params);write_csv("training_rows.csv",trainrows)
    print(f"sessions={len(common)}; breakout_events={len(events)}; train_events={len(train)}; target_rate={y.mean() if len(y) else 0:.4f}; class_mean_R={mean1:.4f}/{mean0:.4f}; cutoff={cutoff:.8f}; baseline_events={len(base_all)}; dropped={dropped}")
    for row in metrics:print("RESULT",row)
    if controls:
        ds=[r["random_delta_vs_2_R"] for r in controls]
        mr=next(r for r in metrics if r["period"]=="holdout" and r["policy"]=="logistic_filter")
        print(f"random_controls={len(ds)} median={statistics.median(ds):.4f} q95={np.quantile(ds,.95):.4f} share_ge_model={sum(x>=mr['combined_delta_vs_2_R'] for x in ds)/len(ds):.4f}")
    print("BOOTSTRAP",boots)


if __name__=="__main__":main()
