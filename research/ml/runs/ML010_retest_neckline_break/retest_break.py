# -*- coding: utf-8 -*-
"""SOXX repeated-level retest + neckline breakout, replayed on SOXL."""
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
DEV_END, VAL_END, HOLD_END, CHECK_END = date(2026, 2, 27), date(2026, 6, 30), date(2026, 9, 22), date(2026, 10, 8)
WINDOW, TOL, BOUNCE, MIN_TOUCHES, MAX_AGE = 12, .004, .005, 3, 6
VOL_MULT, ENTRY_MIN, ENTRY_MAX, HORIZON, ALPHA, SCORE_FLOOR = 1.5, 30, 295, 150, 25., 0.
N_RANDOM, SEED = 1000, 1010010


def period(d):
    if d <= TRAIN_END: return "train"
    if d <= DEV_END: return "development"
    if d <= VAL_END: return "validation"
    if d <= HOLD_END: return "holdout"
    return "exposed_date_check"


def detect_touches(bars, side):
    """Find spaced repeated support/resistance touches and the intervening reaction."""
    level = min(b["l"] for b in bars) if side > 0 else max(b["h"] for b in bars)
    raw = [i for i, b in enumerate(bars)
           if (b["l"] <= level * (1 + TOL) if side > 0 else b["h"] >= level * (1 - TOL))]
    touches = []
    for i in raw:
        if not touches or i - touches[-1] >= 1:
            touches.append(i)
    if len(touches) < MIN_TOUCHES:
        return None
    age = len(bars) - 1 - touches[-1]
    if age > MAX_AGE:
        return None
    reactions = []
    for a, b in zip(touches[:-1], touches[1:]):
        span = bars[a:b+1]
        move = max(x["h"] for x in span) / level - 1 if side > 0 else 1 - min(x["l"] for x in span) / level
        reactions.append(move)
    if any(x < BOUNCE for x in reactions):
        return None
    first, last = touches[0], touches[-1]
    base = bars[first:last+1]
    neckline = max(x["h"] for x in base) if side > 0 else min(x["l"] for x in base)
    touched = [bars[x]["l"] if side > 0 else bars[x]["h"] for x in touches]
    dispersion = ((max(touched) - min(touched)) / level) if side > 0 else ((max(touched) - min(touched)) / level)
    return {"level": level, "touches": touches, "age": age, "neckline": neckline,
            "reaction_mean": statistics.mean(reactions), "dispersion": dispersion}


def build_events(sdays, common):
    b5_by_day = {d: S.M.rth_5m(sdays[d], d) for d in common}
    out = []
    for di, d in enumerate(common):
        bars = b5_by_day[d]
        for i in range(WINDOW, min(len(bars) - 1, 77)):
            m = bars[i]["m"] + 5
            if not ENTRY_MIN <= m <= ENTRY_MAX:
                continue
            hist_days = [x for x in common[:di] if len(b5_by_day[x]) > i][-20:]
            if len(hist_days) < 10:
                continue
            prev_vol = [b5_by_day[x][i]["v"] for x in hist_days]
            avg_vol = statistics.mean(prev_vol)
            if avg_vol <= 0:
                continue
            vol_mult = bars[i]["v"] / avg_vol
            if vol_mult < VOL_MULT:
                continue
            prior = bars[i-WINDOW:i]
            previous_close = bars[i-1]["c"]
            current = bars[i]
            for side in (1, -1):
                setup = detect_touches(prior, side)
                if setup is None:
                    continue
                neckline = setup["neckline"]
                cross = (current["c"] > neckline and previous_close <= neckline and current["c"] > current["o"]
                         if side > 0 else
                         current["c"] < neckline and previous_close >= neckline and current["c"] < current["o"])
                if not cross:
                    continue
                touches_abs = [i-WINDOW+x for x in setup["touches"]]
                uid = f"{d.isoformat()}_{m}_{side}"
                features = [float(side), float(len(touches_abs)), float(setup["dispersion"]),
                            float(setup["reaction_mean"]), float(setup["age"]),
                            float(side * (current["c"] / neckline - 1)), math.log(vol_mult)]
                out.append({"date": d, "m": m, "side": side, "uid": uid, "period": period(d),
                            "f": features, "support_or_resistance": setup["level"],
                            "neckline": neckline, "touch_count": len(touches_abs),
                            "touch_age": setup["age"], "touch_dispersion": setup["dispersion"],
                            "reaction_mean": setup["reaction_mean"], "vol_multiple": vol_mult,
                            "breakout_pct": side * (current["c"] / neckline - 1)})
    return out


