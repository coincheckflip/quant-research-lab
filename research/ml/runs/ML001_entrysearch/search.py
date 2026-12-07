# -*- coding: utf-8 -*-
"""Isolated ML001 SOXX-to-SOXL entry search. Read-only dependencies; outputs stay here."""
import csv, math, random, statistics, sys, time
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "_stub"))
import soxl_monitor as M

TRAIN_END = date(2025, 9, 30); DEV_END = date(2026, 6, 30); HOLD_END = date(2026, 9, 22)
START = date(2024, 10, 3)
TP, HOLD, SD_MIN, SD_MAX = .03, 120, .015, .025
COST_LIMIT, COST_MARKET = .0008, .0012
FEATS = ["minute", "side", "vwap_dist", "ret1", "ret3", "ret6", "body", "range", "bodyr", "upwick", "lowwick", "color6", "from_high", "from_low", "range6", "vol6", "ret12", "atr6"]

def load(sym): return M.load_days(ROOT / "toss_data" / "soxl_lab" / f"{sym}_1m.csv", None, None)
def dt_et(d, mins): return datetime(d.year,d.month,d.day,tzinfo=M.ET)+timedelta(minutes=M.OPEN_M+mins)
def utc(d, mins): return dt_et(d,mins).astimezone(M.UTC)
def bar_idx(b1,t):
    # One-minute session arrays are short; binary search avoids repeated scans.
    lo,hi=0,len(b1)
    while lo<hi:
        mid=(lo+hi)//2
        if b1[mid][0] < t: lo=mid+1
        else: hi=mid
    return lo if lo<len(b1) else None

def build_events(sdays, xdays, common):
    ev=[]; baseline=[]; dropped=0
    for d in common:
        s1,x1=sdays[d],xdays[d]; s5,x5=M.rth_5m(s1,d),M.rth_5m(x1,d)
        if len(s5)!=len(x5) or any(a["m"]!=b["m"] for a,b in zip(s5,x5)): dropped+=1; continue
        vw=M.vwap_series(s5)
        for i in range(1,len(s5)-1):
            m=s5[i]["m"]+5
            if m<30 or m>300: continue
            b=s5[i]; ex=x5[i]; rg=max(1e-12,b["h"]-b["l"])
            rets=[b["c"]/s5[max(0,i-n)]["c"]-1 for n in (1,3,6,12)]
            last6=s5[max(0,i-5):i+1]
            prevvol=[z["v"] for z in s5[max(0,i-6):i]]
            vol6=b["v"]/(sum(prevvol)/len(prevvol)) if prevvol and sum(prevvol)>0 else float("nan")
            hi=max(z["h"] for z in s5[:i+1]); low=min(z["l"] for z in s5[:i+1])
            rg6=max(z["h"] for z in last6)/min(z["l"] for z in last6)-1
            atr6=sum(z["h"]-z["l"] for z in last6)/6/b["c"]
            base=[m/390, (b["c"]/vw[i]-1 if vw[i] else float("nan")), *rets,
                  (b["c"]/b["o"]-1),rg/b["o"],abs(b["c"]-b["o"])/rg,
                  (b["h"]-max(b["o"],b["c"]))/rg,(min(b["o"],b["c"])-b["l"])/rg,
                  sum(z["c"]>z["o"] for z in last6)/6,b["c"]/hi-1,b["c"]/low-1,rg6,vol6,rets[-1],atr6]
            # Store the matching SOXL bar's range/close for fills and risk. Features contain no SOXL fields.
            for side in (1,-1):
                features=[base[0],side,side*base[1],side*base[2],side*base[3],side*base[4],side*base[6],base[7],base[8],base[9],base[10],base[11] if side>0 else 1-base[11],base[12],base[13],base[14],base[15],side*base[5],base[17]]
                e={"date":d,"m":m,"side":side,"i":i,"xclose":ex["c"],"stopref":ex["l"] if side>0 else ex["h"],"xvwap":None,"xbar":ex,"f":features}
                ev.append(e)
                if M.pull_at(s5,vw,i,side) is not None: baseline.append(e)
    return ev,baseline,dropped

