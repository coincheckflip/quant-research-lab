# -*- coding: utf-8 -*-
"""SOXX shock direction logistic classifier, replayed as complete SOXL trades."""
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
DEV_END, VAL_END, HOLD_END, CHALLENGE_END = date(2026, 2, 27), date(2026, 6, 30), date(2026, 9, 22), date(2026, 10, 8)
SHOCK, VOL_MULT, LABEL_HORIZON, ALPHA = .0067, 2.0, 150, 10.
N_RANDOM, SEED = 1000, 99016
SCORE_FLOOR = .1471278035060665
FEATURE_NAMES = ["follow_alignment", "abs_ret30", "log_volume_multiple", "actual_side",
                 "side_vwap_dist", "side_clv30"]


def fit_logistic(X, target, alpha=10.):
    """Fit regularized binary target-first probability model using train-only scaling."""
    X, med = S.medfill(np.asarray(X, float))
    target = np.asarray(target, float)
    mu, sd = X.mean(0), X.std(0)
    sd[sd < 1e-9] = 1.
    A = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    prior = float(np.clip(target.mean(), 1e-5, 1 - 1e-5))
    beta = np.zeros(A.shape[1]); beta[0] = math.log(prior / (1 - prior))
    penalty = np.eye(A.shape[1]) * alpha; penalty[0, 0] = 0.
    for _ in range(60):
        z = np.clip(A @ beta, -30, 30)
        p = 1. / (1. + np.exp(-z))
        w = np.maximum(p * (1. - p), 1e-6)
        grad = A.T @ (p - target) + penalty @ beta
        hess = (A.T * w) @ A + penalty + np.eye(A.shape[1]) * 1e-8
        step = np.linalg.solve(hess, grad)
        beta -= step
        if np.linalg.norm(step) < 1e-7:
            break
    return ("logistic_target_first", med, mu, sd, beta, float(target.mean()), len(target))


def predict_probability(model, X):
    _, med, mu, sd, beta, _, _ = model
    X, _ = S.medfill(np.asarray(X, float), med)
    A = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    return 1. / (1. + np.exp(-np.clip(A @ beta, -30, 30)))


def split(d):
    if d <= TRAIN_END: return "train"
    if d <= DEV_END: return "development"
    if d <= VAL_END: return "validation"
    if d <= HOLD_END: return "holdout"
    return "exposed_date_check"


def shock_events(sdays, xdays, common):
    bars = {d: S.M.rth_5m(sdays[d], d) for d in common}
    out = []
    for di, d in enumerate(common):
        s5 = bars[d]
        vwap = S.M.vwap_series(s5)
        for i in range(5, min(len(s5), 60)):
            m = s5[i]["m"] + 5
            if not 30 <= m <= 295:  # 10:00–14:25 ET, after completed bar
                continue
            prior = [x for x in common[:di] if len(bars[x]) > i][-20:]
            if len(prior) < 10:
                continue
            vol_ref = [sum(z["v"] for z in bars[p][i-5:i+1]) for p in prior]
            avg = statistics.mean(vol_ref)
            vol_now = sum(z["v"] for z in s5[i-5:i+1])
            mult = vol_now / avg if avg > 0 else 0.
            ret30 = s5[i]["c"] / s5[i-5]["o"] - 1 if s5[i-5]["o"] else 0.
            if abs(ret30) < SHOCK or mult < VOL_MULT:
                continue
            follow = 1 if ret30 > 0 else -1
            lo = min(z["l"] for z in s5[i-5:i+1])
            hi = max(z["h"] for z in s5[i-5:i+1])
            clv = (s5[i]["c"] - lo) / (hi - lo) if hi > lo else .5
            uid = f"{d.isoformat()}_{m}"
            common_f = {"date": d, "m": m, "uid": uid, "ret30": ret30,
                        "abs_ret30": abs(ret30), "volume_multiple": mult,
                        "clv30": clv, "close": s5[i]["c"], "vwap": vwap[i],
                        "follow_side": follow, "period": split(d)}
            for relation, side in (("follow", follow), ("fade", -follow)):
                feats = [1. if relation == "follow" else -1., abs(ret30), math.log(max(mult, 1e-9)),
                         float(side), side * (s5[i]["c"] / vwap[i] - 1) if vwap[i] else 0.,
                         side * (clv - .5)]
                out.append({**common_f, "relation": relation, "side": side, "f": feats})
    return out


def distinct_training_events(events):
    groups = {}
    for e in events:
        groups.setdefault(e["uid"], e)
    ordered = sorted(groups.values(), key=lambda e: (e["date"], e["m"]))
    chosen, last_day, last_m = [], None, None
    for e in ordered:
        if e["date"] != last_day or e["m"] - last_m >= LABEL_HORIZON:
            chosen.append(e)
            last_day, last_m = e["date"], e["m"]
    return chosen


