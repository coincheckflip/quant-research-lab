# -*- coding: utf-8 -*-
"""Frozen ML003 SOXX entry with a 50% +5% target and 3% runner trail."""
import csv, random, statistics, sys
from collections import defaultdict
from datetime import date, timedelta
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
DEV_END, VAL_END, HOLD_END = date(2026, 2, 27), date(2026, 6, 30), date(2026, 9, 22)
RISK, TARGET, COST, HORIZON, CLOSE_M = .025, .05, .0008, 150, 385
PARTIAL_FRAC, TRAIL = .50, .03
ENTRY_CUTOFF = -0.029550667221613855
SEED, BOOT_REPS = 11011, 20000


def execute_partial(e, bars):
    """Half exits at +5%; the remainder moves to BE then trails 3% from extremes."""
    t0 = S.utc(e["date"], e["m"])
    i0 = S.bar_idx(bars, t0)
    if i0 is None or bars[i0][0] >= S.utc(e["date"], 360):
        return None
    entry, side = bars[i0][1], e["side"]
    hard_stop = entry * (1 - side * RISK)
    target = entry * (1 + side * TARGET)
    t_end = min(bars[i0][0] + timedelta(minutes=HORIZON), S.utc(e["date"], CLOSE_M))
    partial_done = False
    realized_gross = 0.0
    runner_stop = hard_stop
    best = entry
    last = None
    exit_t = exit_px = None
    reason = "time"
    runner_gross = 0.0

    for j in range(i0, len(bars)):
        t, o, h, l, c, v = bars[j]
        if t >= t_end:
            break
        if not partial_done:
            stop_hit = (o <= hard_stop or l <= hard_stop) if side > 0 else (o >= hard_stop or h >= hard_stop)
            if stop_hit:
                exit_px = o if (o <= hard_stop if side > 0 else o >= hard_stop) else hard_stop
                exit_t, reason = t, "initial_stop"
                runner_gross = side * (exit_px / entry - 1)
                realized_gross = runner_gross
                break
            target_hit = (o >= target or h >= target) if side > 0 else (o <= target or l <= target)
            if target_hit:
                realized_gross = PARTIAL_FRAC * side * (target / entry - 1)
                partial_done = True
                best = target
                runner_stop = entry
                # Favorable target and new breakeven stop inside one minute are ambiguous.
                # Credit half at target and conservatively close the runner at breakeven.
                be_hit = (l <= entry) if side > 0 else (h >= entry)
                last = (t, c)
                if be_hit:
                    exit_t, exit_px, reason = t, entry, "target5_then_runner_be_same_bar"
                    runner_gross = 0.0
                    break
                continue
            last = (t, c)
            continue

        stop_hit = (o <= runner_stop or l <= runner_stop) if side > 0 else (o >= runner_stop or h >= runner_stop)
        if stop_hit:
            exit_px = o if (o <= runner_stop if side > 0 else o >= runner_stop) else runner_stop
            exit_t, reason = t, "runner_stop"
            runner_gross = (1 - PARTIAL_FRAC) * side * (exit_px / entry - 1)
            break
        last = (t, c)
        best = max(best, h) if side > 0 else min(best, l)
        trail_stop = best * (1 - TRAIL) if side > 0 else best * (1 + TRAIL)
        runner_stop = max(runner_stop, entry, trail_stop) if side > 0 else min(runner_stop, entry, trail_stop)

    if exit_t is None:
        if last is None:
            return None
        exit_t, exit_px = last
        if partial_done:
            runner_gross = (1 - PARTIAL_FRAC) * side * (exit_px / entry - 1)
            reason = "partial_then_time"
        else:
            realized_gross = side * (exit_px / entry - 1)
            reason = "time"
    gross = realized_gross + runner_gross if partial_done else realized_gross
    net = gross - COST
    return {"date": e["date"], "m": e["m"], "side": side, "entry": entry,
            "exit": exit_px, "entry_t": bars[i0][0], "exit_t": exit_t,
            "gross_pct": gross, "net_pct": net, "R": net / RISK,
            "why": reason, "partial_done": int(partial_done), "runner_gross_pct": runner_gross}


