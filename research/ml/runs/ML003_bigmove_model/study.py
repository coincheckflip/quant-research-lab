# -*- coding: utf-8 -*-
"""Isolated chronological ML study for fixed +5% / -2.5% SOXL move capture."""
from __future__ import annotations

import csv
import math
import random
import statistics
import sys
import time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

RUN = Path(__file__).resolve().parent
ROOT = RUN.parents[3]
ML001 = ROOT / "research" / "ml" / "runs" / "ML001_entrysearch"
sys.path.insert(0, str(ML001))
import search as S  # read-only data and feature builder

OUT = RUN
TRAIN_END = date(2025, 9, 30)
DEV_END = date(2026, 6, 30)
HOLD_END = date(2026, 9, 22)
START = date(2024, 10, 3)
RISK, TARGET, HORIZON, COST, CLOSE_M = 0.025, 0.05, 150, 0.0008, 385
QUANTILES = (0.50, 0.60, 0.70, 0.80, 0.90)
SEED, N_CONTROLS, N_BOOT = 203171, 500, 20000


def execute_big(e, b1):
    """Next-minute market entry, fixed bracket; returns a complete net trade."""
    t0 = S.utc(e["date"], e["m"])
    i0 = S.bar_idx(b1, t0)
    if i0 is None or b1[i0][0] >= S.utc(e["date"], 360):
        return None
    entry = b1[i0][1]
    side = e["side"]
    stop = entry * (1 - side * RISK)
    target = entry * (1 + side * TARGET)
    t_end = min(b1[i0][0] + timedelta(minutes=HORIZON), S.utc(e["date"], CLOSE_M))
    last = None
    exit_px = exit_t = None
    why = "time"
    for j in range(i0, len(b1)):
        t, o, h, l, c, v = b1[j]
        if t >= t_end:
            break
        stop_hit = l <= stop if side > 0 else h >= stop
        target_hit = h >= target if side > 0 else l <= target
        if stop_hit:  # conservative order if both barriers touch in the same minute
            exit_px = min(o, stop) if side > 0 else max(o, stop)
            exit_t, why = t, "stop"
            break
        if target_hit:
            exit_px, exit_t, why = target, t, "target"
            break
        last = (t, c)
    if exit_px is None:
        if last is None:
            return None
        exit_t, exit_px = last
    gross = side * (exit_px / entry - 1)
    net = gross - COST
    return {"date": e["date"], "m": e["m"], "side": side, "entry": entry,
            "exit": exit_px, "entry_t": b1[i0][0], "exit_t": exit_t,
            "gross_pct": gross, "net_pct": net, "R": net / RISK,
            "sd": RISK, "why": why, "target_first": int(why == "target")}


def fit_logistic_move(X, move_first, net_r, alpha=10.0):
    """L2 logistic target-first probability, converted to expected net R."""
    X, med = S.medfill(X)
    mu, sd = X.mean(0), X.std(0)
    sd[sd < 1e-9] = 1
    Z = (X - mu) / sd
    A = np.column_stack([np.ones(len(Z)), Z])
    target = np.asarray(move_first, float)
    beta = np.zeros(A.shape[1])
    prior = float(np.clip(target.mean(), 1e-5, 1 - 1e-5))
    beta[0] = math.log(prior / (1 - prior))
    penalty = np.eye(A.shape[1]) * alpha
    penalty[0, 0] = 0
    for _ in range(60):
        z = np.clip(A @ beta, -30, 30)
        p = 1 / (1 + np.exp(-z))
        w = np.maximum(p * (1 - p), 1e-6)
        grad = A.T @ (p - target) + penalty @ beta
        hess = (A.T * w) @ A + penalty + np.eye(A.shape[1]) * 1e-8
        step = np.linalg.solve(hess, grad)
        beta -= step
        if np.linalg.norm(step) < 1e-7:
            break
    pos = float(np.mean(np.asarray(net_r)[target == 1])) if np.any(target == 1) else 0.0
    neg = float(np.mean(np.asarray(net_r)[target == 0])) if np.any(target == 0) else 0.0
    return ("logistic_move_ev", med, mu, sd, beta, pos, neg)


def predict_logistic_move(model, X):
    _, med, mu, sd, beta, pos, neg = model
    X, _ = S.medfill(X, med)
    z = np.column_stack([np.ones(len(X)), (X - mu) / sd]) @ beta
    p = 1 / (1 + np.exp(-np.clip(z, -30, 30)))
    return p * pos + (1 - p) * neg, p


