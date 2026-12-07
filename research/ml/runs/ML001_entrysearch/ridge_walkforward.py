"""Fixed-model monthly expanding walk-forward audit; outputs only to this run directory."""
import csv, sys
from calendar import monthrange
from datetime import date, timedelta
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import search as S

TRAIN_START=S.START
FIRST_TEST=date(2025,10,1)
LAST_TEST=date(2026,9,1)
GRID=(.5,.6,.7,.8,.9)

def month_add(d,n):
    idx=d.year*12+d.month-1+n
    return date(idx//12,idx%12+1,1)
def month_end(d): return date(d.year,d.month,monthrange(d.year,d.month)[1])

sdays,_=S.load('SOXX'); xdays,_=S.load('SOXL')
common=sorted(d for d in set(sdays)&set(xdays) if TRAIN_START<=d<=S.HOLD_END)
events,base_events,dropped=S.build_events(sdays,xdays,common)
# Simulate once under the frozen conservative limit setup and retain every candidate event.
execmap={}
marketmap={}
for i,e in enumerate(events):
    t=S.execute(e,xdays[e['date']],'limit',S.COST_LIMIT,True)
    execmap[id(e)]=t
    marketmap[id(e)]=S.execute(e,xdays[e['date']],'market',S.COST_LIMIT,True)
    e['label']=t['R'] if t is not None else 0.0
    if i and i%10000==0: print(f'executed {i}/{len(events)}',flush=True)

rows=[]; cutoff_rows=[]
test_start=FIRST_TEST
while test_start<=LAST_TEST:
    dev_start=month_add(test_start,-3)
    train_end=dev_start-timedelta(days=1)
    test_end=month_end(test_start)
    train=[e for e in events if TRAIN_START<=e['date']<=train_end]
    dev=[e for e in events if dev_start<=e['date']<test_start]
    test=[e for e in events if test_start<=e['date']<=test_end]
    model=S.fit_ridge(np.array([e['f'] for e in train]),np.array([e['label'] for e in train]),alpha=10)
    pdev=S.predict(model,np.array([e['f'] for e in dev])); ptest=S.predict(model,np.array([e['f'] for e in test]))
    candidates=[]
    for q in GRID:
        cut=float(np.quantile(pdev,q)); sel=[e for e,p in zip(dev,pdev) if p>=cut]
        trades,st=S.portfolio(sel,execmap); met=S.stats(trades)
        cutoff_rows.append({'test_month':test_start.strftime('%Y-%m'),'quantile':q,'cutoff_R':cut,'dev_events':len(dev),'dev_selected_events':len(sel),'dev_trades':met['n'],'dev_sum_R':met['sum_R'],'dev_mean_R':met['mean_R'],'dev_maxdd_R':met['maxdd_R']})
        if met['n']>=20: candidates.append((met['sum_R'],q,cut))
    if candidates:
        _,q,cut=max(candidates,key=lambda z:z[0])
    else:
        q,cut=GRID[0],float(np.quantile(pdev,GRID[0]))
    selected=[e for e,p in zip(test,ptest) if p>=cut]
    tr,st=S.portfolio(selected,execmap)
    base=[e for e in base_events if test_start<=e['date']<=test_end]
    btr,bst=S.portfolio(base,execmap)
    mix,bmix,inc,rejected=S.portfolio_mix(base,[e for e in selected if id(e) not in {id(b) for b in base}],execmap)
    mtr,mst=S.portfolio(selected,marketmap)
    mbtr,mbst=S.portfolio(base,marketmap)
    mmix,_,minc,mrej=S.portfolio_mix(base,[e for e in selected if id(e) not in {id(b) for b in base}],marketmap)
    rows.append({'test_month':test_start.strftime('%Y-%m'),'train_start':TRAIN_START.isoformat(),'train_end':train_end.isoformat(),'dev_start':dev_start.isoformat(),'dev_end':(test_start-timedelta(days=1)).isoformat(),'threshold_quantile':q,'threshold_R':cut,'test_candidate_events':len(test),'selected_candidate_events':len(selected),'model_trades':S.stats(tr)['n'],'model_sum_R':S.stats(tr)['sum_R'],'model_mean_R':S.stats(tr)['mean_R'],'model_win':S.stats(tr)['win'],'model_maxdd_R':S.stats(tr)['maxdd_R'],'baseline_trades':S.stats(btr)['n'],'baseline_sum_R':S.stats(btr)['sum_R'],'baseline_win':S.stats(btr)['win'],'incremental_trades':S.stats(inc)['n'],'incremental_sum_R':S.stats(inc)['sum_R'],'incremental_mean_R':S.stats(inc)['mean_R'],'combined_trades':S.stats(mix)['n'],'combined_sum_R':S.stats(mix)['sum_R'],'combined_maxdd_R':S.stats(mix)['maxdd_R'],'market_model_trades':S.stats(mtr)['n'],'market_model_sum_R':S.stats(mtr)['sum_R'],'market_model_maxdd_R':S.stats(mtr)['maxdd_R'],'market_baseline_trades':S.stats(mbtr)['n'],'market_baseline_sum_R':S.stats(mbtr)['sum_R'],'market_incremental_trades':S.stats(minc)['n'],'market_incremental_sum_R':S.stats(minc)['sum_R'],'market_incremental_mean_R':S.stats(minc)['mean_R'],'market_combined_trades':S.stats(mmix)['n'],'market_combined_sum_R':S.stats(mmix)['sum_R'],'market_combined_maxdd_R':S.stats(mmix)['maxdd_R'],'overlap_rejections':rejected,'market_overlap_rejections':mrej})
    print(rows[-1],flush=True)
    test_start=month_add(test_start,1)

for fname,data in [('ridge_walkforward_monthly.csv',rows),('ridge_walkforward_thresholds.csv',cutoff_rows)]:
    with open(HERE/fname,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
print(f'events={len(events)} dropped={dropped} folds={len(rows)}',flush=True)