def stats(trades):
    if not trades:
        return {"n": 0, "mean_R": 0., "sum_R": 0., "win": 0., "maxdd_R": 0.}
    rs = [t["R"] for t in trades]
    eq = peak = 0.; dd = 0.
    for r in rs:
        eq += r; peak = max(eq, peak); dd = min(dd, eq - peak)
    return {"n": len(rs), "mean_R": statistics.mean(rs), "sum_R": sum(rs),
            "win": sum(r > 0 for r in rs) / len(rs), "maxdd_R": dd}


def write_csv(name, rows):
    if not rows:
        return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (RUN / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def main():
    sdays, _ = S.load("SOXX")
    xdays, _ = S.load("SOXL")
    common = sorted(d for d in set(sdays) & set(xdays) if START <= d <= CHALLENGE_END)
    events = shock_events(sdays, xdays, common)
    _, base_all, dropped = S.build_events(sdays, xdays, common)
    by_uid = defaultdict(list)
    exec_map, labels = {}, {}
    for e in events:
        by_uid[e["uid"]].append(e)
        result = P.execute_big(e, xdays[e["date"]])
        exec_map[id(e)] = result
        labels[id(e)] = result["R"] if result else 0.
    for e in base_all:
        exec_map[id(e)] = P.execute_big(e, xdays[e["date"]])

    train_uids = {e["uid"] for e in distinct_training_events([e for e in events if e["date"] <= TRAIN_END])}
    train = [e for e in events if e["uid"] in train_uids]
    train_target = np.asarray([1. if exec_map[id(e)] and exec_map[id(e)]["why"] == "target" else 0. for e in train], float)
    train_r = np.asarray([labels[id(e)] for e in train], float)
    model = fit_logistic(np.asarray([e["f"] for e in train], float), train_target, alpha=ALPHA)
    mean_target_r = float(train_r[train_target == 1].mean())
    mean_other_r = float(train_r[train_target == 0].mean())
    implied_cut = -mean_other_r / (mean_target_r - mean_other_r)
    if not math.isclose(implied_cut, SCORE_FLOOR, rel_tol=0., abs_tol=1e-10):
        raise RuntimeError(f"Frozen break-even cutoff mismatch: {implied_cut} != {SCORE_FLOOR}")

    predictions = {}
    for uid, pair in by_uid.items():
        scores = predict_probability(model, np.asarray([e["f"] for e in pair], float))
        predictions[uid] = {e["relation"]: float(p) for e, p in zip(pair, scores)}
    eval_periods = ("development", "validation", "holdout", "exposed_date_check")
    base_by_period = {}
    for period in eval_periods:
        lo_hi = {"development": (TRAIN_END, DEV_END), "validation": (DEV_END, VAL_END),
                 "holdout": (VAL_END, HOLD_END), "exposed_date_check": (HOLD_END, CHALLENGE_END)}[period]
        lo, hi = lo_hi
        base_by_period[period] = [e for e in base_all if lo < e["date"] <= hi]

    metric_rows, trade_rows, prediction_rows, random_rows, train_rows = [], [], [], [], []
    for uid, pair in by_uid.items():
        info = pair[0]
        follow = next(e for e in pair if e["relation"] == "follow")
        fade = next(e for e in pair if e["relation"] == "fade")
        sf, sr = predictions[uid]["follow"], predictions[uid]["fade"]
        picked = max(pair, key=lambda e: (predictions[uid][e["relation"]], e["relation"] == "follow"))
        chosen = picked if predictions[uid][picked["relation"]] > SCORE_FLOOR else None
        prediction_rows.append({"date": info["date"], "minute_et": info["m"], "period": info["period"],
                                "ret30_soxx": info["ret30"], "volume_multiple": info["volume_multiple"],
                                "clv30": info["clv30"], "follow_realized_R": labels[id(follow)],
                                "fade_realized_R": labels[id(fade)],
                                "follow_target_first": int(exec_map[id(follow)] is not None and exec_map[id(follow)]["why"] == "target"),
                                "fade_target_first": int(exec_map[id(fade)] is not None and exec_map[id(fade)]["why"] == "target"),
                                "prob_follow_target_first": sf,
                                "prob_fade_target_first": sr, "picked": chosen["relation"] if chosen else "skip",
                                "picked_realized_R": labels[id(chosen)] if chosen else ""})

    for period in eval_periods:
        events_p = [e for e in events if e["period"] == period]
        if not events_p:
            continue
        uids = sorted({e["uid"] for e in events_p}, key=lambda u: (by_uid[u][0]["date"], by_uid[u][0]["m"]))
        follow_ev = [next(e for e in by_uid[u] if e["relation"] == "follow") for u in uids]
        fade_ev = [next(e for e in by_uid[u] if e["relation"] == "fade") for u in uids]
        model_ev = []
        for u in uids:
            pair = by_uid[u]
            chosen = max(pair, key=lambda e: (predictions[u][e["relation"]], e["relation"] == "follow"))
            if predictions[u][chosen["relation"]] > SCORE_FLOOR:
                model_ev.append(chosen)
        base = base_by_period[period]
        policy_events = {"follow": follow_ev, "fade": fade_ev, "logistic_pick": model_ev}
        for policy, candidates in policy_events.items():
            tr, _ = S.portfolio(candidates, exec_map)
            add = [e for e in candidates if id(e) not in {id(x) for x in base}]
            mix, base_mix, add_mix, rejected = S.portfolio_mix(base, add, exec_map)
            base_only, _ = S.portfolio(base, exec_map)
            row = {"period": period, "policy": policy, "shock_events": len(uids),
                   "signal_dates": len({by_uid[u][0]["date"] for u in uids}),
                   "selected_signal_events": len(candidates),
                   **{f"trades_{k}": v for k, v in stats(tr).items()},
                   "baseline_trades": len(base_only), "baseline_sum_R": sum(t["R"] for t in base_only),
                   "baseline_retained": len(base_mix), "incremental_trades": len(add_mix),
                   "incremental_sum_R": sum(t["R"] for t in add_mix),
                   "combined_sum_R": sum(t["R"] for t in mix),
                   "combined_delta_vs_baseline_R": sum(t["R"] for t in mix) - sum(t["R"] for t in base_only),
                   "combined_maxdd_R": stats(mix)["maxdd_R"], "overlap_skips": rejected}
            metric_rows.append(row)
            for t in tr:
                trade_rows.append({"period": period, "policy": policy, **t})

        # Matched random directions use the model's selected shock times and threshold decision.
        if period == "holdout":
            base_only, _ = S.portfolio(base, exec_map)
            baseline_sum = sum(t["R"] for t in base_only)
            selected_uids = [e["uid"] for e in model_ev]
            rng = random.Random(SEED)
            for rep in range(N_RANDOM):
                random_ev = []
                for u in selected_uids:
                    relation = rng.choice(("follow", "fade"))
                    random_ev.append(next(e for e in by_uid[u] if e["relation"] == relation))
                mix, _, added, rejected = S.portfolio_mix(base, random_ev, exec_map)
                random_rows.append({"rep": rep, "selected_events": len(selected_uids),
                                    "random_added_trades": len(added), "random_added_sum_R": sum(t["R"] for t in added),
                                    "random_portfolio_delta_vs_baseline_R": sum(t["R"] for t in mix) - baseline_sum,
                                    "overlap_skips": rejected})

    for e in train:
        train_rows.append({"date": e["date"], "minute_et": e["m"], "uid": e["uid"],
                           "relation": e["relation"], "side": e["side"], "label_R": labels[id(e)],
                           "target_first": int(exec_map[id(e)] is not None and exec_map[id(e)]["why"] == "target"),
                           "features": str(e["f"])})
    parameter_rows = [{"parameter": "intercept", "value": float(model[4][0])},
                      {"parameter": "target_first_training_rate", "value": float(model[5])},
                      {"parameter": "mean_R_target_first_train", "value": mean_target_r},
                      {"parameter": "mean_R_other_train", "value": mean_other_r},
                      {"parameter": "break_even_probability", "value": implied_cut},
                      {"parameter": "ridge_alpha", "value": ALPHA},
                      {"parameter": "purged_train_direction_rows", "value": len(train)}]
    parameter_rows.extend({"parameter": f"weight_{name}", "value": float(weight)}
                          for name, weight in zip(FEATURE_NAMES, model[4][1:]))
    write_csv("model_parameters.csv", parameter_rows)
    write_csv("metrics.csv", metric_rows)
    write_csv("trade_detail.csv", trade_rows)
    write_csv("event_predictions.csv", prediction_rows)
    write_csv("matched_random_controls.csv", random_rows)
    write_csv("purged_training_rows.csv", train_rows)

    ntrain_events = len(train_uids)
    print(f"common_sessions={len(common)}; paired_signal_rows={len(events)//2}; purged_train_events={ntrain_events}; train_rows={len(train)}; target_first_rate={train_target.mean():.4f}; break_even_probability={implied_cut:.10f}; baseline_events={len(base_all)}; dropped={dropped}")
    for r in metric_rows: print(r)
    if random_rows:
        deltas = sorted(x["random_portfolio_delta_vs_baseline_R"] for x in random_rows)
        model_row = next(r for r in metric_rows if r["period"] == "holdout" and r["policy"] == "logistic_pick")
        model_delta = model_row["combined_delta_vs_baseline_R"]
        print(f"hold_random_controls={len(deltas)} q05={deltas[int(.05*(len(deltas)-1))]:.4f} median={statistics.median(deltas):.4f} q95={deltas[int(.95*(len(deltas)-1))]:.4f} share_ge_model={sum(x>=model_delta for x in deltas)/len(deltas):.4f} model_delta={model_delta:.4f}")


if __name__ == "__main__":
    main()
