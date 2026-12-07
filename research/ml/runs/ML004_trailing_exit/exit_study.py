# -*- coding: utf-8 -*-
"""Frozen ridge entry, predeclared trailing exits, chronological evaluation."""
import csv, math, random, statistics, sys, time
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

START = date(2024, 10, 3)
TRAIN_END = date(2025, 9, 30)
DEV_END = date(2026, 2, 27)
VAL_END = date(2026, 6, 30)
HOLD_END = date(2026, 9, 22)
RISK, TARGET, COST, HORIZON, CLOSE_M = .025, .05, .0008, 150, 385
Q = .50
ENTRY_CUTOFF = -0.029550667221613855  # frozen ML003 ridge q50 cutoff
POLICIES = {
    "target5": (None, .05),
    "be2_target5": (0.0, .05),
    "trail1p5_at2": (.015, None),
    "trail2_at2": (.020, None),
    "trail3_at2": (.030, None),
}


def trade(e, bars, trail_dist, target_pct):
    t0 = S.utc(e["date"], e["m"])
    i0 = S.bar_idx(bars, t0)
    if i0 is None or bars[i0][0] >= S.utc(e["date"], 360):
        return None
    entry = bars[i0][1]
    side = e["side"]
    hard_stop = entry * (1 - side * RISK)
    stop = hard_stop
    target = entry * (1 + side * target_pct) if target_pct else None
    t_end = min(bars[i0][0] + timedelta(minutes=HORIZON), S.utc(e["date"], CLOSE_M))
    best = entry
    trail_active = False
    last = None
    exit_px = exit_t = None
    reason = "time"
    for j in range(i0, len(bars)):
        t, o, h, l, c, v = bars[j]
        if t >= t_end:
            break
        # Existing stop is checked before updating it with this completed bar.
        stop_hit = (o <= stop or l <= stop) if side > 0 else (o >= stop or h >= stop)
        if stop_hit:
            if side > 0:
                exit_px = o if o <= stop else stop
            else:
                exit_px = o if o >= stop else stop
            exit_t, reason = t, "trail" if trail_active else "stop"
            break
        if target is not None:
            target_hit = (o >= target or h >= target) if side > 0 else (o <= target or l <= target)
            if target_hit:
                exit_px, exit_t, reason = target, t, "target"
                break
        last = (t, c)
        # Activation is based on a completed close; only later bars can hit the new stop.
        favorable_close = side * (c / entry - 1)
        if trail_dist is not None and not trail_active and favorable_close >= .02:
            trail_active = True
        if side > 0:
            best = max(best, h)
            if trail_active:
                next_stop = entry if trail_dist == 0 else best * (1 - trail_dist)
                stop = max(stop, hard_stop, next_stop)
        else:
            best = min(best, l)
            if trail_active:
                next_stop = entry if trail_dist == 0 else best * (1 + trail_dist)
                stop = min(stop, hard_stop, next_stop)
    if exit_px is None:
        if last is None:
            return None
        exit_t, exit_px = last
    gross = side * (exit_px / entry - 1)
    net = gross - COST
    return {"date": e["date"], "m": e["m"], "side": side, "entry": entry,
            "exit": exit_px, "entry_t": bars[i0][0], "exit_t": exit_t,
            "gross_pct": gross, "net_pct": net, "R": net / RISK,
            "sd": RISK, "why": reason}


def stats(trades):
    if not trades:
        return {"n": 0, "win": 0., "mean_R": 0., "sum_R": 0., "maxdd_R": 0.}
    rs = [t["R"] for t in trades]
    eq = peak = 0.; dd = 0.
    for x in rs:
        eq += x; peak = max(peak, eq); dd = min(dd, eq - peak)
    return {"n": len(rs), "win": sum(x > 0 for x in rs) / len(rs),
            "mean_R": statistics.mean(rs), "sum_R": sum(rs), "maxdd_R": dd,
            "mean_net_pct": statistics.mean(t["net_pct"] for t in trades),
            "sum_net_pct": sum(t["net_pct"] for t in trades)}


def block_interval(baseline, combined, days, seed=44017, reps=20000):
    b, c = {}, {}
    for t in baseline:
        b[t["date"]] = b.get(t["date"], 0.) + t["R"]
    for t in combined:
        c[t["date"]] = c.get(t["date"], 0.) + t["R"]
    diff = [c.get(d, 0.) - b.get(d, 0.) for d in days]
    if not diff:
        return {"diff_q025_R": 0., "diff_q975_R": 0., "p_diff_positive": 0.}
    rng = random.Random(seed)
    n, block, samples = len(diff), min(5, len(diff)), []
    for _ in range(reps):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend(diff[(start + j) % n] for j in range(block))
        samples.append(sum(sample[:n]))
    samples.sort()
    return {"diff_q025_R": samples[int(.025 * (reps - 1))],
            "diff_q975_R": samples[int(.975 * (reps - 1))],
            "p_diff_positive": sum(x > 0 for x in samples) / reps}


