# -*- coding: utf-8 -*-
"""Frozen ML003 entry with SOXX EMA-cross exits; all outputs stay in this run."""
import csv, statistics, sys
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
RISK, COST, HORIZON, CLOSE_M = .025, .0008, 150, 385
ENTRY_CUTOFF = -0.029550667221613855
EMA_PAIRS = {"ema5_13": (5, 13), "ema8_21": (8, 21), "ema13_34": (13, 34)}


def ema(values, span):
    alpha = 2.0 / (span + 1.0)
    out = []
    for x in values:
        out.append(float(x) if not out else alpha * float(x) + (1 - alpha) * out[-1])
    return out


def cross_times(s1, day, pairs):
    """Map completed SOXX 5m adverse EMA cross to next-minute SOXL exit times."""
    b5 = S.M.rth_5m(s1, day)
    out = {name: set() for name in pairs}
    closes = [b["c"] for b in b5]
    for name, (fast, slow) in pairs.items():
        ef, es = ema(closes, fast), ema(closes, slow)
        for i in range(1, len(b5)):
            crossed_down = ef[i - 1] >= es[i - 1] and ef[i] < es[i]
            crossed_up = ef[i - 1] <= es[i - 1] and ef[i] > es[i]
            # Index i bar completes at offset m+5; the boundary is the next 1m open.
            if crossed_down or crossed_up:
                out[name].add((b5[i]["m"] + 5, -1 if crossed_down else 1))
    return out


def simulate(e, b1, exits, policy):
    t0 = S.utc(e["date"], e["m"])
    i0 = S.bar_idx(b1, t0)
    if i0 is None or b1[i0][0] >= S.utc(e["date"], 360):
        return None
    entry, side = b1[i0][1], e["side"]
    stop = entry * (1 - side * RISK)
    t_end = min(b1[i0][0] + timedelta(minutes=HORIZON), S.utc(e["date"], CLOSE_M))
    exit_px = exit_t = None
    reason = "time"
    last = None
    mfe = 0.0
    for j in range(i0, len(b1)):
        t, o, h, l, c, v = b1[j]
        if t >= t_end:
            break
        mfe = max(mfe, side * ((h if side > 0 else l) / entry - 1))
        # The completed SOXX cross is known at this boundary; fill at the SOXL open.
        m = e["m"] + int((t - t0).total_seconds() // 60)
        if j > i0 and (m, side) in exits and t > t0:
            exit_px, exit_t, reason = o, t, "ema_cross"
            break
        stop_hit = (o <= stop or l <= stop) if side > 0 else (o >= stop or h >= stop)
        if stop_hit:
            exit_px = o if (o <= stop if side > 0 else o >= stop) else stop
            exit_t, reason = t, "stop"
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
            "mfe_pct": mfe, "why": reason}


def attach_full_window_mfe(e, trade, b1):
    """Hindsight-only diagnostic: best excursion during the fixed 150m window."""
    if trade is None:
        return None
    start = trade["entry_t"]
    end = min(start + timedelta(minutes=HORIZON), S.utc(e["date"], CLOSE_M))
    i0 = S.bar_idx(b1, start)
    best = 0.0
    for t, o, h, l, c, v in b1[i0:]:
        if t >= end:
            break
        best = max(best, e["side"] * ((h if e["side"] > 0 else l) / trade["entry"] - 1))
    out = dict(trade); out["mfe_pct"] = best
    return out


