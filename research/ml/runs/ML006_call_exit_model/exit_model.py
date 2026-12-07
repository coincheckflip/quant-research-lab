# -*- coding: utf-8 -*-
"""Call-informed, SOXX 1m reversal-exhaustion exit; train-only ML gate."""
import csv, math, random, statistics, sys, time
from collections import defaultdict
from datetime import date
from pathlib import Path
import numpy as np

RUN = Path(__file__).resolve().parent
ROOT = RUN.parents[3]
for p in ("ML001_entrysearch", "ML003_bigmove_model"):
    sys.path.insert(0, str(ROOT / "research" / "ml" / "runs" / p))
import search as S
import study as P

START, TRAIN_END = date(2024, 10, 3), date(2025, 9, 30)
DEV_END, VAL_END, HOLD_END = date(2026, 2, 27), date(2026, 6, 30), date(2026, 9, 22)
NEW_START, NEW_END = date(2026, 9, 23), date(2026, 10, 8)
ENTRY_CUTOFF = -0.029550667221613855
RISK, TARGET, COST, HORIZON, CLOSE_M = .025, .05, .0008, 150, 385
MIN_PROFIT, WICK_SHARE, VOL_MULT = .015, .65, 1.6
FEATURES = ["side", "profit_close", "mfe", "age_norm", "wick_share", "signal_vol_mult",
            "signal_body_oriented", "confirm_body_oriented", "confirm_ret1_oriented",
            "confirm_ret5_oriented", "confirm_range", "confirm_vol_mult", "minute_norm"]


def write_csv(path, rows):
    if not rows: return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (RUN / path).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def stat(trades):
    if not trades:
        return {"n": 0, "win": 0., "mean_R": 0., "sum_R": 0., "maxdd_R": 0.}
    rs = [x["R"] for x in trades]; eq = peak = dd = 0.
    for x in rs:
        eq += x; peak = max(peak, eq); dd = min(dd, eq - peak)
    return {"n": len(rs), "win": sum(x > 0 for x in rs) / len(rs),
            "mean_R": statistics.mean(rs), "sum_R": sum(rs), "maxdd_R": dd,
            "mean_net_pct": statistics.mean(t["net_pct"] for t in trades),
            "sum_net_pct": sum(t["net_pct"] for t in trades)}


def make_trigger(e, xb, sb, i0, j, best):
    """Feature row at confirm-bar close; all inputs are complete at that time."""
    if j < 7 or j + 1 >= len(xb) or sb[j][0] != xb[j][0] or sb[j-1][0] != xb[j-1][0]:
        return None
    side, entry = e["side"], xb[i0][1]
    xcur, sig, conf = xb[j], sb[j-1], sb[j]
    xo, xh, xl, xc, xv = xcur[1:6]
    so, sh, sl, sc, sv = sig[1:6]
    co, ch, cl, cc, cv = conf[1:6]
    rng = max(1e-12, sh - sl)
    upper = sh - max(so, sc)
    lower = min(so, sc) - sl
    wick = upper / rng if side > 0 else lower / rng
    prior_vol = [z[5] for z in sb[j-7:j-1]]
    if len(prior_vol) != 6 or statistics.mean(prior_vol) <= 0:
        return None
    vol_mult = sv / statistics.mean(prior_vol)
    midpoint = (sh + sl) / 2
    # A large opposite wick with abnormal volume, followed by adverse close,
    # crossing the wick candle midpoint and failing to extend the favorable extreme.
    if side > 0:
        confirmed = cc < co and cc < midpoint and ch <= sh
    else:
        confirmed = cc > co and cc > midpoint and cl >= sl
    profit = side * (xc / entry - 1)
    if wick < WICK_SHARE or vol_mult < VOL_MULT or not confirmed or profit < MIN_PROFIT:
        return None
    five_idx = max(0, j - 5)
    ret1 = side * (sc / so - 1)
    ret5 = side * (sc / sb[five_idx][4] - 1) if sb[five_idx][4] else 0.
    confirm_range = (ch - cl) / max(1e-12, cc)
    confirm_vol = cv / statistics.mean([z[5] for z in sb[j-6:j]]) if statistics.mean([z[5] for z in sb[j-6:j]]) > 0 else 0.
    minute = e["m"] + (xb[j][0] - xb[i0][0]).total_seconds() / 60
    vals = [side, profit, side * (best / entry - 1), min(1., (j-i0)/HORIZON), wick,
            vol_mult, side * (sc / so - 1), side * (cc / co - 1), ret1, ret5,
            confirm_range, confirm_vol, minute / 390]
    return vals