def execute(e,b1,kind="limit",cost=COST_LIMIT,conservative=True):
    t0=utc(e["date"],e["m"]); i0=bar_idx(b1,t0)
    if i0 is None or b1[i0][0]>=utc(e["date"],360): return None
    ambiguous=False
    if kind=="market": fill_i=i0; entry=b1[i0][1]; fill_t=b1[i0][0]
    else:
        limit=e["xclose"]; end=t0+timedelta(minutes=5); got=None
        for j in range(i0,len(b1)):
            t,o,h,l,c,v=b1[j]
            if t>=end or t>=utc(e["date"],360): break
            if e["side"]>0 and o<=limit: got=(j,o,t,False); break
            if e["side"]>0 and l<=limit: got=(j,limit,t,True); break
            if e["side"]<0 and o>=limit: got=(j,o,t,False); break
            if e["side"]<0 and h>=limit: got=(j,limit,t,True); break
        if got is None: return None
        fill_i,entry,fill_t,ambiguous=got
    raw=e["side"]*(entry-e["stopref"])/entry
    if not math.isfinite(raw) or raw<=0 or raw>SD_MAX: return None
    sd=max(SD_MIN,raw); stop=entry*(1-e["side"]*sd); tgt=entry*(1+e["side"]*TP)
    end=min(fill_t+timedelta(minutes=HOLD),utc(e["date"],385)); last=None; exitp=None; exitt=None; why="time"
    for j in range(fill_i,len(b1)):
        t,o,h,l,c,v=b1[j]
        if t>=end: break
        if conservative and ambiguous and j==fill_i:
            # Worst plausible fill-bar ordering: a touched stop counts; a same-minute target is not credited.
            stop_hit=l<=stop if e["side"]>0 else h>=stop
            if stop_hit:
                exitp=min(o,stop) if e["side"]>0 else max(o,stop); exitt=t; why="stop"; break
            continue
        last=b1[j]
        stop_hit=l<=stop if e["side"]>0 else h>=stop
        tgt_hit=h>=tgt if e["side"]>0 else l<=tgt
        if stop_hit:
            exitp=min(o,stop) if e["side"]>0 else max(o,stop); exitt=t; why="stop"; break
        if tgt_hit: exitp=tgt; exitt=t; why="target"; break
    if exitp is None:
        if last is None: return None
        exitp=last[4]; exitt=last[0]
    net=e["side"]*(exitp/entry-1)-cost
    return {"R":net/sd,"net_pct":net*100,"entry_t":fill_t,"exit_t":exitt,"entry":entry,"exit":exitp,"sd":sd,"why":why,"side":e["side"],"date":e["date"],"m":e["m"],"ambiguous_fill_bar":ambiguous}

def medfill(X, med=None):
    X=np.asarray(X,float)
    if med is None:
        med=np.array([np.nanmedian(X[:,j]) if np.isfinite(X[:,j]).any() else 0 for j in range(X.shape[1])])
    X=np.where(np.isfinite(X),X,med)
    return X,med

def fit_ridge(X,y,alpha=10):
    X,med=medfill(X); mu=X.mean(0); sd=X.std(0); sd[sd<1e-9]=1
    Z=(X-mu)/sd; yc=np.clip(y,-2,3); A=np.column_stack([np.ones(len(Z)),Z]); pen=np.eye(A.shape[1])*alpha; pen[0,0]=0
    coef=np.linalg.solve(A.T@A+pen,A.T@yc)
    return ("ridge",med,mu,sd,coef)
def fit_logistic_ev(X,y,alpha=10):
    X,med=medfill(X); mu=X.mean(0); sd=X.std(0); sd[sd<1e-9]=1; Z=(X-mu)/sd
    A=np.column_stack([np.ones(len(Z)),Z]); target=(y>0).astype(float); prior=float(np.clip(target.mean(),1e-5,1-1e-5))
    beta=np.zeros(A.shape[1]); beta[0]=math.log(prior/(1-prior)); pen=np.eye(A.shape[1])*alpha; pen[0,0]=0
    for _ in range(40):
        z=np.clip(A@beta,-30,30); p=1/(1+np.exp(-z)); w=np.maximum(p*(1-p),1e-6)
        grad=A.T@(p-target)+pen@beta; hess=(A.T*w)@A+pen+np.eye(A.shape[1])*1e-8
        step=np.linalg.solve(hess,grad); beta-=step
        if np.linalg.norm(step)<1e-7: break
    pos=float(y[target>0].mean()) if np.any(target>0) else 0.0
    neg=float(y[target<=0].mean()) if np.any(target<=0) else 0.0
    return ("logistic_ev",med,mu,sd,beta,pos,neg)