def write_csv(name, rows):
    if not rows:
        return
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (RUN / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def main():
    started = time.time()
    sdays, _ = S.load("SOXX")
    xdays, _ = S.load("SOXL")
    common = sorted(d for d in set(sdays) & set(xdays) if START <= d <= HOLD_END)
    events, base_all, dropped = S.build_events(sdays, xdays, common)
    train = [e for e in events if e["date"] <= TRAIN_END]
    dev = [e for e in events if TRAIN_END < e["date"] <= DEV_END]
    valid = [e for e in events if DEV_END < e["date"] <= VAL_END]
    hold = [e for e in events if VAL_END < e["date"] <= HOLD_END]
    train_y = []
    for e in train:
        tr = P.execute_big(e, xdays[e["date"]])
        train_y.append(tr["R"] if tr else 0.)
    model = S.fit_ridge(np.asarray([e["f"] for e in train], float), np.asarray(train_y), alpha=10.)
    cutoff = ENTRY_CUTOFF
    dev_scores = S.predict(model, np.asarray([e["f"] for e in dev], float))
    selected = {
        "dev": [e for e, p in zip(dev, dev_scores) if p >= cutoff],
        "validation": [e for e, p in zip(valid, S.predict(model, np.asarray([e["f"] for e in valid], float))) if p >= cutoff],
        "hold": [e for e, p in zip(hold, S.predict(model, np.asarray([e["f"] for e in hold], float))) if p >= cutoff],
    }
    baselines = {
        "dev": [e for e in base_all if TRAIN_END < e["date"] <= DEV_END],
        "validation": [e for e in base_all if DEV_END < e["date"] <= VAL_END],
        "hold": [e for e in base_all if VAL_END < e["date"] <= HOLD_END],
    }
    period_events = {
        "development": (selected["dev"], baselines["dev"]),
        "validation": (selected["validation"], baselines["validation"]),
        "hold": (selected["hold"], baselines["hold"]),
    }
    results, details, parameters, bootstraps, combined_details = [], [], [], [], []
    for name, (trail_dist, target_pct) in POLICIES.items():
        exec_map = {}
        all_eval_baseline, all_eval_combined = [], []
        for e in events:
            exec_map[id(e)] = trade(e, xdays[e["date"]], trail_dist, target_pct)
        dev_entries, dev_base = period_events["development"]
        for period, (candidates, base) in period_events.items():
            tr, _ = S.portfolio(candidates, exec_map)
            btr, _ = S.portfolio(base, exec_map)
            mix, base_mix, add_mix, rej = S.portfolio_mix(base, [e for e in candidates if id(e) not in {id(x) for x in base}], exec_map)
            all_eval_baseline.extend(btr)
            all_eval_combined.extend(mix)
            results.append({"period": period, "policy": name, "entry_cutoff": cutoff,
                            **{f"ml_{k}": v for k, v in stats(tr).items()},
                            "baseline_n": len(btr), "baseline_sum_R": sum(t["R"] for t in btr),
                            "baseline_retained_n": len(base_mix), "baseline_retained_sum_R": sum(t["R"] for t in base_mix),
                            "incremental_n": len(add_mix), "incremental_mean_R": stats(add_mix)["mean_R"],
                            "incremental_sum_R": sum(t["R"] for t in add_mix),
                            "combined_n": len(mix), "combined_sum_R": sum(t["R"] for t in mix),
                            "combined_maxdd_R": stats(mix)["maxdd_R"], "overlap_rejections": rej})
            for t in tr:
                details.append({"period": period, "policy": name, "date": t["date"], "m": t["m"],
                                "side": t["side"], "R": t["R"], "net_pct": t["net_pct"], "exit_reason": t["why"]})
            for t in mix:
                combined_details.append({"period": period, "policy": name, "kind": t["kind"],
                                         "date": t["date"], "m": t["m"], "side": t["side"],
                                         "R": t["R"], "net_pct": t["net_pct"], "exit_reason": t["why"]})
            lo, hi = ((TRAIN_END + timedelta(days=1), DEV_END) if period == "development" else
                      (DEV_END + timedelta(days=1), VAL_END) if period == "validation" else
                      (VAL_END + timedelta(days=1), HOLD_END))
            days = [d for d in common if lo <= d <= hi]
            bootstraps.append({"period": period, "policy": name, "days": len(days),
                               **block_interval(btr, mix, days)})
        parameters.append({"policy": name, "trail_distance": trail_dist, "fixed_target": target_pct,
                           "activation_close_move": .02, "hard_stop": RISK, "horizon_min": HORIZON})
        all_days = [d for d in common if TRAIN_END < d <= HOLD_END]
        bootstraps.append({"period": "all_eval", "policy": name, "days": len(all_days),
                           **block_interval(all_eval_baseline, all_eval_combined, all_days)})
    dev_rows = [r for r in results if r["period"] == "development"]
    eligible = [r for r in dev_rows if r["ml_n"] >= 30 and r["ml_mean_R"] > 0]
    ranked = sorted(dev_rows, key=lambda r: (r["ml_mean_R"], r["ml_sum_R"]), reverse=True)
    frozen = max(eligible, key=lambda r: (r["ml_mean_R"], r["ml_sum_R"]))["policy"] if eligible else "NONE"
    for r in results:
        r["development_gate_pass"] = int(r["policy"] in {x["policy"] for x in eligible})
        r["selected_by_development"] = int(r["policy"] == frozen)
    write_csv("exit_metrics.csv", results)
    write_csv("trade_detail.csv", details)
    write_csv("exit_grid.csv", parameters)
    write_csv("baseline_combined_trades.csv", combined_details)
    write_csv("baseline_difference_bootstrap.csv", bootstraps)
    print(f"sessions={len(common)} candidates={len(events)} baseline={len(base_all)} dropped={dropped}")
    print(f"train/dev/validation/hold={len(train)}/{len(dev)}/{len(valid)}/{len(hold)}; cutoff={cutoff:.8f}; frozen={frozen}")
    for r in results:
        if r["period"] in ("development", "validation", "hold"):
            print(r)
    print(f"completed in {time.time()-started:.1f}s")


if __name__ == "__main__":
    main()