def stats(trades):
    if not trades:
        return {"n": 0, "win": 0., "mean_R": 0., "sum_R": 0., "mean_net_pct": 0., "sum_net_pct": 0.,
                "maxdd_R": 0., "partial_n": 0, "runner_stop_n": 0, "full_target_n": 0}
    rs = [t["R"] for t in trades]
    eq = peak = 0.; dd = 0.
    for x in rs:
        eq += x; peak = max(peak, eq); dd = min(dd, eq - peak)
    return {"n": len(trades), "win": sum(x > 0 for x in rs) / len(rs),
            "mean_R": statistics.mean(rs), "sum_R": sum(rs),
            "mean_net_pct": statistics.mean(t["net_pct"] for t in trades),
            "sum_net_pct": sum(t["net_pct"] for t in trades), "maxdd_R": dd,
            "partial_n": sum(t.get("partial_done", 0) for t in trades),
            "runner_stop_n": sum(t.get("why") == "runner_stop" for t in trades),
            "full_target_n": sum(t.get("why") == "target" for t in trades)}


def block_delta(baseline, combined, days, reps=BOOT_REPS, seed=SEED):
    b, c = defaultdict(float), defaultdict(float)
    for t in baseline: b[t["date"]] += t["R"]
    for t in combined: c[t["date"]] += t["R"]
    diffs = [c[d] - b[d] for d in days]
    if not diffs: return {"delta_q025_R": 0., "delta_q975_R": 0., "delta_positive_share": 0.}
    rng = random.Random(seed)
    n, block, vals = len(diffs), min(5, len(diffs)), []
    for _ in range(reps):
        sample = []
        while len(sample) < n:
            st = rng.randrange(n)
            sample.extend(diffs[(st + k) % n] for k in range(block))
        vals.append(sum(sample[:n]))
    vals.sort()
    return {"delta_q025_R": vals[int(.025 * (reps - 1))],
            "delta_q975_R": vals[int(.975 * (reps - 1))],
            "delta_positive_share": sum(x > 0 for x in vals) / reps}


