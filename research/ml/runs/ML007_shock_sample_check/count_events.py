# -*- coding: utf-8 -*-
"""Count (do not score) one-way shock/volume event samples by frozen split."""
import csv, statistics, sys
from collections import Counter
from datetime import date
from pathlib import Path

RUN = Path(__file__).resolve().parent
ROOT = RUN.parents[3]
sys.path.insert(0, str(ROOT / "research" / "ml" / "runs" / "ML001_entrysearch"))
import search as S

START, END = date(2024,10,3), date(2026,10,8)
SHOCKS = (.0050, .0067, .0100)
VOLUMES = (1.5, 2.0, 2.5)


def split(d):
    if d <= date(2025,9,30): return "train"
    if d <= date(2026,2,27): return "development"
    if d <= date(2026,6,30): return "validation"
    if d <= date(2026,9,22): return "hold"
    return "new_rule_check"


def main():
    days, _ = S.load("SOXX")
    common = sorted(d for d in days if START <= d <= END)
    bars = {d: S.M.rth_5m(days[d],d) for d in common}
    by_split = {name: [d for d in common if split(d)==name]
                for name in ("train","development","validation","hold","new_rule_check")}
    counts = Counter()
    event_examples = []
    for di,d in enumerate(common):
        s5 = bars[d]
        prevdays = [x for x in common[:di] if len(bars[x]) > 10][-20:]
        percombo = Counter()
        for i in range(5,min(len(s5),60)):
            minute = s5[i]["m"] + 5
            if not 30 <= minute <= 300: continue
            ref = [sum(z["v"] for z in bars[p][i-5:i+1]) for p in prevdays
                   if len(bars[p]) > i]
            if len(ref) < 10 or statistics.mean(ref) <= 0: continue
            volmult = sum(z["v"] for z in s5[i-5:i+1]) / statistics.mean(ref)
            ret = s5[i]["c"] / s5[i-5]["o"] - 1 if s5[i-5]["o"] else 0.
            for sh in SHOCKS:
                for vm in VOLUMES:
                    if abs(ret) >= sh and volmult >= vm:
                        key = (sh,vm)
                        counts[(split(d),sh,vm,"all_bars")] += 1
                        percombo[key] += 1
        for (sh,vm),n in percombo.items():
            counts[(split(d),sh,vm,"first_signal_days")] += 1
            event_examples.append({"date":d,"split":split(d),"shock_threshold":sh,
                                   "volume_multiple":vm,"signals_that_day":n})
    rows=[]
    for period in ("train","development","validation","hold","new_rule_check"):
        for sh in SHOCKS:
            for vm in VOLUMES:
                rows.append({"period":period,"shock_threshold_soxx":sh,"volume_multiple":vm,
                             "sessions":len(by_split[period]),
                             "all_5m_signal_bars":counts[(period,sh,vm,"all_bars")],
                             "first_signal_days":counts[(period,sh,vm,"first_signal_days")]})
    with (RUN/"event_sample_counts.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with (RUN/"event_day_details.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(event_examples[0]));w.writeheader();w.writerows(event_examples)
    print(f"sessions={len(common)} per_split={ {k:len(v) for k,v in by_split.items()} }")
    for r in rows: print(r)


if __name__ == "__main__": main()
