# -*- coding: utf-8 -*-
"""Purged-train logistic target-first classifier on all SOXX 5-minute candidates."""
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
HORIZON, ALPHA, N_RANDOM, N_BOOT, SEED = 150, 10., 500, 10000, 17017
ENTRY_CUTOFF = -0.029550667221613855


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
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def distinct_train(events):
    by_time = defaultdict(list)
    for e in events: by_time[(e["date"], e["m"])].append(e)
    chosen, last_day, last_m = [], None, None
    for key in sorted(by_time):
        d, m = key
        if d != last_day or m - last_m >= HORIZON:
            chosen.extend(by_time[key]); last_day, last_m = d, m
    return chosen


def fit_logistic(X, y, alpha):
    X, med = S.medfill(np.asarray(X, float)); y = np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0); sd[sd < 1e-9] = 1.
    A = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    prior = float(np.clip(y.mean(), 1e-5, 1 - 1e-5))
    beta = np.zeros(A.shape[1]); beta[0] = math.log(prior / (1 - prior))
    penalty = np.eye(A.shape[1]) * alpha; penalty[0, 0] = 0.
    for _ in range(60):
        p = 1. / (1. + np.exp(-np.clip(A @ beta, -30, 30)))
        w = np.maximum(p * (1. - p), 1e-6)
        grad = A.T @ (p - y) + penalty @ beta
        hess = (A.T * w) @ A + penalty + np.eye(A.shape[1]) * 1e-8
        step = np.linalg.solve(hess, grad); beta -= step
        if np.linalg.norm(step) < 1e-7: break
    return (med, mu, sd, beta)


def predict_logistic(model, X):
    med, mu, sd, beta = model
    X, _ = S.medfill(np.asarray(X, float), med)
    A = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    return 1. / (1. + np.exp(-np.clip(A @ beta, -30, 30)))


def stats(trades):
    if not trades: return {"n": 0, "mean_R": 0., "sum_R": 0., "win": 0., "maxdd_R": 0.}
    rs = [t["R"] for t in trades]; eq = peak = 0.; dd = 0.
    for r in rs: eq += r; peak = max(peak, eq); dd = min(dd, eq - peak)
    return {"n": len(rs), "mean_R": statistics.mean(rs), "sum_R": sum(rs),
            "win": sum(r > 0 for r in rs) / len(rs), "maxdd_R": dd}


def baseline_first(base, selected, execmap):
    base_ids = {id(e) for e in base}
    added = [e for e in selected if id(e) not in base_ids]
    combined, btr, atr, rejected = S.portfolio_mix(base, added, execmap)
    return combined, btr, atr, rejected