def purge_training(events):
    ordered = sorted(events, key=lambda e: (e["date"], e["m"], -e["side"]))
    chosen_times, last_day, last_m = set(), None, None
    for e in ordered:
        if e["date"] != last_day or e["m"] - last_m >= HORIZON:
            chosen_times.add((e["date"], e["m"]))
            last_day, last_m = e["date"], e["m"]
    return [e for e in ordered if (e["date"], e["m"]) in chosen_times]


def stats(trades):
    if not trades:
        return {"n": 0, "mean_R": 0., "sum_R": 0., "win": 0., "maxdd_R": 0.}
    rs = [t["R"] for t in trades]
    eq = peak = 0.; dd = 0.
    for r in rs:
        eq += r; peak = max(eq, peak); dd = min(dd, eq - peak)
    return {"n": len(rs), "mean_R": statistics.mean(rs), "sum_R": sum(rs),
            "win": sum(x > 0 for x in rs) / len(rs), "maxdd_R": dd}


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
    common = sorted(d for d in set(sdays) & set(xdays) if START <= d <= CHECK_END)
    events = build_events(sdays, common)
    event_universe, base_all, dropped = S.build_events(sdays, xdays, common)
    labels, exec_map = {}, {}
    for e in events:
        result = P.execute_big(e, xdays[e["date"]])
        labels[id(e)] = result["R"] if result else 0.
        exec_map[id(e)] = result
    for e in base_all:
        exec_map[id(e)] = P.execute_big(e, xdays[e["date"]])
    hold_universe = [e for e in event_universe if VAL_END < e["date"] <= HOLD_END]
    for e in hold_universe:
        if id(e) not in exec_map:
            exec_map[id(e)] = P.execute_big(e, xdays[e["date"]])

    train = purge_training([e for e in events if e["date"] <= TRAIN_END])
    model = S.fit_ridge(np.asarray([e["f"] for e in train], float),
                        np.asarray([labels[id(e)] for e in train]), alpha=ALPHA) if len(train) >= 20 else None
    if model:
        scores = S.predict(model, np.asarray([e["f"] for e in events], float))
        for e, score in zip(events, scores): e["score_R"] = float(score)
    else:
        for e in events: e["score_R"] = float("nan")

    bounds = {"development": (TRAIN_END, DEV_END), "validation": (DEV_END, VAL_END),
              "holdout": (VAL_END, HOLD_END), "exposed_date_check": (HOLD_END, CHECK_END)}
    base_by = {p: [e for e in base_all if lo < e["date"] <= hi] for p, (lo, hi) in bounds.items()}
    metric_rows, detail_rows, random_rows, train_rows = [], [], [], []
    hold_policy_trades = {}
    for e in events:
        detail_rows.append({"date": e["date"], "minute_et": e["m"], "period": e["period"],
                            "side": e["side"], "level": e["support_or_resistance"], "neckline": e["neckline"],
                            "touch_count": e["touch_count"], "touch_age_bars": e["touch_age"],
                            "touch_dispersion": e["touch_dispersion"], "reaction_mean": e["reaction_mean"],
                            "volume_multiple": e["vol_multiple"], "breakout_pct": e["breakout_pct"],
                            "score_R": e["score_R"], "label_R": labels[id(e)],
                            "selected_by_ridge": int(model is not None and e["score_R"] >= SCORE_FLOOR)})

    periods = ("development", "validation", "holdout", "exposed_date_check")
    for p in periods:
        lo, hi = bounds[p]
        all_p = [e for e in events if lo < e["date"] <= hi]
        selected = [e for e in all_p if model is not None and e["score_R"] >= SCORE_FLOOR]
        base = base_by[p]
        for policy, candidates in (("fixed_breakout", all_p), ("ridge_filter", selected)):
            trades, _ = S.portfolio(candidates, exec_map)
            if p == "holdout":
                hold_policy_trades[policy] = trades
            base_only, _ = S.portfolio(base, exec_map)
            add = [e for e in candidates if id(e) not in {id(x) for x in base}]
            mix, base_mix, add_mix, rejected = S.portfolio_mix(base, add, exec_map)
            metric_rows.append({"period": p, "policy": policy, "signals": len(candidates),
                                "signal_dates": len({e["date"] for e in candidates}),
                                **{f"trades_{k}": v for k, v in stats(trades).items()},
                                "baseline_trades": len(base_only), "baseline_sum_R": sum(t["R"] for t in base_only),
                                "baseline_retained": len(base_mix), "incremental_trades": len(add_mix),
                                "incremental_sum_R": sum(t["R"] for t in add_mix),
                                "combined_sum_R": sum(t["R"] for t in mix),
                                "combined_delta_vs_baseline_R": sum(t["R"] for t in mix) - sum(t["R"] for t in base_only),
                                "combined_maxdd_R": stats(mix)["maxdd_R"], "overlap_skips": rejected})
            for t in trades:
                detail_rows.append({"period": p, "policy": policy, **t})
    base = base_by["holdout"]
    base_only, _ = S.portfolio(base, exec_map)
    base_sum = sum(t["R"] for t in base_only)
    base_ids = {id(e) for e in base}
    pools = defaultdict(list)
    for e in hold_universe:
        if id(e) not in base_ids:
            pools[(e["side"], e["m"] // 30)].append(e)
    for policy, selected_trades in hold_policy_trades.items():
        if not selected_trades:
            continue
        bins = defaultdict(int)
        for t in selected_trades:
            bins[(t["side"], t["m"] // 30)] += 1
        rng = random.Random(SEED + (0 if policy == "fixed_breakout" else 1))
        for rep in range(N_RANDOM):
            sample = []
            for key, n in bins.items():
                choices = pools[key]
                if choices:
                    sample.extend(rng.sample(choices, min(n, len(choices))))
            mixed, _, added, rejected = S.portfolio_mix(base, sample, exec_map)
            random_rows.append({"policy": policy, "rep": rep, "sample_signals": len(sample),
                                "executed_additions": len(added), "random_add_sum_R": sum(t["R"] for t in added),
                                "random_portfolio_delta_vs_baseline_R": sum(t["R"] for t in mixed) - base_sum,
                                "overlap_skips": rejected})
    for e in train:
        train_rows.append({"date": e["date"], "minute_et": e["m"], "side": e["side"],
                           "score_target_R": labels[id(e)], "features": str(e["f"])})

    write_csv("metrics.csv", metric_rows)
    write_csv("event_trade_detail.csv", detail_rows)
    write_csv("matched_random_controls.csv", random_rows)
    write_csv("purged_training_rows.csv", train_rows)
    print(f"sessions={len(common)}; structure_signals={len(events)}; purged_train_signals={len(train)}; baseline_events={len(base_all)}; dropped={dropped}")
    print("period signal counts:", {p: sum(e["period"] == p for e in events) for p in ("train", *periods)})
    for row in metric_rows: print(row)
    for policy in hold_policy_trades:
        values = sorted(r["random_portfolio_delta_vs_baseline_R"] for r in random_rows if r["policy"] == policy)
        row = next(r for r in metric_rows if r["period"] == "holdout" and r["policy"] == policy)
        delta = row["combined_delta_vs_baseline_R"]
        if values:
            print(f"{policy}_hold_controls={len(values)} q05={values[int(.05*(len(values)-1))]:.3f} median={statistics.median(values):.3f} q95={values[int(.95*(len(values)-1))]:.3f} share_ge_rule={sum(x>=delta for x in values)/len(values):.3f} rule_delta={delta:.3f}")


if __name__ == "__main__": main()
