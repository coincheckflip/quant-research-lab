"""Block-bootstrap descriptive uncertainty for the 12 monthly walk-forward outcomes."""
from pathlib import Path
import csv
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
x=pd.read_csv(HERE/'ridge_walkforward_monthly.csv').sort_values('test_month')
series={
 'limit_incremental_R':x.incremental_sum_R.to_numpy(float),
 'limit_combined_minus_baseline_R':(x.combined_sum_R-x.baseline_sum_R).to_numpy(float),
 'market_incremental_R':x.market_incremental_sum_R.to_numpy(float),
 'market_combined_minus_baseline_R':(x.market_combined_sum_R-x.market_baseline_sum_R).to_numpy(float),
}
rng=np.random.default_rng(20261017); B=20000; block=3; n=len(x); rows=[]
for name,values in series.items():
    totals=np.empty(B)
    for b in range(B):
        starts=rng.integers(0,n,size=int(np.ceil(n/block)))
        ix=np.concatenate([(s+np.arange(block))%n for s in starts])[:n]
        totals[b]=values[ix].sum()
    rows.append({'metric':name,'months':n,'observed_total_R':values.sum(),'observed_mean_month_R':values.mean(),'bootstrap_total_95ci_low_R':np.quantile(totals,.025),'bootstrap_total_95ci_high_R':np.quantile(totals,.975),'bootstrap_P_total_positive':(totals>0).mean(),'bootstrap_reps':B,'block_months':block})
with open(HERE/'walkforward_block_bootstrap.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(pd.DataFrame(rows).to_string(index=False))