def write_csv(name, rows):
    if not rows: return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (RUN / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def main():
    sdays, _ = S.load("SOXX")
    xdays, _ = S.load("SOXL")
    common = sorted(d for d in set(sdays) & set(xdays) if START <= d <= HOLD_END)
    events, base_all, dropped = S.build_events(sdays, xdays, common)
    train = [e for e in events if e["date"] <= TRAIN_END]
    train_y = []
    for e in train:
        tr = P.execute_big(e, xdays[e["date"]])
        train_y.append(tr["R"] if tr else 0.)
    model = S.fit_ridge(np.asarray([e["f"] for e in train], float), np.asarray(train_y), alpha=10.)

    bounds = {"development": (TRAIN_END, DEV_END), "validation": (DEV_END, VAL_END), "holdout": (VAL_END, HOLD_END)}
    selected = {}
    for p, (lo, hi) in bounds.items():
        candidates = [e for e in events if lo < e["date"] <= hi]
        scores = S.predict(model, np.asarray([e["f"] for e in candidates], float))
        selected[p] = [e for e, score in zip(candidates, scores) if score >= ENTRY_CUTOFF]

    fixed_map, partial_map = {}, {}
    for e in events:
        b1 = xdays[e["date"]]
        fixed_map[id(e)] = P.execute_big(e, b1)
        partial_map[id(e)] = execute_partial(e, b1)
    for e in base_all:
        b1 = xdays[e["date"]]
        fixed_map[id(e)] = P.execute_big(e, b1)
        partial_map[id(e)] = execute_partial(e, b1)

    metric_rows, trades_out, paired_rows, bootstrap_rows, event_rows, event_metric_rows = [], [], [], [], [], []
    for p, (lo, hi) in bounds.items():
        ml = selected[p]
        base = [e for e in base_all if lo < e["date"] <= hi]
        ev_fixed = [fixed_map[id(e)] for e in ml if fixed_map[id(e)] is not None]
        ev_partial = [partial_map[id(e)] for e in ml if partial_map[id(e)] is not None]
        fixed_by_key = {(t["date"], t["m"], t["side"]): t for t in ev_fixed}
        partial_by_key = {(t["date"], t["m"], t["side"]): t for t in ev_partial}
        paired_diffs = []
        for key in fixed_by_key.keys() & partial_by_key.keys():
            a, b = fixed_by_key[key], partial_by_key[key]
            paired_diffs.append(b["R"] - a["R"])
            event_rows.append({"period": p, "date": key[0], "m": key[1], "side": key[2],
                               "target5_R": a["R"], "runner_R": b["R"], "runner_minus_target5_R": b["R"] - a["R"],
                               "target5_reason": a.get("why"), "runner_reason": b.get("why"),
                               "runner_partial_done": b.get("partial_done", 0),
                               "runner_component_pct": b.get("runner_gross_pct", 0.) * 100})
        event_metric_rows.append({"period": p, "evaluation": "counterfactual_selected_events_without_position_constraints",
                                  "paired_events": len(paired_diffs),
                                  "target5_mean_R": statistics.mean([fixed_by_key[k]["R"] for k in fixed_by_key.keys() & partial_by_key.keys()]) if paired_diffs else 0.,
                                  "target5_sum_R": sum(fixed_by_key[k]["R"] for k in fixed_by_key.keys() & partial_by_key.keys()),
                                  "runner_mean_R": statistics.mean([partial_by_key[k]["R"] for k in fixed_by_key.keys() & partial_by_key.keys()]) if paired_diffs else 0.,
                                  "runner_sum_R": sum(partial_by_key[k]["R"] for k in fixed_by_key.keys() & partial_by_key.keys()),
                                  "paired_mean_difference_R": statistics.mean(paired_diffs) if paired_diffs else 0.,
                                  "paired_sum_difference_R": sum(paired_diffs),
                                  "partial_target_count": sum(partial_by_key[k].get("partial_done", 0) for k in fixed_by_key.keys() & partial_by_key.keys())})
        for policy, exec_map in (("target5", fixed_map), ("half5_runner3", partial_map)):
            ml_tr, _ = S.portfolio(ml, exec_map)
            base_tr, _ = S.portfolio(base, exec_map)
            add = [e for e in ml if id(e) not in {id(x) for x in base}]
            combined, base_mix, add_mix, rejected = S.portfolio_mix(base, add, exec_map)
            metric_rows.append({"period": p, "policy": policy, "entry_cutoff": ENTRY_CUTOFF,
                                "selected_events": len(ml), "baseline_trades": len(base_tr),
                                **{f"ml_{k}": v for k, v in stats(ml_tr).items()},
                                "baseline_sum_R": sum(t["R"] for t in base_tr),
                                "baseline_partial_n": stats(base_tr)["partial_n"],
                                "baseline_retained_n": len(base_mix), "incremental_n": len(add_mix),
                                "incremental_sum_R": sum(t["R"] for t in add_mix),
                                "combined_n": len(combined), "combined_sum_R": sum(t["R"] for t in combined),
                                "combined_delta_vs_2_R": sum(t["R"] for t in combined) - sum(t["R"] for t in base_tr),
                                "combined_maxdd_R": stats(combined)["maxdd_R"], "overlap_rejections": rejected})
            for kind, tr_list in (("ml", ml_tr), ("baseline_2", base_tr), ("combined", combined)):
                for t in tr_list:
                    trades_out.append({"period": p, "policy": policy, "kind": kind, **t})
            if policy == "half5_runner3":
                lo_days = [d for d in common if lo < d <= hi]
                bootstrap_rows.append({"period": p, "policy": policy, "baseline_trades": len(base_tr),
                                       "combined_trades": len(combined), **block_delta(base_tr, combined, lo_days)})
        fixed = next(r for r in metric_rows if r["period"] == p and r["policy"] == "target5")
        partial = next(r for r in metric_rows if r["period"] == p and r["policy"] == "half5_runner3")
        paired_rows.append({"period": p, "target5_ml_n": fixed["ml_n"], "runner_ml_n": partial["ml_n"],
                            "target5_ml_sum_R": fixed["ml_sum_R"], "runner_ml_sum_R": partial["ml_sum_R"],
                            "runner_minus_target5_ml_R": partial["ml_sum_R"] - fixed["ml_sum_R"],
                            "target5_2_sum_R": fixed["baseline_sum_R"], "runner_2_sum_R": partial["baseline_sum_R"],
                            "runner_minus_target5_2_R": partial["baseline_sum_R"] - fixed["baseline_sum_R"]})

    write_csv("exit_metrics.csv", metric_rows)
    write_csv("trade_detail.csv", trades_out)
    write_csv("paired_exit_comparison.csv", paired_rows)
    write_csv("combined_delta_bootstrap.csv", bootstrap_rows)
    write_csv("selected_event_outcomes.csv", event_rows)
    write_csv("event_level_exit_metrics.csv", event_metric_rows)
    print(f"sessions={len(common)} events={len(events)} baseline_events={len(base_all)} dropped={dropped}; train={len(train)}")
    print(f"selected dev/val/hold={len(selected['development'])}/{len(selected['validation'])}/{len(selected['holdout'])}; cutoff={ENTRY_CUTOFF:.10f}")
    for row in metric_rows: print(row)
    for row in paired_rows: print("paired", row)
    for row in event_metric_rows: print("counterfactual", row)
    for row in bootstrap_rows: print("bootstrap", row)


if __name__ == "__main__": main()