def stats(trades):
    if not trades:
        return {"n": 0, "win": 0., "mean_R": 0., "sum_R": 0., "maxdd_R": 0.,
                "mfe5_n": 0, "mfe5_capture_mean": 0., "mfe5_gross_mean_pct": 0.,
                "mfe5_mfe_mean_pct": 0.}
    rs = [t["R"] for t in trades]
    eq = peak = 0.; dd = 0.
    for r in rs:
        eq += r; peak = max(peak, eq); dd = min(dd, eq - peak)
    big = [t for t in trades if t["mfe_pct"] >= .05]
    return {"n": len(rs), "win": sum(x > 0 for x in rs) / len(rs),
            "mean_R": statistics.mean(rs), "sum_R": sum(rs), "maxdd_R": dd,
            "mfe5_n": len(big), "mfe5_capture_mean": statistics.mean(
                [t["gross_pct"] / t["mfe_pct"] for t in big if t["mfe_pct"] > 0]) if big else 0.,
            "mfe5_gross_mean_pct": statistics.mean([100 * t["gross_pct"] for t in big]) if big else 0.,
            "mfe5_mfe_mean_pct": statistics.mean([100 * t["mfe_pct"] for t in big]) if big else 0.}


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
    common = sorted(d for d in set(sdays) & set(xdays) if START <= d <= HOLD_END)
    events, base_all, dropped = S.build_events(sdays, xdays, common)
    train = [e for e in events if e["date"] <= TRAIN_END]
    model_y = []
    for e in train:
        label = P.execute_big(e, xdays[e["date"]])
        model_y.append(label["R"] if label else 0.)
    model = S.fit_ridge(np.asarray([e["f"] for e in train], float), np.asarray(model_y), alpha=10.)
    selected_by_period = {}
    bounds = {"development": (TRAIN_END, DEV_END), "validation": (DEV_END, VAL_END), "holdout": (VAL_END, HOLD_END)}
    for period, (lo, hi) in bounds.items():
        ev = [e for e in events if lo < e["date"] <= hi]
        scores = S.predict(model, np.asarray([e["f"] for e in ev], float))
        selected_by_period[period] = [e for e, score in zip(ev, scores) if score >= ENTRY_CUTOFF]

    exits_by_day = {d: cross_times(sdays[d], d, EMA_PAIRS) for d in common}
    baseline_map, rows, details = {}, [], []
    for e in events:
        b1 = xdays[e["date"]]
        baseline_map[id(e)] = attach_full_window_mfe(e, P.execute_big(e, b1), b1)
    for name in ("target5", *EMA_PAIRS):
        exec_map = {}
        for e in events:
            b1 = xdays[e["date"]]
            if name == "target5":
                exec_map[id(e)] = baseline_map[id(e)]
            else:
                cross = exits_by_day[e["date"]][name]
                # A favorable cross exits a long; an adverse short cross is upward.
                relevant = {(m, e["side"]) for m, direction in cross
                            if (e["side"] > 0 and direction < 0) or (e["side"] < 0 and direction > 0)}
                exec_map[id(e)] = attach_full_window_mfe(e, simulate(e, b1, relevant, name), b1)
        for period, (lo, hi) in bounds.items():
            candidates = selected_by_period[period]
            base = [e for e in base_all if lo < e["date"] <= hi]
            ml_tr, _ = S.portfolio(candidates, exec_map)
            base_tr, _ = S.portfolio(base, exec_map)
            added = [e for e in candidates if id(e) not in {id(x) for x in base}]
            mix, base_mix, add_mix, rejected = S.portfolio_mix(base, added, exec_map)
            rows.append({"period": period, "policy": name, "entry_cutoff": ENTRY_CUTOFF,
                         **{f"ml_{k}": v for k, v in stats(ml_tr).items()},
                         "baseline_n": len(base_tr), "baseline_sum_R": sum(t["R"] for t in base_tr),
                         "baseline_retained_n": len(base_mix), "incremental_n": len(add_mix),
                         "incremental_sum_R": sum(t["R"] for t in add_mix),
                         "combined_n": len(mix), "combined_sum_R": sum(t["R"] for t in mix),
                         "combined_maxdd_R": stats(mix)["maxdd_R"], "overlap_rejections": rejected})
            for t in ml_tr:
                details.append({"period": period, "policy": name, **t})
    write_csv("exit_metrics.csv", rows)
    write_csv("trade_detail.csv", details)
    print(f"sessions={len(common)}; candidates={len(events)}; baseline_events={len(base_all)}; dropped={dropped}")
    print(f"train={len(train)}; train labels={len(model_y)}; events dev/val/hold=" +
          "/".join(str(len(selected_by_period[p])) for p in bounds))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