def predict(model,X):
    _,med,mu,sd,coef=model; X,_=medfill(X,med); return np.column_stack([np.ones(len(X)),(X-mu)/sd])@coef
def predict_logistic_ev(model,X):
    _,med,mu,sd,coef,pos,neg=model; X,_=medfill(X,med); z=np.column_stack([np.ones(len(X)),(X-mu)/sd])@coef
    p=1/(1+np.exp(-np.clip(z,-30,30))); return p*pos+(1-p)*neg
def model_predict(name,model,X):
    if name=="ridge": return predict(model,X)
    if name=="logistic_ev": return predict_logistic_ev(model,X)
    return pred_tree(model,X)

def fit_tree(X,y,max_depth=2):
    X,med=medfill(X); yc=np.clip(y,-2,3); nodes=[]
    def grow(ix,depth):
        node=len(nodes); nodes.append(None); mean=float(yc[ix].mean())
        if depth>=max_depth or len(ix)<200: nodes[node]=("leaf",mean); return node
        best=(0,None,None,None)
        for j in range(X.shape[1]):
            vals=X[ix,j]
            qs=np.unique(np.quantile(vals,[.2,.35,.5,.65,.8]))
            for th in qs:
                left=ix[vals<=th]; right=ix[vals>th]
                if len(left)<80 or len(right)<80: continue
                gain=((yc[left].mean()-mean)**2*len(left)+(yc[right].mean()-mean)**2*len(right))
                # Within-group SSE is evaluated directly.
                gain=sum(((yc[z]-yc[z].mean())**2).sum() for z in (left,right))
                improvement=float(((yc[ix]-mean)**2).sum()-gain)
                if improvement>best[0]: best=(improvement,j,float(th), (left,right))
        if best[1] is None: nodes[node]=("leaf",mean); return node
        _,j,th,(left,right)=best; li=grow(left,depth+1); ri=grow(right,depth+1); nodes[node]=("split",j,th,li,ri); return node
    grow(np.arange(len(yc)),0)
    return ("tree",med,nodes)
def pred_tree(model,X):
    _,med,nodes=model; X,_=medfill(X,med); out=[]
    for row in X:
        k=0
        while nodes[k][0]=="split":
            _,j,th,l,r=nodes[k]; k=l if row[j]<=th else r
        out.append(nodes[k][1])
    return np.asarray(out)

def portfolio(selected, execmap):
    trades=[]; busy=None; stats={"signals":len(selected),"overlap_skips":0,"unfilled_or_invalid":0}
    for e in sorted(selected,key=lambda z:(z["date"],z["m"],-z["side"])):
        key=id(e); t=execmap.get(key)
        if busy and e["date"]==busy[0] and utc(e["date"],e["m"])<busy[1]: stats["overlap_skips"]+=1; continue
        if t is None:
            stats["unfilled_or_invalid"]+=1
            busy=(e["date"],utc(e["date"],e["m"]+5)); continue
        trades.append(t); busy=(t["date"],t["exit_t"]+timedelta(minutes=1))
    return trades,stats
def portfolio_mix(base, added, execmap):
    stream=[(e,"baseline_2") for e in base]+[(e,"ml_added") for e in added]
    stream.sort(key=lambda z:(z[0]["date"],z[0]["m"],0 if z[1]=="baseline_2" else 1,-z[0]["side"]))
    out=[]; busy=None; rejected=0
    for e,kind in stream:
        if busy and e["date"]==busy[0] and utc(e["date"],e["m"])<busy[1]: rejected+=1; continue
        t=execmap.get(id(e))
        if t is None: busy=(e["date"],utc(e["date"],e["m"]+5)); continue
        z=dict(t);z["kind"]=kind;out.append(z);busy=(t["date"],t["exit_t"]+timedelta(minutes=1))
    base_tr=[t for t in out if t["kind"]=="baseline_2"]
    add_tr=[t for t in out if t["kind"]=="ml_added"]
    return out,base_tr,add_tr,rejected
