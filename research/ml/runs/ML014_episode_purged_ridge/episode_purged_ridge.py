# -*- coding: utf-8 -*-
"""SOXX Ridge trained on non-overlapping same-day outcome episodes."""
import csv, random, statistics, sys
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
ENTRY_CUTOFF = -0.029550667221613855
QUANTILES = (0.80, 0.90, 0.95, 0.975)
RISK, TARGET = .025, .05
N_CONTROLS, N_BOOT, SEED = 500, 20000, 13013
EXTRA_FEATURES = ["dirret30", "dirret60", "dirret120", "eff30", "eff60", "eff120",
                  "pullback60", "range_expand_30v30"]


def write_csv(name, rows):
    if not rows:
        return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (RUN / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def extended_features(e, s5):
    i, side = e["i"], e["side"]
    closes = [b["c"] for b in s5]
    trs = []
    for j, b in enumerate(s5):
        prev = closes[j - 1] if j else b["o"]
        trs.append(max(b["h"] - b["l"], abs(b["h"] - prev), abs(b["l"] - prev)))
    extra = []
    for n in (6, 12, 24):
        if i - n < 0:
            extra.append(float("nan")); extra.append(float("nan")); continue
        extra.append(side * (closes[i] / closes[i - n] - 1))
        path = sum(abs(closes[j] / closes[j - 1] - 1) for j in range(i - n + 1, i + 1))
        extra.append(side * (closes[i] / closes[i - n] - 1) / path if path > 0 else float("nan"))
    if i >= 11:
        if side > 0:
            extreme = max(b["h"] for b in s5[i - 11:i + 1])
        else:
            extreme = min(b["l"] for b in s5[i - 11:i + 1])
        pullback = side * (closes[i] / extreme - 1)
    else:
        pullback = float("nan")
    extra.append(pullback)
    if i >= 11:
        recent, prior = sum(trs[i - 5:i + 1]), sum(trs[i - 11:i - 5])
        extra.append(recent / prior if prior > 0 else float("nan"))
    else:
        extra.append(float("nan"))
    return [*e["f"], *extra]


def stats(trades):
    if not trades:
        return {"n": 0, "win": 0., "mean_R": 0., "sum_R": 0., "mean_net_pct": 0.,
                "sum_net_pct": 0., "maxdd_R": 0., "target5_first_n": 0,
                "stop_first_n": 0, "time_exit_n": 0}
    rs = [t["R"] for t in trades]
    eq = peak = 0.; dd = 0.
    for r in rs:
        eq += r; peak = max(peak, eq); dd = min(dd, eq - peak)
    return {"n": len(trades), "win": sum(r > 0 for r in rs) / len(rs),
            "mean_R": statistics.mean(rs), "sum_R": sum(rs),
            "mean_net_pct": statistics.mean(t["net_pct"] for t in trades),
            "sum_net_pct": sum(t["net_pct"] for t in trades), "maxdd_R": dd,
            "target5_first_n": sum(t.get("why") == "target" for t in trades),
            "stop_first_n": sum(t.get("why") == "stop" for t in trades),
            "time_exit_n": sum(t.get("why") == "time" for t in trades)}


def baseline_first(base, selected, execmap):
    base_ids = {id(e) for e in base}
    added = [e for e in selected if id(e) not in base_ids]
    combined, btr, atr, rejected = S.portfolio_mix(base, added, execmap)
    return combined, btr, atr, rejected


def nonoverlap_training_events(events, horizon_minutes=150):
    """Select first candidate timestamp, then first timestamp >= one label horizon later.

    Keep both directional rows for each selected timestamp so the paired labels are
    trained on identical market contexts without overlapping forward windows.
    """
    by_time = defaultdict(list)
    for e in events:
        by_time[(e["date"], e["m"])].append(e)
    selected_times = []
    last_date, last_minute = None, None
    for d, minute in sorted(by_time):
        if d != last_date or minute - last_minute >= horizon_minutes:
            selected_times.append((d, minute))
            last_date, last_minute = d, minute
    return [e for key in selected_times for e in by_time[key]]


def controls(base, pool, actual_added, execmap, reps=N_CONTROLS):
    groups = defaultdict(int)
    for t in actual_added:
        groups[(t["side"], t["m"] // 30)] += 1
    by_group = defaultdict(list)
    base_ids = {id(e) for e in base}
    for e in pool:
        if id(e) not in base_ids and execmap.get(id(e)) is not None:
            by_group[(e["side"], e["m"] // 30)].append(e)
    rng = random.Random(SEED)
    rows = []
    for rep in range(reps):
        sample = []
        for group, count in groups.items():
            candidates = by_group[group]
            if candidates:
                sample.extend(rng.sample(candidates, min(count, len(candidates))))
        mixed, _, add_tr, rejected = S.portfolio_mix(base, sample, execmap)
        rows.append({"rep": rep, "filled_added": len(add_tr), "added_sum_R": sum(t["R"] for t in add_tr),
                     "combined_sum_R": sum(t["R"] for t in mixed), "overlap_rejections": rejected})
    return rows


def block_interval(base_trades, combined, days):
    by_day = defaultdict(float); by_base = defaultdict(float)
    for t in combined: by_day[t["date"]] += t["R"]
    for t in base_trades: by_base[t["date"]] += t["R"]
    diffs = [by_day[d] - by_base[d] for d in days]
    if not diffs:
        return {"delta_q025_R": 0., "delta_q975_R": 0., "positive_share": 0.}
    rng = random.Random(SEED + 1)
    n, block, vals = len(diffs), min(5, len(diffs)), []
    for _ in range(N_BOOT):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend(diffs[(start + k) % n] for k in range(block))
        vals.append(sum(sample[:n]))
    vals.sort()
    return {"delta_q025_R": vals[int(.025 * (N_BOOT - 1))],
            "delta_q975_R": vals[int(.975 * (N_BOOT - 1))],
            "positive_share": sum(v > 0 for v in vals) / N_BOOT}


def main():
    sdays, _ = S.load("SOXX")
    xdays, _ = S.load("SOXL")
    common = sorted(d for d in set(sdays) & set(xdays) if START <= d <= NEW_END)
    s5_by_day = {d: S.M.rth_5m(sdays[d], d) for d in common}
    events, base_all, dropped = S.build_events(sdays, xdays, common)
    train_all = [e for e in events if e["date"] <= TRAIN_END]
    train = nonoverlap_training_events(train_all)
    labels = {}
    for i, e in enumerate(events):
        t = P.execute_big(e, xdays[e["date"]])
        labels[id(e)] = t["R"] if t is not None else 0.
        if i and i % 10000 == 0:
            print(f"labeled {i}/{len(events)}", flush=True)

    x_legacy_train = np.asarray([e["f"] for e in train], float)
    y_train = np.asarray([labels[id(e)] for e in train], float)
    legacy_model = S.fit_ridge(x_legacy_train, y_train, alpha=10.)
    extended_train = []
    for e in train:
        extended_train.append(extended_features(e, s5_by_day[e["date"]]))
    extended_model = S.fit_ridge(np.asarray(extended_train, float), y_train, alpha=10.)
    feature_names = list(S.FEATS) + EXTRA_FEATURES
    parameter_rows = []
    for name, model in (("legacy18", legacy_model), ("extended26", extended_model)):
        for j, weight in enumerate(model[-1][-len(feature_names if name == "extended26" else S.FEATS):]):
            fname = (feature_names if name == "extended26" else S.FEATS)[j]
            parameter_rows.append({"model": name, "feature": fname, "ridge_weight": float(weight)})

    execmap = {id(e): P.execute_big(e, xdays[e["date"]]) for e in events + base_all}
    period_bounds = {
        "development": (TRAIN_END, DEV_END),
        "validation": (DEV_END, VAL_END),
        "holdout": (VAL_END, HOLD_END),
        "exposed_new_dates_diagnostic": (HOLD_END, NEW_END),
    }
    pool_by_period, base_by_period = {}, {}
    for period, (lo, hi) in period_bounds.items():
        pool = [e for e in events if lo < e["date"] <= hi]
        base = [e for e in base_all if lo < e["date"] <= hi]
        pool_by_period[period], base_by_period[period] = pool, base
    # Scores are computed from causally available SOXX features; each candidate is frozen from development only.
    scores_by_period = {}
    for period, pool in pool_by_period.items():
        matrix = np.asarray([extended_features(e, s5_by_day[e["date"]]) for e in pool], float)
        scores_by_period[period] = S.predict(extended_model, matrix) if len(pool) else np.array([])

    dev_pool, dev_scores = pool_by_period["development"], scores_by_period["development"]
    choices, threshold_rows = [], []
    for q in QUANTILES:
        cutoff = float(np.quantile(dev_scores, q))
        selected = [e for e, score in zip(dev_pool, dev_scores) if score >= cutoff]
        base = base_by_period["development"]
        combined, btr, atr, rejected = baseline_first(base, selected, execmap)
        ast = stats(atr)
        admissible = len(atr) >= 30 and ast["mean_R"] > 0
        choices.append((sum(t["R"] for t in atr) if admissible else -1e12, q, cutoff, admissible))
        threshold_rows.append({"quantile": q, "cutoff_EV_R": cutoff, "selected_events": len(selected),
                               "baseline_trades": len(btr), "added_trades": len(atr),
                               "added_mean_R": ast["mean_R"], "added_sum_R": ast["sum_R"],
                               "combined_sum_R": sum(t["R"] for t in combined),
                               "overlap_rejections": rejected, "admissible": int(admissible)})
    valid_choices = [x for x in choices if x[3]]
    if valid_choices:
        _, selected_q, selected_cut, _ = max(valid_choices, key=lambda x: x[0])
    else:
        selected_q, selected_cut = None, None

    periods_to_eval = list(period_bounds)
    metrics_rows, control_rows, control_summary, bootstrap_rows, score_rows = [], [], [], [], []
    selected_counts = {}
    for period in periods_to_eval:
        pool, base = pool_by_period[period], base_by_period[period]
        ext_scores = scores_by_period[period]
        legacy_scores = S.predict(legacy_model, np.asarray([e["f"] for e in pool], float)) if pool else []
        models_to_eval = [("legacy18_q50", [e for e, z in zip(pool, legacy_scores) if z >= ENTRY_CUTOFF], ENTRY_CUTOFF)]
        if selected_q is not None:
            ext_sel = [e for e, z in zip(pool, ext_scores) if z >= selected_cut]
            models_to_eval.append((f"extended26_q{selected_q:g}", ext_sel, selected_cut))
        else:
            ext_sel = []
        selected_counts[period] = len(ext_sel)
        base_tr, _ = S.portfolio(base, execmap)
        days = [d for d in common if period_bounds[period][0] < d <= period_bounds[period][1]]
        for model_name, selected, cut in models_to_eval:
            combined, bmix, atr, rejected = baseline_first(base, selected, execmap)
            standalone, _ = S.portfolio(selected, execmap)
            bst, ast, cst = stats(bmix), stats(atr), stats(combined)
            row = {"period": period, "model": model_name, "cutoff_EV_R": cut,
                   "selected_events": len(selected), "baseline_standalone_n": len(base_tr),
                   "baseline_standalone_sum_R": sum(t["R"] for t in base_tr),
                   **{f"model_{k}": v for k, v in stats(standalone).items()},
                   "combined_baseline_n": bst["n"], "combined_baseline_sum_R": bst["sum_R"],
                   "added_n": ast["n"], "added_mean_R": ast["mean_R"], "added_sum_R": ast["sum_R"],
                   "added_target5_first_n": ast["target5_first_n"],
                   "added_stop_first_n": ast["stop_first_n"], "added_time_exit_n": ast["time_exit_n"],
                   "combined_n": cst["n"], "combined_sum_R": cst["sum_R"],
                   "combined_delta_vs_2_R": cst["sum_R"] - sum(t["R"] for t in base_tr),
                   "combined_maxdd_R": cst["maxdd_R"], "overlap_rejections": rejected}
            metrics_rows.append(row)

            if model_name.startswith("extended26") and period in ("validation", "holdout"):
                controls_rep = controls(base, pool, atr, execmap)
                for c in controls_rep:
                    control_rows.append({"period": period, "model": model_name, **c})
                random_totals = [c["added_sum_R"] for c in controls_rep]
                control_summary.append({"period": period, "model": model_name,
                                        "target_added_n": len(atr), "replications": len(controls_rep),
                                        "random_median_added_sum_R": statistics.median(random_totals),
                                        "random_q95_added_sum_R": float(np.quantile(random_totals, .95)),
                                        "random_at_least_model_share": sum(x >= ast["sum_R"] for x in random_totals) / len(random_totals)})
                bootstrap_rows.append({"period": period, "model": model_name,
                                       **block_interval(base_tr, combined, days)})
                for e, score in zip(pool, ext_scores):
                    if score >= cut:
                        t = execmap.get(id(e))
                        score_rows.append({"date": e["date"], "minute_et": e["m"], "side": e["side"],
                                           "score_EV_R": score, "realized_R": t["R"] if t else None,
                                           "exit_reason": t["why"] if t else "no_fill"})

    write_csv("thresholds_dev.csv", threshold_rows)
    write_csv("portfolio_metrics.csv", metrics_rows)
    write_csv("matched_random_controls.csv", control_rows)
    write_csv("control_summary.csv", control_summary)
    write_csv("hold_block_bootstrap.csv", bootstrap_rows)
    write_csv("selected_scores.csv", score_rows)
    write_csv("model_parameters.csv", parameter_rows)
    print(f"sessions={len(common)} events={len(events)} baseline_events={len(base_all)} dropped={dropped}; train_all_rows={len(train_all)}; purged_train_rows={len(train)}; purged_timestamps={len(train)//2}")
    print(f"selected_q={selected_q}; cutoff={selected_cut}; dev/val/hold/new signals=" + "/".join(str(selected_counts[p]) for p in periods_to_eval))
    for row in metrics_rows:
        print("RESULT", row)
    print("CONTROLS", control_summary)
    print("BOOTSTRAP", bootstrap_rows)


if __name__ == "__main__":
    main()