def model_scores(name, model, X):
    if name == "ridge":
        return S.predict(model, X), None
    if name == "logistic_move_ev":
        return predict_logistic_move(model, X)
    return S.pred_tree(model, X), None


def stat_row(trades):
    if not trades:
        return {"n": 0, "win": 0.0, "mean_R": 0.0, "sum_R": 0.0,
                "mean_net_pct": 0.0, "sum_net_pct": 0.0, "maxdd_R": 0.0}
    rs = [t["R"] for t in trades]
    net = [t["net_pct"] for t in trades]
    eq = peak = 0.0
    dd = 0.0
    for r in rs:
        eq += r
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    return {"n": len(trades), "win": sum(r > 0 for r in rs) / len(rs),
            "mean_R": statistics.mean(rs), "sum_R": sum(rs),
            "mean_net_pct": statistics.mean(net), "sum_net_pct": sum(net), "maxdd_R": dd}


def write_csv(name, rows):
    if not rows:
        return
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with (OUT / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def select_eval(events, predictions, exec_map, base_events, quantile):
    cut = float(np.quantile(predictions, quantile))
    selected = [e for e, p in zip(events, predictions) if p >= cut]
    selected_ids = {id(e) for e in selected}
    base_ids = {id(e) for e in base_events}
    added = [e for e in selected if id(e) not in base_ids]
    base_only, _ = S.portfolio(base_events, exec_map)
    combined, base_tr, add_tr, rejected = S.portfolio_mix(base_events, added, exec_map)
    return {"cut": cut, "selected": selected, "added": added,
            "base_only": base_only, "combined": combined, "base_tr": base_tr,
            "add_tr": add_tr, "rejected": rejected}


def daily_block_interval(baseline, combined, days):
    b = defaultdict(float)
    c = defaultdict(float)
    for t in baseline:
        b[t["date"]] += t["R"]
    for t in combined:
        c[t["date"]] += t["R"]
    diffs = [c[d] - b[d] for d in days]
    if not diffs:
        return {"q025": 0.0, "q975": 0.0, "p_positive": 0.0}
    rng = random.Random(SEED)
    n, block, vals = len(diffs), min(5, len(diffs)), []
    for _ in range(N_BOOT):
        sample = []
        while len(sample) < n:
            st = rng.randrange(n)
            sample.extend(diffs[(st + j) % n] for j in range(block))
        vals.append(sum(sample[:n]))
    vals.sort()
    return {"q025": vals[int(.025 * (N_BOOT - 1))],
            "q975": vals[int(.975 * (N_BOOT - 1))],
            "p_positive": sum(v > 0 for v in vals) / N_BOOT}


def matched_controls(base, pool, add_trades, exec_map):
    groups = defaultdict(int)
    for t in add_trades:
        groups[(t["side"], t["m"] // 30)] += 1
    by_group = defaultdict(list)
    for e in pool:
        by_group[(e["side"], e["m"] // 30)].append(e)
    rng = random.Random(SEED)
    rows = []
    for rep in range(N_CONTROLS):
        sample = []
        for k, n in groups.items():
            candidates = by_group[k]
            if candidates:
                sample.extend(rng.sample(candidates, min(n, len(candidates))))
        _, _, tr, rejected = S.portfolio_mix(base, sample, exec_map)
        rows.append({"rep": rep, "trades": len(tr), "sum_R": sum(t["R"] for t in tr),
                     "mean_R": statistics.mean([t["R"] for t in tr]) if tr else 0.0,
                     "rejected": rejected})
    return rows


def main():
    started = time.time()
    sdays, sd = S.load("SOXX")
    xdays, xd = S.load("SOXL")
    common = sorted(d for d in set(sd) & set(xd) if START <= d <= HOLD_END)
    events, base_all, dropped = S.build_events(sdays, xdays, common)
    print(f"sessions={len(common)} events={len(events)} baseline_events={len(base_all)} dropped={dropped}", flush=True)

    exec_map, outcomes = {}, []
    for n, e in enumerate(events):
        tr = execute_big(e, xdays[e["date"]])
        if tr is None:
            continue
        exec_map[id(e)] = tr
        e["label_R"] = tr["R"]
        e["target_first"] = tr["target_first"]
        e["label_reason"] = tr["why"]
        outcomes.append(tr)
        if n and n % 5000 == 0:
            print(f"simulated {n}/{len(events)}", flush=True)
    valid = [e for e in events if id(e) in exec_map]
    train = [e for e in valid if e["date"] <= TRAIN_END]
    dev = [e for e in valid if TRAIN_END < e["date"] <= DEV_END]
    hold = [e for e in valid if DEV_END < e["date"] <= HOLD_END]
    print(f"labels train/dev/hold={len(train)}/{len(dev)}/{len(hold)}; elapsed={time.time()-started:.1f}s", flush=True)

    Xtr = np.asarray([e["f"] for e in train], float)
    ytr = np.asarray([e["label_R"] for e in train], float)
    wintr = np.asarray([e["target_first"] for e in train], int)
    models = {
        "ridge": S.fit_ridge(Xtr, ytr, alpha=10.0),
        "logistic_move_ev": fit_logistic_move(Xtr, wintr, ytr, alpha=10.0),
        "tree_d2": S.fit_tree(Xtr, ytr, max_depth=2),
    }
    baseline_metrics, threshold_rows, result_rows = [], [], []
    score_rows, control_summary, bootstrap_rows, params = [], [], [], []

    base_by = {
        "dev": [e for e in base_all if TRAIN_END < e["date"] <= DEV_END],
        "hold": [e for e in base_all if DEV_END < e["date"] <= HOLD_END],
        "full": [e for e in base_all if TRAIN_END < e["date"] <= HOLD_END],
    }
    for period, bes in base_by.items():
        tr, _ = S.portfolio(bes, exec_map)
        baseline_metrics.append({"period": period, "model": "baseline_2_same_bracket", **stat_row(tr)})

    frozen = {}
    for name, model in models.items():
        pdv, pclass_dev = model_scores(name, model, np.asarray([e["f"] for e in dev], float))
        choices = []
        bdev = base_by["dev"]
        for q in QUANTILES:
            ev = select_eval(dev, pdv, exec_map, bdev, q)
            s_add = stat_row(ev["add_tr"])
            row = {"model": name, "quantile": q, "cutoff_EV_R": ev["cut"],
                   "selected_events": len(ev["selected"]), "baseline_trades": len(ev["base_tr"]),
                   "added_trades": len(ev["add_tr"]), "overlap_rejections": ev["rejected"],
                   **{f"added_{k}": v for k, v in s_add.items()},
                   "combined_trades": len(ev["combined"]),
                   "combined_sum_R": sum(t["R"] for t in ev["combined"]),
                   "baseline_sum_R": sum(t["R"] for t in ev["base_tr"])}
            threshold_rows.append(row)
            admissible = len(ev["add_tr"]) >= 20 and s_add["mean_R"] > 0
            choices.append((s_add["sum_R"] if admissible else -1e12, q, ev["cut"], ev))
        best = max(choices, key=lambda z: z[0])
        if best[0] <= -1e11:
            # No quantile met the minimum discovery trade count and positive mean-R rule.
            _, q, cut, dev_eval = max(choices, key=lambda z: len(z[3]["add_tr"]))
            pass_dev_gate = False
        else:
            _, q, cut, dev_eval = best
            pass_dev_gate = True
        frozen[name] = (q, cut, pass_dev_gate)

        ph, pclass_hold = model_scores(name, model, np.asarray([e["f"] for e in hold], float))
        hcut = cut
        hselected = [e for e, p in zip(hold, ph) if p >= hcut]
        b_hold = base_by["hold"]
        base_ids = {id(e) for e in b_hold}
        hadded = [e for e in hselected if id(e) not in base_ids]
        combined, hb, ha, rej = S.portfolio_mix(b_hold, hadded, exec_map)
        hold_standalone, _ = S.portfolio(hselected, exec_map)
        result_rows.append({"period": "hold", "model": name, "quantile": q,
                            "cutoff_EV_R": hcut, "dev_gate_pass": pass_dev_gate,
                            "selected_events": len(hselected), "overlap_rejections": rej,
                            **{f"standalone_{k}": v for k, v in stat_row(hold_standalone).items()},
                            "baseline_trades": len(hb), "baseline_sum_R": sum(t["R"] for t in hb),
                            "added_trades": len(ha), **{f"added_{k}": v for k, v in stat_row(ha).items()},
                            "combined_trades": len(combined), "combined_sum_R": sum(t["R"] for t in combined),
                            "combined_win": stat_row(combined)["win"], "combined_maxdd_R": stat_row(combined)["maxdd_R"]})

        # Development, hold and D-interval baseline-first portfolio replay at the frozen cutoff.
        for period, candidates, base in (("dev", dev, bdev), ("hold", hold, b_hold),
                                         ("full", [e for e in valid if TRAIN_END < e["date"] <= HOLD_END], base_by["full"])):
            scores, _ = model_scores(name, model, np.asarray([e["f"] for e in candidates], float))
            sel = [e for e, p in zip(candidates, scores) if p >= cut]
            ids = {id(e) for e in base}
            add = [e for e in sel if id(e) not in ids]
            mix, btr, atr, rejx = S.portfolio_mix(base, add, exec_map)
            result_rows.append({"period": period, "model": name, "quantile": q,
                                "cutoff_EV_R": cut, "dev_gate_pass": pass_dev_gate,
                                "baseline_trades": len(btr), "baseline_sum_R": sum(t["R"] for t in btr),
                                "added_trades": len(atr), "overlap_rejections": rejx,
                                **{f"added_{k}": v for k, v in stat_row(atr).items()},
                                "combined_trades": len(mix), "combined_sum_R": sum(t["R"] for t in mix),
                                "combined_win": stat_row(mix)["win"], "combined_maxdd_R": stat_row(mix)["maxdd_R"]})
            if period == "hold":
                days_hold = [d for d in common if DEV_END < d <= HOLD_END]
                # Compare against the independently replayed baseline portfolio. Using
                # only baseline trades that survived the combined schedule would omit
                # displaced baseline trades and bias the difference upward.
                baseline_standalone, _ = S.portfolio(base, exec_map)
                boot = daily_block_interval(baseline_standalone, mix, days_hold)
                bootstrap_rows.append({"model": name, "quantile": q, "hold_days": len(days_hold), **boot})
                pool = [e for e in candidates if id(e) not in ids]
                ctrl = matched_controls(base, pool, atr, exec_map)
                vals = [x["sum_R"] for x in ctrl]
                control_summary.append({"model": name, "quantile": q, "target_added_trades": len(atr),
                                        "replications": len(ctrl), "median_random_sum_R": statistics.median(vals) if vals else 0,
                                        "p95_random_sum_R": float(np.quantile(vals, .95)) if vals else 0,
                                        "random_at_least_model_share": sum(v >= sum(t["R"] for t in atr) for v in vals) / len(vals) if vals else 1})
                for t, p, pc in zip(hold, ph, pclass_hold if pclass_hold is not None else [None] * len(hold)):
                    tr = exec_map[id(t)]
                    score_rows.append({"date": t["date"], "minute_et": t["m"], "side": t["side"],
                                       "model": name, "score_EV_R": p, "p_target_first": pc,
                                       "target_first": t["target_first"], "realized_R": tr["R"],
                                       "exit_reason": tr["why"]})

        if name == "logistic_move_ev":
            params.extend([{"parameter": "target_first_mean_R_train", "value": model[5]},
                           {"parameter": "other_outcome_mean_R_train", "value": model[6]}])
        if name == "ridge":
            for i, w in enumerate(model[-1][-len(S.FEATS):]):
                params.append({"parameter": f"ridge_weight:{S.FEATS[i]}", "value": float(w)})

    write_csv("baseline_metrics.csv", baseline_metrics)
    write_csv("thresholds_dev.csv", threshold_rows)
    write_csv("portfolio_metrics.csv", result_rows)
    write_csv("hold_candidate_scores.csv", score_rows)
    write_csv("matched_random_controls.csv", control_summary)
    write_csv("hold_block_bootstrap.csv", bootstrap_rows)
    write_csv("model_parameters.csv", params)
    print("BASELINE", baseline_metrics)
    print("FROZEN", frozen)
    for r in result_rows:
        if r["period"] in ("hold", "full"):
            print("RESULT", r)
    print("CONTROLS", control_summary)
    print("BOOTSTRAP", bootstrap_rows)
    print(f"completed in {time.time()-started:.1f}s")


if __name__ == "__main__":
    main()