def first_trigger(e, xb, sb, fixed):
    """First qualifying trigger before the fixed bracket exits; returns features and hold delta."""
    if fixed is None: return None
    t0 = S.utc(e["date"], e["m"]); i0 = S.bar_idx(xb, t0)
    if i0 is None or i0 + 1 >= len(xb): return None
    exit_i = S.bar_idx(xb, fixed["exit_t"])
    if exit_i is None: return None
    entry, side, best = xb[i0][1], e["side"], xb[i0][1]
    for j in range(i0 + 1, min(exit_i, len(xb)-1)):
        if xb[j+1][0] >= fixed["exit_t"]: break
        best = max(best, xb[j][2]) if side > 0 else min(best, xb[j][3])
        f = make_trigger(e, xb, sb, i0, j, best)
        if f is None: continue
        now = side * (xb[j+1][1] / entry - 1) - COST
        now_r = now / RISK
        return {"f": f, "hold_delta_R": fixed["R"] - now_r,
                "decision_t": xb[j][0], "exit_t": xb[j+1][0], "immediate_R": now_r,
                "hold_R": fixed["R"]}
    return None


def dynamic_trade(e, xb, sb, fixed, mode, model=None):
    """Apply first confirmation, optional learned continue/exit decision."""
    if fixed is None: return None, None
    t0 = S.utc(e["date"], e["m"]); i0 = S.bar_idx(xb, t0)
    exit_i = S.bar_idx(xb, fixed["exit_t"])
    if i0 is None or exit_i is None: return fixed, None
    side, entry, best = e["side"], xb[i0][1], xb[i0][1]
    for j in range(i0 + 1, min(exit_i, len(xb)-1)):
        if xb[j+1][0] >= fixed["exit_t"]: break
        best = max(best, xb[j][2]) if side > 0 else min(best, xb[j][3])
        f = make_trigger(e, xb, sb, i0, j, best)
        if f is None: continue
        hold_adv = None
        should_exit = mode == "user_rule"
        if mode == "ml_exit" and model is not None:
            hold_adv = float(S.predict_logistic_ev(model, np.asarray([f], float))[0])
            should_exit = hold_adv < 0
        if should_exit:
            px, exitt = xb[j+1][1], xb[j+1][0]
            gross = side * (px / entry - 1); net = gross - COST
            out = {"date": e["date"], "m": e["m"], "side": side, "entry": entry,
                   "exit": px, "entry_t": xb[i0][0], "exit_t": exitt,
                   "gross_pct": gross, "net_pct": net, "R": net / RISK,
                   "sd": RISK, "why": "user_exhaustion" if mode == "user_rule" else "ml_exhaustion"}
            return out, {"features": f, "hold_advantage_pred_R": hold_adv, "decision_t": xb[j][0]}
        # First qualifying signal is the only decision point for this trade.
        return fixed, {"features": f, "hold_advantage_pred_R": hold_adv, "decision_t": xb[j][0]}
    return fixed, None


def make_oof_exit_samples(train, fixed_map, soxx_days, soxl_days):
    labels = {id(e): fixed_map.get(id(e))["R"] if fixed_map.get(id(e)) else 0. for e in train}
    month_starts = sorted({date(e["date"].year, e["date"].month, 1) for e in train})
    samples = []
    for mi, month in enumerate(month_starts):
        if mi < 3: continue
        prior = [e for e in train if e["date"] < month]
        current = [e for e in train if date(e["date"].year, e["date"].month, 1) == month]
        if len(prior) < 500 or not current: continue
        ridge = S.fit_ridge(np.asarray([e["f"] for e in prior], float),
                            np.asarray([labels[id(e)] for e in prior], float), alpha=10.)
        preds = S.predict(ridge, np.asarray([e["f"] for e in current], float))
        for e, pred in zip(current, preds):
            if pred < ENTRY_CUTOFF: continue
            row = first_trigger(e, soxl_days[e["date"]], soxx_days[e["date"]], fixed_map.get(id(e)))
            if row is not None:
                samples.append({"date": e["date"], "f": row["f"], "delta": row["hold_delta_R"],
                                "decision_t": row["decision_t"]})
        print(f"OOF exit data through {month}: rows={len(samples)}", flush=True)
    return samples


