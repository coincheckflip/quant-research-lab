# -*- coding: utf-8 -*-
"""Frozen ML003 ridge entries; causal SOXX ATR exit sweep with SOXL and SOXXx3 replay."""
import csv, math, random, statistics, sys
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

START = date(2024, 10, 3)
TRAIN_END = date(2025, 9, 30)
DEV_END = date(2026, 2, 27)
VAL_END = date(2026, 6, 30)
HOLD_END = date(2026, 9, 22)
FORWARD_END = date(2026, 10, 16)
RISK, TARGET, COST, HORIZON, CLOSE_M = .025, .05, .0008, 150, 385
ENTRY_CUTOFF = -0.029550667221613855
ACTIVATE_SOXX = .008
ATR_N = 12
MULTIPLIERS = (2.0, 3.0, 4.0)
BOOT_REPS, SEED = 20000, 12012


def write_csv(name, rows):
    if not rows:
        return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (RUN / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def stats(trades):
    if not trades:
        return {"n": 0, "win": 0., "mean_R": 0., "sum_R": 0., "mean_net_pct": 0.,
                "sum_net_pct": 0., "maxdd_R": 0., "mfe5_n": 0, "mfe5_mean_capture": 0.}
    rs = [t["R"] for t in trades]
    eq = peak = 0.; dd = 0.
    for r in rs:
        eq += r; peak = max(peak, eq); dd = min(dd, eq - peak)
    big = [t for t in trades if t.get("mfe_soxl", 0.) >= .05]
    return {"n": len(trades), "win": sum(r > 0 for r in rs) / len(rs),
            "mean_R": statistics.mean(rs), "sum_R": sum(rs),
            "mean_net_pct": statistics.mean(t["net_pct"] for t in trades),
            "sum_net_pct": sum(t["net_pct"] for t in trades), "maxdd_R": dd,
            "mfe5_n": len(big),
            "mfe5_mean_capture": statistics.mean(t["gross_pct"] / t["mfe_soxl"] for t in big) if big else 0.}


def true_range_atr(bars):
    tr = []
    prev = None
    for b in bars:
        val = b["h"] - b["l"]
        if prev is not None:
            val = max(val, abs(b["h"] - prev), abs(b["l"] - prev))
        tr.append(val)
        prev = b["c"]
    out = []
    for i in range(len(bars)):
        out.append(sum(tr[max(0, i - ATR_N + 1):i + 1]) / ATR_N if i + 1 >= ATR_N else None)
    return out


def trail_exit_offsets(e, soxx5, atrs, entry_soxx, mult):
    """Return close-confirmed SOXX 5m trail exits, effective at the next minute open."""
    side = e["side"]
    stop = None
    active = False
    best = entry_soxx
    exits = set()
    end_limit = min(e["m"] + HORIZON, CLOSE_M)
    for i, b in enumerate(soxx5):
        end_m = b["m"] + 5
        if end_m <= e["m"]:
            continue
        if end_m > end_limit:
            break
        atr = atrs[i]
        if active and stop is not None:
            crossed = b["c"] <= stop if side > 0 else b["c"] >= stop
            if crossed:
                exits.add(end_m)
                break
        if atr is None:
            continue
        if not active:
            favorable = side * (b["c"] / entry_soxx - 1)
            if favorable < ACTIVATE_SOXX:
                continue
            active = True
            best = b["h"] if side > 0 else b["l"]
        else:
            best = max(best, b["h"]) if side > 0 else min(best, b["l"])
        candidate = best - side * mult * atr
        if stop is None:
            stop = candidate
        elif side > 0:
            stop = max(stop, candidate)
        else:
            stop = min(stop, candidate)
    return exits


def simulate(bars, e, risk_pct, target_pct, trail_offsets=None, leverage=1.):
    t0 = S.utc(e["date"], e["m"])
    i0 = S.bar_idx(bars, t0)
    if i0 is None or bars[i0][0] >= S.utc(e["date"], 360):
        return None
    entry, side = bars[i0][1], e["side"]
    stop = entry * (1 - side * risk_pct)
    target = entry * (1 + side * target_pct) if target_pct is not None else None
    t_end = min(bars[i0][0] + timedelta(minutes=HORIZON), S.utc(e["date"], CLOSE_M))
    last = None
    exit_t = exit_px = None
    why = "time"
    trail_offsets = trail_offsets or set()
    for j in range(i0, len(bars)):
        t, o, h, l, c, v = bars[j]
        if t >= t_end:
            break
        m = e["m"] + int((t - t0).total_seconds() // 60)
        # A stop gap at the opening price is adverse and takes precedence over a scheduled exit.
        open_stop = o <= stop if side > 0 else o >= stop
        if open_stop:
            exit_px, exit_t, why = o, t, "hard_stop_gap"
            break
        if m in trail_offsets:
            exit_px, exit_t, why = o, t, "atr_close_trail_next_open"
            break
        stop_hit = l <= stop if side > 0 else h >= stop
        target_hit = (h >= target if side > 0 else l <= target) if target is not None else False
        if stop_hit:
            exit_px, exit_t, why = stop, t, "hard_stop"
            break
        if target_hit:
            exit_px, exit_t, why = target, t, "target"
            break
        last = (t, c)
    if exit_px is None:
        if last is None:
            return None
        exit_t, exit_px = last
    gross = side * (exit_px / entry - 1) * leverage
    net = gross - COST
    return {"date": e["date"], "m": e["m"], "side": side, "entry": entry,
            "exit": exit_px, "entry_t": bars[i0][0], "exit_t": exit_t,
            "gross_pct": gross, "net_pct": net, "R": net / RISK, "sd": RISK,
            "why": why, "mfe_soxl": 0.}


def add_mfe(trade, bars, event, leverage=1.):
    if trade is None:
        return None
    i0 = S.bar_idx(bars, trade["entry_t"])
    if i0 is None:
        return trade
    side = trade["side"]
    t_end = min(bars[i0][0] + timedelta(minutes=HORIZON), S.utc(trade["date"], CLOSE_M))
    favorable = 0.
    for t, o, h, l, c, v in bars[i0:]:
        if t >= t_end:
            break
        favorable = max(favorable, side * ((h if side > 0 else l) / trade["entry"] - 1) * leverage)
    trade["mfe_soxl"] = favorable
    return trade


def block_interval(a, b, days, reps=BOOT_REPS):
    aa, bb = defaultdict(float), defaultdict(float)
    for t in a: aa[t["date"]] += t["R"]
    for t in b: bb[t["date"]] += t["R"]
    diffs = [bb[d] - aa[d] for d in days]
    if not diffs:
        return {"delta_q025_R": 0., "delta_q975_R": 0., "delta_positive_share": 0.}
    rng = random.Random(SEED)
    n, block, vals = len(diffs), min(5, len(diffs)), []
    for _ in range(reps):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend(diffs[(start + k) % n] for k in range(block))
        vals.append(sum(sample[:n]))
    vals.sort()
    return {"delta_q025_R": vals[int(.025 * (reps - 1))],
            "delta_q975_R": vals[int(.975 * (reps - 1))],
            "delta_positive_share": sum(x > 0 for x in vals) / reps}


def main():
    sdays, _ = S.load("SOXX")
    xdays, _ = S.load("SOXL")
    common = sorted(d for d in set(sdays) & set(xdays) if START <= d <= FORWARD_END)
    events, base_all, dropped = S.build_events(sdays, xdays, common)
    train = [e for e in events if e["date"] <= TRAIN_END]
    train_y = []
    for e in train:
        tr = P.execute_big(e, xdays[e["date"]])
        train_y.append(tr["R"] if tr else 0.)
    model = S.fit_ridge(np.asarray([e["f"] for e in train], float), np.asarray(train_y), alpha=10.)

    periods = {
        "development": (TRAIN_END, DEV_END),
        "validation": (DEV_END, VAL_END),
        "holdout": (VAL_END, HOLD_END),
        "exposed_new_dates_diagnostic": (HOLD_END, FORWARD_END),
    }
    selected = {}
    for period, (lo, hi) in periods.items():
        cands = [e for e in events if lo < e["date"] <= hi]
        scores = S.predict(model, np.asarray([e["f"] for e in cands], float)) if cands else []
        selected[period] = [e for e, score in zip(cands, scores) if score >= ENTRY_CUTOFF]

    # Precompute causal SOXX ATR trails and both execution bases for every event used in any period.
    all_events = list({id(e): e for e in events + base_all}.values())
    maps = {basis: {policy: {} for policy in ("target5", "atr2", "atr3", "atr4")}
            for basis in ("SOXL_direct", "SOXX_times3")}
    for n, e in enumerate(all_events):
        d = e["date"]
        soxx1, soxl1 = sdays[d], xdays[d]
        soxx5 = S.M.rth_5m(soxx1, d)
        atrs = true_range_atr(soxx5)
        ti = S.bar_idx(soxx1, S.utc(d, e["m"]))
        entry_soxx = soxx1[ti][1] if ti is not None else None
        for policy in maps["SOXL_direct"]:
            if policy == "target5":
                a = simulate(soxl1, e, RISK, TARGET)
                # The fixed-bracket comparator follows ML003's direct SOXL simulator.
                ref = P.execute_big(e, soxl1)
                if ref is not None:
                    a = ref
                    a["gross_pct"] = e["side"] * (a["exit"] / a["entry"] - 1)
                    a["net_pct"] = a["R"] * RISK
                    a["mfe_soxl"] = 0.
                maps["SOXL_direct"][policy][id(e)] = add_mfe(a, soxl1, e)
            else:
                k = float(policy[3:])
                exits = trail_exit_offsets(e, soxx5, atrs, entry_soxx, k) if entry_soxx else set()
                a = simulate(soxl1, e, RISK, None, exits)
                maps["SOXL_direct"][policy][id(e)] = add_mfe(a, soxl1, e)

        si = S.bar_idx(soxx1, S.utc(d, e["m"]))
        for policy in maps["SOXX_times3"]:
            if policy == "target5":
                risk_u, target_u, exits = RISK / 3, TARGET / 3, set()
            else:
                risk_u, target_u = RISK / 3, None
                k = float(policy[3:])
                exits = trail_exit_offsets(e, soxx5, atrs, entry_soxx, k) if entry_soxx else set()
            a = simulate(soxx1, e, risk_u, target_u, exits, leverage=3.) if si is not None else None
            maps["SOXX_times3"][policy][id(e)] = add_mfe(a, soxx1, e, leverage=3.)
        if n and n % 5000 == 0:
            print(f"simulated {n}/{len(all_events)} events", flush=True)

    metric_rows, trade_rows, paired_rows, boot_rows = [], [], [], []
    dev_candidates = []
    for period, (lo, hi) in periods.items():
        ml = selected[period]
        base = [e for e in base_all if lo < e["date"] <= hi]
        for basis, policy_maps in maps.items():
            for policy, emap in policy_maps.items():
                ml_tr, _ = S.portfolio(ml, emap)
                b_tr, _ = S.portfolio(base, emap)
                base_ids = {id(e) for e in base}
                added = [e for e in ml if id(e) not in base_ids]
                combined, bmix, amix, rejected = S.portfolio_mix(base, added, emap)
                row = {"period": period, "basis": basis, "policy": policy,
                       "entry_cutoff": ENTRY_CUTOFF, "selected": len(ml),
                       **{f"model_{k}": v for k, v in stats(ml_tr).items()},
                       "baseline_2_n": len(b_tr), "baseline_2_sum_R": sum(t["R"] for t in b_tr),
                       "combined_baseline_n": len(bmix), "combined_baseline_sum_R": sum(t["R"] for t in bmix),
                       "incremental_n": len(amix), "incremental_sum_R": sum(t["R"] for t in amix),
                       "combined_n": len(combined), "combined_sum_R": sum(t["R"] for t in combined),
                       "combined_delta_vs_2_R": sum(t["R"] for t in combined) - sum(t["R"] for t in b_tr),
                       "combined_maxdd_R": stats(combined)["maxdd_R"], "overlap_rejections": rejected}
                metric_rows.append(row)
                for kind, trades in (("model", ml_tr), ("baseline_2", b_tr)):
                    for t in trades:
                        trade_rows.append({"period": period, "basis": basis, "policy": policy,
                                           "kind": kind, **t})
                for t in combined:
                    trade_rows.append({"period": period, "basis": basis, "policy": policy,
                                       "kind": "combined", "combined_source": t.get("kind"), **t})
                if period in ("development", "validation", "holdout"):
                    target_tr, _ = S.portfolio(ml, policy_maps["target5"])
                    if policy != "target5":
                        paired_rows.append({"period": period, "basis": basis, "policy": policy,
                                            "policy_n": len(ml_tr), "target5_n": len(target_tr),
                                            "policy_sum_R": sum(t["R"] for t in ml_tr),
                                            "target5_sum_R": sum(t["R"] for t in target_tr),
                                            "delta_sum_R": sum(t["R"] for t in ml_tr) - sum(t["R"] for t in target_tr),
                                            "policy_maxdd_R": stats(ml_tr)["maxdd_R"],
                                            "target5_maxdd_R": stats(target_tr)["maxdd_R"]})
                        days = [d for d in common if lo < d <= hi]
                        boot_rows.append({"period": period, "basis": basis, "policy": policy,
                                          "comparison": "candidate_vs_target5_standalone",
                                          **block_interval(target_tr, ml_tr, days)})
                        boot_rows.append({"period": period, "basis": basis, "policy": policy,
                                          "comparison": "combined_vs_baseline2_standalone",
                                          **block_interval(b_tr, combined, days)})
                    if period == "development" and basis == "SOXL_direct" and policy != "target5":
                        st = stats(ml_tr)
                        dev_candidates.append({"policy": policy, "n": st["n"], "mean_R": st["mean_R"],
                                               "sum_R": st["sum_R"],
                                               "admissible": int(st["n"] >= 30 and st["mean_R"] > 0)})

    admissible = [r for r in dev_candidates if r["admissible"]]
    selected_k = max(admissible, key=lambda r: r["sum_R"])["policy"] if admissible else "none"
    write_csv("exit_metrics.csv", metric_rows)
    write_csv("portfolio_trades.csv", trade_rows)
    write_csv("paired_exit_comparison.csv", paired_rows)
    write_csv("paired_delta_bootstrap.csv", boot_rows)
    write_csv("development_choice.csv", [{"selected_policy": selected_k, **r} for r in dev_candidates])
    print(f"sessions={len(common)} events={len(events)} baseline_events={len(base_all)} dropped={dropped}; train={len(train)}")
    print(f"selected dev/val/hold/exposed-new={len(selected['development'])}/{len(selected['validation'])}/{len(selected['holdout'])}/{len(selected['exposed_new_dates_diagnostic'])}; chosen={selected_k}")
    for r in metric_rows:
        if r["basis"] == "SOXL_direct" and r["period"] in ("development", "validation", "holdout", "exposed_new_dates_diagnostic"):
            print("RESULT", r)
    print("PAIRED", paired_rows)
    print("BOOTSTRAP", boot_rows)


if __name__ == "__main__":
    main()