def stats(tr):
    rs=[x["R"] for x in tr]; net=[x["net_pct"] for x in tr]
    if not rs:return {"n":0,"mean_R":0,"sum_R":0,"win":0,"sum_net_pct":0,"maxdd_R":0}
    eq=peak=0; dd=0
    for v in rs: eq+=v; peak=max(peak,eq); dd=min(dd,eq-peak)
    return {"n":len(rs),"mean_R":statistics.mean(rs),"sum_R":sum(rs),"win":sum(v>0 for v in rs)/len(rs),"sum_net_pct":sum(net),"maxdd_R":dd}
def cost_adjust(em,delta):
    out={}
    for k,t in em.items():
        if t is None: out[k]=None
        else:
            z=dict(t);z["R"]-=delta/z["sd"];z["net_pct"]-=delta*100;out[k]=z
    return out
def write_csv(name,rows):
    if not rows:return
    with (OUT/name).open("w",newline="",encoding="utf-8") as f:
        fields=[]
        for row in rows:
            for key in row:
                if key not in fields: fields.append(key)
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)

def main():
    tstart=time.time(); sdays,sd=load("SOXX"); xdays,xd=load("SOXL")
    common=sorted(d for d in set(sd)&set(xd) if START<=d<=HOLD_END)
    events,base_events,dropped=build_events(sdays,xdays,common)
    print(f"events={len(events)} baseline_signal_events={len(base_events)} sessions={len(common)} dropped={dropped}",flush=True)
    # Generate labels under primary passive-limit execution and also market sensitivity. Labels are independent event outcomes.
    labels=[]; market_labels=[]; event_exec={}; event_exec_optimistic={}; event_market={}; event_market008={}; valid=[]
    for n,e in enumerate(events):
        b1=xdays[e["date"]]; limit=execute(e,b1,"limit",COST_LIMIT,True); limit_opt=execute(e,b1,"limit",COST_LIMIT,False); market=execute(e,b1,"market",COST_MARKET); market008=execute(e,b1,"market",COST_LIMIT)
        event_exec[id(e)]=limit; event_exec_optimistic[id(e)]=limit_opt; event_market[id(e)]=market; event_market008[id(e)]=market008
        if limit is not None:
            e["label"]=limit["R"]; e["label_exit"]=limit["exit_t"]
        else:
            # No fill or unusable risk distance is a zero-value candidate, not a dropped future-conditioned row.
            e["label"]=0.0; e["label_exit"]=utc(e["date"],e["m"]+5)
        valid.append(e)
        if n and n%5000==0: print(f"labeled {n}/{len(events)}",flush=True)
    print(f"valid labels={len(valid)}; elapsed={time.time()-tstart:.1f}s",flush=True)
    # All signals remain in the score universe; zero labels cover unfilled/invalid candidates.
    # Positions are flat by session close, so labels cannot cross a calendar-date split boundary.
    train=[e for e in valid if e["date"]<=TRAIN_END]
    dev=[e for e in valid if TRAIN_END<e["date"]<=DEV_END]
    hold=[e for e in valid if DEV_END<e["date"]<=HOLD_END]
    Xtr=np.array([e["f"] for e in train]); ytr=np.array([e["label"] for e in train])
    Xdev=np.array([e["f"] for e in dev]); Xhold=np.array([e["f"] for e in hold])
    models={"ridge":fit_ridge(Xtr,ytr),"logistic_ev":fit_logistic_ev(Xtr,ytr),"tree_d2":fit_tree(Xtr,ytr)}
    rows=[]; detailed=[]; threshold_rows=[]; monthly_rows=[]; daily_rows=[]; direction_rows=[]; frozen={}; event_stress=cost_adjust(event_exec,.0008); event_stress030=cost_adjust(event_exec,.0022)
    # Baseline exact ② events, evaluated on split windows with limit and market execution.
    for p,lo,hi in [("train",START,TRAIN_END),("dev",TRAIN_END+timedelta(days=1),DEV_END),("hold",DEV_END+timedelta(days=1),HOLD_END)]:
        bsel=[e for e in base_events if lo<=e["date"]<=hi]
        for style,em in (("limit_008",event_exec),("market_012",event_market),("market_008",event_market008)):
            tr,st=portfolio(bsel,em); rows.append({"period":p,"model":"baseline_2","style":style,**stats(tr),**st})
    for name,model in models.items():
        pred=model_predict(name,model,Xdev)
        qgrid=[.50,.60,.70,.80,.90]
        scored=[]
        for q in qgrid:
            cut=float(np.quantile(pred,q)); sel=[e for e,p in zip(dev,pred) if p>=cut]
            tr,st=portfolio(sel,event_exec); met=stats(tr)
            scored.append((met["sum_R"] if met["n"]>=20 else -1e9,q,cut,met,st,sel))
            threshold_rows.append({"model":name,"period":"dev","quantile":q,"cutoff_R":cut,"selected_candidate_events":len(sel),**met,**st})
        best=max(scored,key=lambda z:z[0]); _,q,cut,devmet,devst,devsel=best; frozen[name]=(q,cut)
        rows.append({"period":"dev","model":name,"style":"limit_008","cutoff_pct":q,"cutoff_R":cut,**devmet,**devst})
        db=[e for e in base_events if TRAIN_END<e["date"]<=DEV_END]
        db_ids={id(e) for e in db}; dadd=[e for e in devsel if id(e) not in db_ids]
        _,dbtr,datr,drej=portfolio_mix(db,dadd,event_exec)
        dbm,dam=stats(dbtr),stats(datr)
        rows.append({"period":"dev","model":name,"style":"limit_008_incremental","baseline_trades":dbm["n"],"baseline_sum_R":dbm["sum_R"],"incremental_trades":dam["n"],"incremental_sum_R":dam["sum_R"],"incremental_mean_R":dam["mean_R"],"incremental_win":dam["win"],"overlap_rejections":drej})
        ph=model_predict(name,model,Xhold)
        hsel=[e for e,p in zip(hold,ph) if p>=cut]
        htr,hst=portfolio(hsel,event_exec); hmet=stats(htr)
        rows.append({"period":"hold","model":name,"style":"limit_008","cutoff_pct":q,"cutoff_R":cut,**hmet,**hst})
        # Incremental replay gives ② first claim on each time slot; same-bar/model duplicates are removed.
        hb=[e for e in base_events if DEV_END<e["date"]<=HOLD_END]
        hb_ids={id(e) for e in hb}; addsel=[e for e in hsel if id(e) not in hb_ids]
        mix,btr,atr,rejected=portfolio_mix(hb,addsel,event_exec)
        bmet,amet,mmet=stats(btr),stats(atr),stats(mix)
        rows.append({"period":"hold","model":name,"style":"limit_008_incremental","baseline_trades":bmet["n"],"baseline_sum_R":bmet["sum_R"],"incremental_trades":amet["n"],"incremental_sum_R":amet["sum_R"],"incremental_mean_R":amet["mean_R"],"incremental_win":amet["win"],"combined_trades":mmet["n"],"combined_sum_R":mmet["sum_R"],"combined_maxdd_R":mmet["maxdd_R"],"overlap_rejections":rejected})
        # Same threshold, same SOXX events, market-open fill sensitivity.
        hmtr,hmst=portfolio(hsel,event_market); rows.append({"period":"hold","model":name,"style":"market_012","cutoff_pct":q,"cutoff_R":cut,**stats(hmtr),**hmst})
        hm8tr,hm8st=portfolio(hsel,event_market008); rows.append({"period":"hold","model":name,"style":"market_008","cutoff_pct":q,"cutoff_R":cut,**stats(hm8tr),**hm8st})
        hs_tr,hs_st=portfolio(hsel,event_stress); rows.append({"period":"hold","model":name,"style":"limit_016_stress","cutoff_pct":q,"cutoff_R":cut,**stats(hs_tr),**hs_st})
        h030,h030st=portfolio(hsel,event_stress030); rows.append({"period":"hold","model":name,"style":"limit_030_gate_sensitivity","cutoff_pct":q,"cutoff_R":cut,**stats(h030),**h030st})
        hop,hopst=portfolio(hsel,event_exec_optimistic); rows.append({"period":"hold","model":name,"style":"limit_008_optimistic_fillbar","cutoff_pct":q,"cutoff_R":cut,**stats(hop),**hopst})
        # Random-rank controls seek the same number of filled trades while observing the same position constraints.
        controls=[]; control_added_counts=[]; matched_controls=[]; rng=random.Random(10101)
        if len(addsel):
            pool=[e for e in hold if id(e) not in hb_ids]
            for rep in range(200):
                random_added=rng.sample(pool,min(math.ceil(len(addsel)*1.15),len(pool)))
                _,_,rtr,_=portfolio_mix(hb,random_added,event_exec)
                controls.append(stats(rtr)["sum_R"]);control_added_counts.append(len(rtr))
                if len(rtr)>=amet["n"]: matched_controls.append(stats(rtr[:amet["n"]])["sum_R"])
        cr=sorted(controls)
        rows.append({"period":"hold","model":name+"_random_control","style":"limit_008_incremental","candidate_events_matched":len(addsel),"mean_filled_incremental_n":statistics.mean(control_added_counts) if control_added_counts else 0,"replicates":len(cr),"median_added_sum_R":statistics.median(cr) if cr else 0,"p05_added_sum_R":cr[max(0,int(.05*len(cr))-1)] if cr else 0,"p95_added_sum_R":cr[min(len(cr)-1,int(.95*len(cr))-1)] if cr else 0,"p_random_ge_model_added":(1+sum(v>=amet["sum_R"] for v in cr))/(1+len(cr)) if cr else 1})
        mc=sorted(matched_controls)
        rows.append({"period":"hold","model":name+"_random_control_exact_trade_count","style":"limit_008_incremental","target_filled_trades":amet["n"],"matched_replicates":len(mc),"median_added_sum_R":statistics.median(mc) if mc else 0,"p05_added_sum_R":mc[max(0,int(.05*len(mc))-1)] if mc else 0,"p95_added_sum_R":mc[min(len(mc)-1,int(.95*len(mc))-1)] if mc else 0,"p_random_ge_model_added":(1+sum(v>=amet["sum_R"] for v in mc))/(1+len(mc)) if mc else 1})
        # Direction and monthly stability of the incremental stream.
        for side,label in ((1,"long"),(-1,"short")):
            subset=[t for t in atr if t["side"]==side]
            direction_rows.append({"model":name,"period":"hold","direction":label,**stats(subset)})
        for ym in sorted({t["date"].strftime("%Y-%m") for t in htr}):
            for kind,subset in (("baseline_in_mix",[t for t in btr if t["date"].strftime("%Y-%m")==ym]),("ml_incremental",[t for t in atr if t["date"].strftime("%Y-%m")==ym]),("combined",[t for t in mix if t["date"].strftime("%Y-%m")==ym])):
                monthly_rows.append({"model":name,"period":"hold","month":ym,"kind":kind,**stats(subset)})
        for d in sorted({t["date"] for t in htr}):
            for kind,subset in (("ml_standalone",[t for t in htr if t["date"]==d]),("ml_incremental",[t for t in atr if t["date"]==d])):
                daily_rows.append({"model":name,"date":d,"kind":kind,**stats(subset)})
        # Full repository D window, using the cutoff selected only on dev and the untouched-for-this-run historical hold.
        all_sel=[e for e,p in zip(dev,pred) if p>=cut]+hsel
        all_base=[e for e in base_events if TRAIN_END<e["date"]<=HOLD_END]
        full_tr,fullst=portfolio(all_sel,event_exec); rows.append({"period":"D_full","model":name,"style":"limit_008","cutoff_pct":q,"cutoff_R":cut,**stats(full_tr),**fullst})
        fullmix,fb,fa,fr=portfolio_mix(all_base,[e for e in all_sel if id(e) not in {id(b) for b in all_base}],event_exec)
        fbs,fas=stats(fb),stats(fa)
        fmet=stats(fullmix)
        rows.append({"period":"D_full","model":name,"style":"limit_008_incremental","baseline_trades":fbs["n"],"baseline_sum_R":fbs["sum_R"],"incremental_trades":fas["n"],"incremental_sum_R":fas["sum_R"],"incremental_mean_R":fas["mean_R"],"incremental_win":fas["win"],"combined_trades":fmet["n"],"combined_sum_R":fmet["sum_R"],"combined_mean_R":fmet["mean_R"],"combined_win":fmet["win"],"combined_maxdd_R":fmet["maxdd_R"],"overlap_rejections":fr})
        full030,full030st=portfolio(all_sel,event_stress030); rows.append({"period":"D_full","model":name,"style":"limit_030_gate_sensitivity","cutoff_pct":q,"cutoff_R":cut,**stats(full030),**full030st})
        for ym in sorted({t["date"].strftime("%Y-%m") for t in full_tr}):
            subset=[t for t in full_tr if t["date"].strftime("%Y-%m")==ym]
            monthly_rows.append({"model":name,"period":"D_full","month":ym,"kind":"ml_standalone","selection_status":"development_or_hold","n":len(subset),"mean_R":stats(subset)["mean_R"],"sum_R":stats(subset)["sum_R"],"win":stats(subset)["win"]})
        base_ids={id(x) for x in base_events}
        for e,p in zip(hold,ph):
            detailed.append({"date":e["date"],"m":e["m"],"side":e["side"],"model":name,"pred_R":p,"label_R":e["label"],"selected":int(p>=cut),"baseline_2":int(id(e) in base_ids),"fill":int(event_exec[id(e)] is not None)})
    # All eligible trades for best model and comparator, in an audit-friendly file.
    param_rows=[]
    for name,model in models.items():
        if name=="ridge":
            param_rows.append({"model":name,"parameter":"intercept","value":float(model[4][0])})
            for j,(feat,coef) in enumerate(zip(FEATS,model[4][1:])):
                param_rows.extend([{"model":name,"parameter":"weight_z:"+feat,"value":float(coef)},{"model":name,"parameter":"median:"+feat,"value":float(model[1][j])},{"model":name,"parameter":"train_mean:"+feat,"value":float(model[2][j])},{"model":name,"parameter":"train_sd:"+feat,"value":float(model[3][j])}])
        elif name=="logistic_ev":
            param_rows.append({"model":name,"parameter":"intercept","value":float(model[4][0])})
            for j,(feat,coef) in enumerate(zip(FEATS,model[4][1:])):
                param_rows.extend([{"model":name,"parameter":"logit_z:"+feat,"value":float(coef)},{"model":name,"parameter":"median:"+feat,"value":float(model[1][j])},{"model":name,"parameter":"train_mean:"+feat,"value":float(model[2][j])},{"model":name,"parameter":"train_sd:"+feat,"value":float(model[3][j])}])
            param_rows.extend([{"model":name,"parameter":"train_mean_positive_R","value":model[5]},{"model":name,"parameter":"train_mean_nonpositive_R","value":model[6]}])
        else:
            for feat,med in zip(FEATS,model[1]): param_rows.append({"model":name,"parameter":"median:"+feat,"value":float(med)})
            for ni,node in enumerate(model[2]):
                if node[0]=="split": param_rows.append({"model":name,"parameter":f"node{ni}:{FEATS[node[1]]}<=threshold","value":node[2]})
                else: param_rows.append({"model":name,"parameter":f"node{ni}:leaf_R","value":node[1]})
    write_csv("metrics.csv",rows); write_csv("hold_candidate_scores.csv",detailed); write_csv("threshold_search.csv",threshold_rows); write_csv("hold_monthly.csv",monthly_rows); write_csv("hold_daily.csv",daily_rows); write_csv("hold_by_direction.csv",direction_rows); write_csv("model_parameters.csv",param_rows)
    # Independently recompute mean OOS prediction metrics without treating overlapping labels as portfolio trades.
    predrows=[]
    for name,model in models.items():
        for p,arr in (("dev",dev),("hold",hold)):
            X=np.array([e["f"] for e in arr]); y=np.array([e["label"] for e in arr]); ph=model_predict(name,model,X)
            corr=float(np.corrcoef(ph,y)[0,1]) if len(y)>2 else float("nan")
            predrows.append({"period":p,"model":name,"candidate_events":len(y),"label_mean_R":float(y.mean()),"prediction_mean_R":float(ph.mean()),"corr":corr,"rmse":float(np.sqrt(np.mean((ph-y)**2)))})
    write_csv("prediction_diagnostics.csv",predrows)
    print("\nMETRICS")
    for r in rows: print(r)
    print("\nPREDICTION",predrows)
    print(f"finished in {time.time()-tstart:.1f}s",flush=True)

if __name__=="__main__": main()
