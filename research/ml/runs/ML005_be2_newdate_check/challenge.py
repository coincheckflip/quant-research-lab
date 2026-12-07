# -*- coding: utf-8 -*-
"""One-shot frozen check of ML004 be2_target5 on post-2026-09-22 data."""
import csv, random, statistics, sys, time
from datetime import date
from pathlib import Path
import numpy as np

RUN = Path(__file__).resolve().parent
ROOT = RUN.parents[3]
sys.path.insert(0, str(ROOT / "research" / "ml" / "runs" / "ML001_entrysearch"))
sys.path.insert(0, str(ROOT / "research" / "ml" / "runs" / "ML003_bigmove_model"))
sys.path.insert(0, str(ROOT / "research" / "ml" / "runs" / "ML004_trailing_exit"))
import search as S
import study as P
import exit_study as E

START = date(2024, 10, 3)
TRAIN_END = date(2025, 9, 30)
EVAL_START = date(2026, 9, 23)
EVAL_END = date(2026, 10, 14)  # explicitly excludes the user's 2026-10-15 ET chart case
CUTOFF = -0.029550667221613855
POLICY = "be2_target5"


def stats(trades):
    if not trades:
        return {"n": 0, "win": 0., "mean_R": 0., "sum_R": 0., "maxdd_R": 0.}
    rs = [x["R"] for x in trades]
    eq = peak = dd = 0.
    for x in rs:
        eq += x; peak = max(peak, eq); dd = min(dd, eq - peak)
    return {"n": len(rs), "win": sum(x > 0 for x in rs) / len(rs),
            "mean_R": statistics.mean(rs), "sum_R": sum(rs), "maxdd_R": dd,
            "mean_net_pct": statistics.mean(x["net_pct"] for x in trades),
            "sum_net_pct": sum(x["net_pct"] for x in trades)}


def bootstrap(base, combined, days, reps=20000):
    bd, cd = {}, {}
    for t in base: bd[t["date"]] = bd.get(t["date"], 0.) + t["R"]
    for t in combined: cd[t["date"]] = cd.get(t["date"], 0.) + t["R"]
    diffs = [cd.get(d, 0.) - bd.get(d, 0.) for d in days]
    if not diffs: return {"diff_q025_R": 0., "diff_q975_R": 0., "p_diff_positive": 0.}
    rng = random.Random(771015)
    n, block, samples = len(diffs), min(3, len(diffs)), []
    for _ in range(reps):
        s = []
        while len(s) < n:
            k = rng.randrange(n)
            s.extend(diffs[(k + j) % n] for j in range(block))
        samples.append(sum(s[:n]))
    samples.sort()
    return {"diff_q025_R": samples[int(.025 * (reps - 1))],
            "diff_q975_R": samples[int(.975 * (reps - 1))],
            "p_diff_positive": sum(x > 0 for x in samples) / reps}


def write_csv(name, rows):
    if not rows: return
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (RUN / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def main():
    t0 = time.time()
    soxx, _ = S.load("SOXX"); soxl, _ = S.load("SOXL")
    common = sorted(d for d in set(soxx) & set(soxl) if START <= d <= EVAL_END)
    events, base_all, dropped = S.build_events(soxx, soxl, common)
    train = [e for e in events if e["date"] <= TRAIN_END]
    challenge = [e for e in events if EVAL_START <= e["date"] <= EVAL_END]
    ys = []
    for e in train:
        tr = P.execute_big(e, soxl[e["date"]]); ys.append(tr["R"] if tr else 0.)
    model = S.fit_ridge(np.asarray([e["f"] for e in train], float), np.asarray(ys), alpha=10.)
    preds = S.predict(model, np.asarray([e["f"] for e in challenge], float))
    selected = [e for e, p in zip(challenge, preds) if p >= CUTOFF]
    base = [e for e in base_all if EVAL_START <= e["date"] <= EVAL_END]
    exec_map = {id(e): E.trade(e, soxl[e["date"]], 0., .05) for e in events}
    mltr, _ = S.portfolio(selected, exec_map)
    btr, _ = S.portfolio(base, exec_map)
    base_ids = {id(e) for e in base}
    mix, base_kept, added, rejects = S.portfolio_mix(base, [e for e in selected if id(e) not in base_ids], exec_map)
    days = [d for d in common if EVAL_START <= d <= EVAL_END]
    overall = {"policy": POLICY, "date_start": EVAL_START, "date_end": EVAL_END,
               "trading_days": len(days), "candidate_events": len(challenge),
               "selected_events": len(selected), "baseline_signal_events": len(base),
               "dropped_alignment_days": dropped,
               **{f"ml_{k}": v for k, v in stats(mltr).items()},
               **{f"baseline_{k}": v for k, v in stats(btr).items()},
               "baseline_retained_n": len(base_kept), "baseline_retained_sum_R": sum(x["R"] for x in base_kept),
               "incremental_n": len(added), "incremental_mean_R": stats(added)["mean_R"],
               "incremental_sum_R": sum(x["R"] for x in added),
               "combined_n": len(mix), "combined_sum_R": sum(x["R"] for x in mix),
               "combined_maxdd_R": stats(mix)["maxdd_R"], "overlap_rejections": rejects,
               **{f"combined_minus_baseline_{k}": v for k, v in bootstrap(btr, mix, days).items()}}
    details = []
    for kind, trades in (("ml_standalone", mltr), ("baseline_standalone", btr), ("combined", mix)):
        for t in trades:
            details.append({"kind": kind, "date": t["date"], "minute_et": t["m"], "side": t["side"],
                            "entry": t["entry"], "exit": t["exit"], "R": t["R"],
                            "net_pct": t["net_pct"], "exit_reason": t["why"]})
    write_csv("frozen_check.csv", [overall])
    write_csv("trade_detail.csv", details)
    print(overall)
    print(f"completed in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