def matched_controls(base, pool, actual_added, execmap):
    groups = defaultdict(int)
    for e in actual_added: groups[(e["side"], e["m"] // 30)] += 1
    base_ids = {id(e) for e in base}; candidates = defaultdict(list)
    for e in pool:
        if id(e) not in base_ids and execmap.get(id(e)) is not None:
            candidates[(e["side"], e["m"] // 30)].append(e)
    rng = random.Random(SEED); rows = []
    base_tr, _ = S.portfolio(base, execmap); base_sum = sum(t["R"] for t in base_tr)
    for rep in range(N_RANDOM):
        sample = []
        for g, n in groups.items():
            options = candidates[g]
            if options: sample.extend(rng.sample(options, min(n, len(options))))
        mixed, _, added, rejected = S.portfolio_mix(base, sample, execmap)
        rows.append({"rep": rep, "random_added_n": len(added), "random_added_sum_R": sum(t["R"] for t in added),
                     "random_delta_vs_baseline_R": sum(t["R"] for t in mixed) - base_sum,
                     "overlap_rejections": rejected})
    return rows


def bootstrap_delta(base_trades, combined, days):
    by_day = defaultdict(float); base_day = defaultdict(float)
    for t in combined: by_day[t["date"]] += t["R"]
    for t in base_trades: base_day[t["date"]] += t["R"]
    diffs = [by_day[d] - base_day[d] for d in days]
    rng = random.Random(SEED + 1); n = len(diffs); block = min(5, n); samples = []
    for _ in range(N_BOOT):
        values = []
        while len(values) < n:
            start = rng.randrange(n); values.extend(diffs[(start + k) % n] for k in range(block))
        samples.append(sum(values[:n]))
    samples.sort()
    return {"delta_q025_R": samples[int(.025 * (N_BOOT - 1))],
            "delta_q975_R": samples[int(.975 * (N_BOOT - 1))],
            "positive_share": sum(x > 0 for x in samples) / N_BOOT}


def main():
    sdays, _ = S.load("SOXX"); xdays, _ = S.load("SOXL")
    common = sorted(d for d in set(sdays) & set(xdays) if START <= d <= NEW_END)
    events, base_all, dropped = S.build_events(sdays, xdays, common)
    by_uid = defaultdict(list)
    for e in events:
        e["uid"] = f"{e['date'].isoformat()}_{e['m']}"; e["period"] = period(e["date"])
        by_uid[e["uid"]].append(e)
    for e in base_all: e["period"] = period(e["date"])
    execmap = {}
    for e in events + base_all: execmap[id(e)] = P.execute_big(e, xdays[e["date"]])
    all_train = [e for e in events if e["date"] <= TRAIN_END]
    train = distinct_train(all_train)
    train_y = np.asarray([int(execmap[id(e)] is not None and execmap[id(e)]["why"] == "target") for e in train], float)
    train_r = np.asarray([execmap[id(e)]["R"] if execmap[id(e)] else 0. for e in train], float)
    model = fit_logistic([e["f"] for e in train], train_y, ALPHA)
    mean_r1 = float(train_r[train_y == 1].mean()); mean_r0 = float(train_r[train_y == 0].mean())
    cutoff = -mean_r0 / (mean_r1 - mean_r0)
    ridge = S.fit_ridge(np.asarray([e["f"] for e in train], float), train_r, alpha=10.)

    probs, ridge_scores = {}, {}
    for uid, pair in by_uid.items():
        p = predict_logistic(model, [e["f"] for e in pair])
        r = S.predict(ridge, np.asarray([e["f"] for e in pair], float))
        probs[uid] = {id(e): float(v) for e, v in zip(pair, p)}
        ridge_scores[uid] = {id(e): float(v) for e, v in zip(pair, r)}

    bounds = {"development": (TRAIN_END, DEV_END), "validation": (DEV_END, VAL_END),
              "holdout": (VAL_END, HOLD_END), "exposed_new_dates_diagnostic": (HOLD_END, NEW_END)}
    metrics, controls, boots, predictions, trades_out, train_out = [], [], [], [], [], []
    for e in train:
        train_out.append({"date": e["date"], "minute_et": e["m"], "side": e["side"],
                          "target_first": int(execmap[id(e)] is not None and execmap[id(e)]["why"] == "target"),
                          "net_R": execmap[id(e)]["R"] if execmap[id(e)] else 0., "features": str(e["f"])})

    for uid, pair in by_uid.items():
        info = pair[0]
        for e in pair:
            t = execmap[id(e)]
            predictions.append({"uid": uid, "date": e["date"], "minute_et": e["m"], "period": e["period"],
                                "side": e["side"], "prob_target_first": probs[uid][id(e)],
                                "ridge_pred_R": ridge_scores[uid][id(e)],
                                "target_first": int(t is not None and t["why"] == "target"),
                                "realized_R": t["R"] if t else "", "exit_reason": t["why"] if t else "no_fill"})

    for name, (lo, hi) in bounds.items():
        pool = [e for e in events if lo < e["date"] <= hi]
        base = [e for e in base_all if lo < e["date"] <= hi]
        uids = sorted({e["uid"] for e in pool}, key=lambda u: (by_uid[u][0]["date"], by_uid[u][0]["m"]))
        logit_selected, ridge_selected = [], []
        for uid in uids:
            pair = by_uid[uid]
            chosen = max(pair, key=lambda e: (probs[uid][id(e)], e["side"] > 0))
            if probs[uid][id(chosen)] > cutoff: logit_selected.append(chosen)
            rchosen = max(pair, key=lambda e: (ridge_scores[uid][id(e)], e["side"] > 0))
            if ridge_scores[uid][id(rchosen)] >= ENTRY_CUTOFF: ridge_selected.append(rchosen)
        for policy, selected in (("logistic_break_even", logit_selected), ("purged_ridge_q50", ridge_selected)):
            combined, bmix, added, rejected = baseline_first(base, selected, execmap)
            standalone, _ = S.portfolio(selected, execmap); base_tr, _ = S.portfolio(base, execmap)
            ast, cst = stats(added), stats(combined)
            row = {"period": name, "policy": policy, "candidate_timestamps": len(uids),
                   "selected_timestamps": len(selected), "baseline_n": len(base_tr),
                   "baseline_sum_R": sum(t["R"] for t in base_tr),
                   "model_standalone_n": len(standalone), "model_standalone_sum_R": sum(t["R"] for t in standalone),
                   "baseline_retained_n": len(bmix), "added_n": ast["n"], "added_mean_R": ast["mean_R"],
                   "added_sum_R": ast["sum_R"], "added_target_first_n": sum(t["why"] == "target" for t in added),
                   "added_stop_n": sum(t["why"] == "stop" for t in added),
                   "added_time_n": sum(t["why"] == "time" for t in added),
                   "combined_sum_R": cst["sum_R"], "combined_delta_vs_2_R": cst["sum_R"] - sum(t["R"] for t in base_tr),
                   "combined_maxdd_R": cst["maxdd_R"], "overlap_rejections": rejected}
            metrics.append(row)
            for t in standalone: trades_out.append({"period": name, "policy": policy, **t})
            if policy == "logistic_break_even" and name in ("validation", "holdout"):
                if name == "holdout":
                    cr = matched_controls(base, pool, added, execmap); controls.extend({"period": name, **x} for x in cr)
                days = [d for d in common if lo < d <= hi]
                boots.append({"period": name, **bootstrap_delta(base_tr, combined, days)})

    params = [{"parameter": "purged_train_all_rows", "value": len(train)},
              {"parameter": "purged_train_timestamps", "value": len(train)//2},
              {"parameter": "target_first_train_rate", "value": float(train_y.mean())},
              {"parameter": "mean_R_target_first", "value": mean_r1},
              {"parameter": "mean_R_other", "value": mean_r0},
              {"parameter": "break_even_probability", "value": cutoff},
              {"parameter": "logistic_alpha", "value": ALPHA},
              {"parameter": "ridge_q50_cutoff", "value": ENTRY_CUTOFF}]
    params.extend({"parameter": f"logit_weight_{n}", "value": float(w)} for n, w in zip(S.FEATS, model[3][1:]))
    write_csv("metrics.csv", metrics); write_csv("matched_random_controls.csv", controls)
    write_csv("hold_block_bootstrap.csv", boots); write_csv("event_predictions.csv", predictions)
    write_csv("trade_detail.csv", trades_out); write_csv("purged_training_rows.csv", train_out)
    write_csv("model_parameters.csv", params)
    print(f"sessions={len(common)}; candidate_rows={len(events)}; baseline_events={len(base_all)}; dropped={dropped}; train_rows={len(train)}; train_timestamps={len(train)//2}; target_rate={train_y.mean():.4f}; class_means_R={mean_r1:.4f}/{mean_r0:.4f}; cutoff={cutoff:.8f}")
    for r in metrics: print("RESULT", r)
    if controls:
        deltas = [r["random_delta_vs_baseline_R"] for r in controls]
        hold = next(r for r in metrics if r["period"] == "holdout" and r["policy"] == "logistic_break_even")
        print(f"hold_random_controls={len(deltas)} median={statistics.median(deltas):.4f} q95={np.quantile(deltas,.95):.4f} share_ge_model={sum(x>=hold['combined_delta_vs_2_R'] for x in deltas)/len(deltas):.4f}")
    print("BOOTSTRAP", boots)


if __name__ == "__main__": main()