def evaluate_period(period, events, baselines, fixed_map, soxx_days, soxl_days, ml_model):
    selected = {"fixed": {}, "user_rule": {}, "ml_exit": {}}
    diag = {"user_rule": {}, "ml_exit": {}}
    for e in events:
        fixed = fixed_map.get(id(e))
        if fixed is None: continue
        u, _ = dynamic_trade(e, soxl_days[e["date"]], soxx_days[e["date"]], fixed, "user_rule")
        m, md = dynamic_trade(e, soxl_days[e["date"]], soxx_days[e["date"]], fixed, "ml_exit", ml_model)
        selected["fixed"][id(e)] = fixed
        selected["user_rule"][id(e)] = u
        selected["ml_exit"][id(e)] = m
        diag["user_rule"][id(e)] = _
        diag["ml_exit"][id(e)] = md
    rows, details = [], []
    for policy, em in selected.items():
        mtr, _ = S.portfolio(events, em)
        btr, _ = S.portfolio(baselines, em)
        added = [e for e in events if id(e) not in {id(x) for x in baselines}]
        combo, bkeep, atr, rejected = S.portfolio_mix(baselines, added, em)
        rows.append({"period": period, "policy": policy,
                     **{f"ml_{k}": v for k,v in stat(mtr).items()},
                     "baseline_n": len(btr), "baseline_sum_R": sum(t["R"] for t in btr),
                     "baseline_retained_n": len(bkeep), "baseline_retained_sum_R": sum(t["R"] for t in bkeep),
                     "incremental_n": len(atr), "incremental_mean_R": stat(atr)["mean_R"],
                     "incremental_sum_R": sum(t["R"] for t in atr),
                     "combined_n": len(combo), "combined_sum_R": sum(t["R"] for t in combo),
                     "combined_maxdd_R": stat(combo)["maxdd_R"], "overlap_rejections": rejected,
                     "exit_trigger_fills": sum(t["why"] in ("user_exhaustion", "ml_exhaustion") for t in mtr)})
        for kind, trades in (("ml_standalone", mtr), ("baseline_standalone", btr), ("combined", combo)):
            for t in trades:
                details.append({"period": period, "policy": policy, "kind": kind, "date": t["date"],
                                "minute_et": t["m"], "side": t["side"], "entry": t["entry"],
                                "exit": t["exit"], "R": t["R"], "net_pct": t["net_pct"], "exit_reason": t["why"]})
    return rows, details, diag


def main():
    started = time.time()
    soxx_days, _ = S.load("SOXX"); soxl_days, _ = S.load("SOXL")
    max_date = NEW_END
    common = sorted(d for d in set(soxx_days) & set(soxl_days) if START <= d <= max_date)
    events, baseline_all, dropped = S.build_events(soxx_days, soxl_days, common)
    fixed_map = {}
    for n,e in enumerate(events):
        fixed_map[id(e)] = P.execute_big(e, soxl_days[e["date"]])
        if n and n % 10000 == 0: print(f"fixed labels {n}/{len(events)}", flush=True)
    train = [e for e in events if e["date"] <= TRAIN_END]
    Xtrain = np.asarray([e["f"] for e in train], float)
    ytrain = np.asarray([fixed_map[id(e)]["R"] if fixed_map[id(e)] else 0. for e in train], float)
    entry_model = S.fit_ridge(Xtrain, ytrain, alpha=10.)

    # Train exit model with month-ahead entry scores, never the same month's fitted scores.
    oof = make_oof_exit_samples(train, fixed_map, soxx_days, soxl_days)
    ydelta = np.asarray([r["delta"] for r in oof], float)
    model = None
    if len(oof) >= 100 and np.any(ydelta > 0) and np.any(ydelta <= 0):
        model = S.fit_logistic_ev(np.asarray([r["f"] for r in oof], float), ydelta, alpha=10.)
    write_csv("exit_training_summary.csv", [{"oof_trigger_rows": len(oof),
              "hold_better_rows": int(np.sum(ydelta > 0)), "exit_now_better_rows": int(np.sum(ydelta <= 0)),
              "model_fit": int(model is not None), "threshold_delta_R": 0.0,
              "oof_first_date": min((r["date"] for r in oof), default=""),
              "oof_last_date": max((r["date"] for r in oof), default="")}])
    if model is not None:
        _, med, mu, sd, beta, pos, neg = model
        params = [{"parameter": "expected_hold_advantage_if_trigger_R_threshold", "value": 0.},
                  {"parameter": "mean_advantage_hold_better_R", "value": pos},
                  {"parameter": "mean_advantage_exit_now_better_R", "value": neg}]
        params.extend({"parameter": f"coef:{FEATURES[i-1]}", "value": float(beta[i])}
                      for i in range(1, len(beta)))
        write_csv("exit_model_parameters.csv", params)
    else:
        write_csv("exit_model_parameters.csv", [{"parameter":"model_fit", "value":0}])

    predictions = S.predict(entry_model, np.asarray([e["f"] for e in events], float))
    period_defs = [
        ("development", lambda d: TRAIN_END < d <= DEV_END),
        ("validation", lambda d: DEV_END < d <= VAL_END),
        ("hold", lambda d: VAL_END < d <= HOLD_END),
        ("new_rule_check", lambda d: NEW_START <= d <= NEW_END),
    ]
    all_rows, all_details = [], []
    for period, pred in period_defs:
        ev_all = [e for e,p in zip(events,predictions) if pred(e["date"]) and p >= ENTRY_CUTOFF]
        base = [e for e in baseline_all if pred(e["date"])]
        rows, details, _ = evaluate_period(period, ev_all, base, fixed_map, soxx_days, soxl_days, model)
        all_rows.extend(rows); all_details.extend(details)
        print(period, rows, flush=True)
    write_csv("exit_metrics.csv", all_rows)
    write_csv("trade_detail.csv", all_details)
    print(f"sessions={len(common)} events={len(events)} baseline_events={len(baseline_all)} dropped_alignment_days={dropped}")
    print(f"train={len(train)} exit_oof_rows={len(oof)} model_fit={model is not None}; completed={time.time()-started:.1f}s")


if __name__ == "__main__":
    main()
