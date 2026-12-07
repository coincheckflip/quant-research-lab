"""Audit ridge's hold ranking against random ranks matched by side and time bucket."""
import sys, csv, statistics
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(HERE))
import search as S

scores=pd.read_csv(HERE/'hold_candidate_scores.csv')
r=scores[scores.model.eq('ridge')].copy()
r['bucket']=(r.m//30).astype(int)
selected=r[r.selected.eq(1)]
stratum_counts=Counter(zip(selected.side,selected.bucket))
# Rebuild OHLC outcomes with the frozen .08% conservative-limit execution assumptions.
sdays,_=S.load('SOXX'); xdays,_=S.load('SOXL')
common=sorted(d for d in set(sdays)&set(xdays) if S.START<=d<=S.HOLD_END)
events,base_events,dropped=S.build_events(sdays,xdays,common)
by_key={(e['date'].isoformat(),e['m'],e['side']):e for e in events}
hold_start=S.DEV_END
hold_events=[e for e in events if hold_start<e['date']<=S.HOLD_END]
execmap={}
for e in hold_events: execmap[id(e)]=S.execute(e,xdays[e['date']],'limit',S.COST_LIMIT,True)
base=[e for e in base_events if hold_start<e['date']<=S.HOLD_END]
base_ids={id(e) for e in base}
actual=[by_key[(str(row.date),int(row.m),int(row.side))] for row in selected.itertuples()]
actual_added=[e for e in actual if id(e) not in base_ids]
actual_mix,_,actual_inc,_=S.portfolio_mix(base,actual_added,execmap)
actual_sum=S.stats(actual_inc)['sum_R']; actual_n=len(actual_inc)
# Candidate universe partition, preserving selected candidate counts by side and half-hour.
pools=defaultdict(list)
for e in hold_events:
    pools[(e['side'],e['m']//30)].append(e)
rng=np.random.default_rng(20261017)
values=[]; counts=[]
for rep in range(20000):
    draw=[]
    for key,n in stratum_counts.items():
        pool=pools[key]
        ix=rng.choice(len(pool),size=min(n,len(pool)),replace=False)
        draw.extend(pool[j] for j in ix)
    additions=[e for e in draw if id(e) not in base_ids]
    _,_,inc,_=S.portfolio_mix(base,additions,execmap)
    values.append(S.stats(inc)['sum_R']);counts.append(len(inc))
values_sorted=sorted(values)
result={
 'model':'ridge','period':'hold','primary_cost_pct':0.08,
 'control':'random candidate ranks within side x 30-minute bucket',
 'bucket_minutes':30,'replicates':len(values),'candidate_events_selected_actual':len(selected),
 'candidate_events_selected_control':sum(stratum_counts.values()),
 'actual_incremental_trades':actual_n,'actual_incremental_sum_R':actual_sum,
 'control_median_incremental_trades':statistics.median(counts),
 'control_median_incremental_sum_R':statistics.median(values),
 'control_p95_incremental_sum_R':values_sorted[int(.95*(len(values)-1))],
 'plus1_p_control_ge_actual':(1+sum(v>=actual_sum for v in values))/(1+len(values)),
 'baseline_trades_in_mix':S.stats(S.portfolio(base,execmap)[0])['n'],
 'dropped_session_days_build':dropped}
with open(HERE/'ridge_stratified_controls.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(result));w.writeheader();w.writerow(result)
print(result)


