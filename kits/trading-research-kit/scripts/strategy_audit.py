#!/usr/bin/env python3
"""strategy_audit.py — trading strategy audit engine v0.1

Audits a strategy (from social media, courses, bots or your own idea) in this order:
pre-registered numbers -> look-ahead check -> costs -> random-entry baseline -> period split -> sealed test.
It never generates trading signals. It only audits.

Usage:
  python strategy_audit.py card.json --data prices.csv            # judge on the search (in-sample) period
  python strategy_audit.py card.json --data prices.csv --confirm  # open the sealed confirm period, once
  python strategy_audit.py --ledger                               # show the trial ledger

Input CSV: ts, open, high, low, close[, volume][, symbol]  (ts = bar START time; if bar end, set "ts_is_bar_end": true in the card)
Strategy file: def signals(df, params) -> pd.Series(+1 long / -1 short / 0) using only data up to the close of that bar.
               The engine enters at the NEXT bar's open.
"""
import argparse, hashlib, importlib.util, json, os, sys, datetime as dt
import numpy as np
import pandas as pd

LEDGER = "trials.jsonl"
DEFAULT_PASS = {
    "min_trades": 100,          # number of trades
    "min_net_mean_pct": 0.10,   # mean net return per trade, %
    "boot_lcb_gt0": True,       # date-clustered bootstrap 95% lower bound > 0
    "random_pctile_min": 95,    # percentile vs. same-day, same-side random entries (gross mean)
    "stress_cost_mult": 2.0,    # mean still >= 0 at N x cost
    "halves_positive": True,    # both halves of the period positive after costs
    "max_top_symbol_share": 0.30,  # no single symbol > 30% of profit (when 3+ symbols)
}


# ---------------------------------------------------------------- common
def sha(path_or_text, is_text=False):
    b = path_or_text.encode() if is_text else open(path_or_text, "rb").read()
    return hashlib.sha256(b).hexdigest()[:12]


def read_ledger():
    if not os.path.exists(LEDGER):
        return []
    return [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]


def append_ledger(row):
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_strategy(path):
    spec = importlib.util.spec_from_file_location("user_strategy", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    if not hasattr(m, "signals"):
        sys.exit(f"[error] {path} has no signals(df, params) function.")
    return m.signals


def load_prices(path, card):
    df = pd.read_csv(path)
    cols = {c.lower(): c for c in df.columns}
    tcol = next((cols[c] for c in ("ts", "time", "datetime", "timestamp", "date") if c in cols), None)
    if tcol is None:
        sys.exit("[error] no time column (ts/time/datetime/date).")
    df = df.rename(columns={tcol: "ts", **{cols[c]: c for c in ("open", "high", "low", "close", "volume", "symbol") if c in cols}})
    for c in ("open", "high", "low", "close"):
        if c not in df.columns:
            sys.exit(f"[error] missing column: {c}")
    df["ts"] = pd.to_datetime(df["ts"])
    tz = card.get("tz")
    if tz:
        df["ts"] = df["ts"].dt.tz_localize(tz) if df["ts"].dt.tz is None else df["ts"].dt.tz_convert(tz)
    if "symbol" not in df.columns:
        df["symbol"] = card.get("symbol", "ASSET")
    if "volume" not in df.columns:
        df["volume"] = np.nan
    df = df.sort_values(["symbol", "ts"]).drop_duplicates(["symbol", "ts"]).reset_index(drop=True)
    step = df.groupby("symbol")["ts"].diff().median()
    intraday = step < pd.Timedelta(hours=20)
    if card.get("ts_is_bar_end") and intraday:
        df["ts"] = df["ts"] - step
    df["date"] = df["ts"].dt.date
    return df, intraday, step


# ---------------------------------------------------------------- trade simulation
def simulate_exit(o, h, l, c, i_entry, side, stop_pct, take_pct, last_idx):
    """Enter at open of bar i_entry. last_idx = forced-exit bar (at its close). If stop and target hit in the same bar -> stop."""
    e = o[i_entry]
    sp = e * (1 - side * stop_pct / 100) if stop_pct else None
    tp = e * (1 + side * take_pct / 100) if take_pct else None
    for k in range(i_entry, last_idx + 1):
        if k > i_entry:  # gap: open already beyond the level
            if sp is not None and (o[k] - sp) * side <= 0:
                return k, o[k], "stop(gap)"
            if tp is not None and (o[k] - tp) * side >= 0:
                return k, o[k], "target(gap)"
        hit_s = sp is not None and ((l[k] <= sp) if side > 0 else (h[k] >= sp))
        hit_t = tp is not None and ((h[k] >= tp) if side > 0 else (l[k] <= tp))
        if hit_s:
            return k, sp, "stop"
        if hit_t:
            return k, tp, "target"
    return last_idx, c[last_idx], "time"


def run_symbol(g, sig, card, intraday):
    ex = card.get("exit", {})
    stop, take = ex.get("stop_pct"), ex.get("take_pct")
    max_hold = ex.get("max_hold_bars")
    close_hm = ex.get("session_close")  # "15:55" — force exit at the close of the last bar before this time
    per_day = card.get("max_trades_per_day", 1 if intraday else 10**9)
    o, h, l, c = (g[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    ts = g["ts"].to_numpy()
    dates = g["date"].to_numpy()
    hm = g["ts"].dt.strftime("%H:%M").to_numpy() if intraday else None
    s = sig.to_numpy()
    n = len(g)
    # last allowed bar per day
    day_last = {}
    for i in range(n):
        if intraday and close_hm and hm[i] >= close_hm:
            continue
        day_last[dates[i]] = i
    trades, i, used = [], 0, {}
    while i < n - 1:
        if s[i] != 0 and not np.isnan(s[i]):
            j = i + 1
            d = dates[j]
            same_day = (not intraday) or dates[j] == dates[i]
            last = day_last.get(d) if intraday else n - 1
            if same_day and last is not None and j <= last and used.get(d, 0) < per_day:
                if max_hold:
                    last = min(last, j + max_hold - 1)
                side = int(np.sign(s[i]))
                k, px, why = simulate_exit(o, h, l, c, j, side, stop, take, last)
                gross = side * (px / o[j] - 1) * 100
                trades.append(dict(symbol=g["symbol"].iat[0], signal_ts=ts[i], entry_ts=ts[j], exit_ts=ts[k],
                                   date=d, side=side, entry=o[j], exit=px, why=why, gross_pct=gross,
                                   bars=k - j + 1))
                used[d] = used.get(d, 0) + 1
                i = k + 1 if k > i else i + 1
                continue
        i += 1
    return trades


# ---------------------------------------------------------------- look-ahead check
def lookahead_check(sigfun, params, g, full_sig, samples=60, seed=0):
    """Recomputing on data truncated at bar k must give the same signal at k. If not, the strategy uses future data."""
    rng = np.random.default_rng(seed)
    n = len(g)
    nz = np.flatnonzero(full_sig.fillna(0).to_numpy() != 0)
    pick = list(rng.choice(nz, min(samples, len(nz)), replace=False)) if len(nz) else []
    pick += list(rng.choice(np.arange(n // 10, n), min(samples, n - n // 10), replace=False))
    bad = []
    for k in sorted(set(int(x) for x in pick)):
        part = sigfun(g.iloc[: k + 1].copy(), params)
        a, b = float(np.nan_to_num(part.iloc[-1])), float(np.nan_to_num(full_sig.iloc[k]))
        if a != b:
            bad.append((str(g["ts"].iat[k]), b, a))
    return len(set(pick)), bad


# ---------------------------------------------------------------- random baseline
def random_baseline(data, trades, card, intraday, reps=200, seed=1):
    """For each trade: same symbol, same day, same side, random entry time. Distribution of gross means."""
    rng = np.random.default_rng(seed)
    ex = card.get("exit", {})
    stop, take, max_hold = ex.get("stop_pct"), ex.get("take_pct"), ex.get("max_hold_bars")
    close_hm = ex.get("session_close")
    arrs = {}
    for sym, g in data.groupby("symbol"):
        g = g.reset_index(drop=True)
        o, h, l, c = (g[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        if intraday:
            ok = g["ts"].dt.strftime("%H:%M").to_numpy() < close_hm if close_hm else np.ones(len(g), bool)
            idx_by_day = {d: np.flatnonzero((g["date"].to_numpy() == d) & ok) for d in g["date"].unique()}
        else:
            idx_by_day = None
        arrs[sym] = (o, h, l, c, idx_by_day, len(g))
    means = []
    for _ in range(reps):
        rets = []
        for t in trades.itertuples():
            o, h, l, c, ibd, n = arrs[t.symbol]
            if intraday:
                ids = ibd.get(t.date)
                if ids is None or len(ids) < 2:
                    continue
                j = int(rng.choice(ids[:-1]))
                last = ids[-1]
            else:
                j = int(rng.integers(1, n - 1))
                last = n - 1
            if max_hold:
                last = min(last, j + max_hold - 1)
            k, px, _ = simulate_exit(o, h, l, c, j, t.side, stop, take, last)
            rets.append(t.side * (px / o[j] - 1) * 100)
        means.append(np.mean(rets) if rets else np.nan)
    return np.array(means)


# ---------------------------------------------------------------- statistics
def max_consec_losses(x):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v <= 0 else 0
        best = max(best, cur)
    return best


def max_dd(x):
    eq = np.cumsum(x)
    return float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)) if len(x) else 0.0


def date_bootstrap(t, col, reps=2000, seed=2):
    rng = np.random.default_rng(seed)
    by = t.groupby("date")[col].agg(["sum", "count"])
    s, n = by["sum"].to_numpy(), by["count"].to_numpy()
    m = len(by)
    out = [s[i].sum() / n[i].sum() for i in (rng.integers(0, m, m) for _ in range(reps))]
    return np.percentile(out, [2.5, 97.5])


def summarize(t, cost):
    if len(t) == 0:
        return {}
    net = t["net_pct"].to_numpy()
    win, loss = net[net > 0], net[net <= 0]
    return dict(n=len(t), days=t["date"].nunique(), win_rate=float((net > 0).mean() * 100),
                gross_mean=float(t["gross_pct"].mean()), net_mean=float(net.mean()),
                avg_win=float(win.mean()) if len(win) else 0.0, avg_loss=float(loss.mean()) if len(loss) else 0.0,
                payoff=float(win.mean() / -loss.mean()) if len(win) and len(loss) and loss.mean() < 0 else float("nan"),
                edge_over_cost=float(t["gross_pct"].mean() / cost) if cost else float("nan"),
                max_consec_loss=max_consec_losses(net), max_dd_pct_sum=max_dd(net))


def table(rows, head):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def f(x, d=3):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:+.{d}f}" if isinstance(x, float) else str(x)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("card", nargs="?")
    ap.add_argument("--data")
    ap.add_argument("--confirm", action="store_true", help="open the sealed confirm period (once per card)")
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--out", default="audit_out")
    ap.add_argument("--ledger", action="store_true")
    a = ap.parse_args()

    if a.ledger:
        for r in read_ledger():
            print(r["time"], r["name"], r["mode"], r.get("verdict"), r.get("net_mean"))
        return
    card_path = a.card
    card = json.load(open(card_path, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(card_path))
    strat_path = os.path.join(base, card["strategy_file"])
    name, family = card["name"], card.get("family", card["name"])
    h_card, h_strat = sha(card_path), sha(strat_path)
    pass_rule = {**DEFAULT_PASS, **card.get("pass", {})}
    cost = float(card.get("cost_pct", 0.15))
    mode = "confirm" if a.confirm else "search"

    # --- ledger: numbers are fixed first; changing them after seeing results requires a new name
    led = read_ledger()
    same = [r for r in led if r["name"] == name]
    if same and (same[0]["card_hash"] != h_card or same[0]["strategy_hash"] != h_strat):
        sys.exit(f"[stopped] '{name}' was already tested with different numbers. If you changed it after seeing results, save it under a new name (max 3 variants per family).")
    if mode == "search" and any(r["mode"] == "search" for r in same):
        print(f"[note] '{name}' already has a search-period verdict. Re-running the identical card (trial count unchanged).")
    if mode == "confirm":
        prev = [r for r in same if r["mode"] == "search"]
        if not prev or prev[-1].get("verdict") != "PASS":
            sys.exit("[stopped] Only cards that PASSED the search period may open the confirm period.")
        if any(r["mode"] == "confirm" for r in same):
            sys.exit("[stopped] The confirm period can be opened only once per card. Already opened.")
    fam_n = len({r["name"] for r in led if r.get("family") == family and r["mode"] == "search"} | ({name} if mode == "search" else set()))
    total_n = len({r["name"] for r in led if r["mode"] == "search"} | ({name} if mode == "search" else set()))

    # --- data: in search mode, confirm-period rows are dropped entirely (sealed)
    data, intraday, step = load_prices(a.data, card)
    per = card.get("periods", {})
    s0, s1 = per.get("search", [None, None])
    c0, c1 = per.get("confirm", [None, None])
    lo, hi = (s0, s1) if mode == "search" else (c0, c1)
    warm = card.get("warmup_days", 60)
    d = pd.to_datetime(data["date"])
    keep = pd.Series(True, index=data.index)
    if hi:
        keep &= d <= pd.to_datetime(hi)
    if lo:
        keep &= d >= pd.to_datetime(lo) - pd.Timedelta(days=warm * 1.5)  # indicator warm-up
    data = data[keep].reset_index(drop=True)
    sigfun = load_strategy(strat_path)
    params = card.get("params", {})

    trades, la_checked, la_bad = [], 0, []
    for i, (sym, g) in enumerate(data.groupby("symbol")):
        g = g.reset_index(drop=True)
        sig = sigfun(g.copy(), params).reindex(g.index).fillna(0)
        if lo:
            sig[pd.to_datetime(g["date"]) < pd.to_datetime(lo)] = 0
        if i < 3:  # check first 3 symbols only (speed)
            nchk, bad = lookahead_check(sigfun, params, g, sig)
            la_checked += nchk
            la_bad += [(sym,) + b for b in bad]
        trades += run_symbol(g, sig, card, intraday)
    t = pd.DataFrame(trades)
    os.makedirs(a.out, exist_ok=True)
    if t.empty:
        print("[result] 0 trades — the rule never fired.")
        append_ledger(dict(time=dt.datetime.now().isoformat(timespec="seconds"), name=name, family=family, mode=mode,
                           card_hash=h_card, strategy_hash=h_strat, verdict="FAIL", n=0))
        return
    t["net_pct"] = t["gross_pct"] - cost
    stop = card.get("exit", {}).get("stop_pct")
    t["R"] = t["net_pct"] / stop if stop else np.nan
    t["year"] = pd.to_datetime(t["date"]).dt.year
    t.to_csv(os.path.join(a.out, f"{name}_{mode}_trades.csv"), index=False)

    S = summarize(t, cost)
    lcb, ucb = date_bootstrap(t, "net_pct")
    rnd = random_baseline(data[pd.to_datetime(data["date"]) >= pd.to_datetime(lo)] if lo else data, t, card, intraday, reps=a.reps)
    rnd_pct = float(np.nanmean(rnd < S["gross_mean"]) * 100)
    stress = float((t["gross_pct"] - cost * pass_rule["stress_cost_mult"]).mean())
    mid = pd.to_datetime(t["date"]).sort_values().iloc[len(t) // 2]
    h1 = t[pd.to_datetime(t["date"]) < mid]["net_pct"].mean()
    h2 = t[pd.to_datetime(t["date"]) >= mid]["net_pct"].mean()
    bysym = t.groupby("symbol")["net_pct"].agg(["count", "mean", "sum"]).sort_values("sum", ascending=False)
    pos = bysym["sum"].clip(lower=0)
    top_share = float(pos.iloc[0] / pos.sum()) if pos.sum() > 0 else float("nan")

    checks = [
        ("Look-ahead check", f"{len(la_bad)} mismatches out of {la_checked} bars recomputed on truncated data", len(la_bad) == 0),
        ("Trades", f"{S['n']} (need ≥{pass_rule['min_trades']})", S["n"] >= pass_rule["min_trades"]),
        ("Net mean per trade", f"{S['net_mean']:+.3f}% (need ≥{pass_rule['min_net_mean_pct']:+.2f}%)", S["net_mean"] >= pass_rule["min_net_mean_pct"]),
        ("Date-clustered bootstrap 95%", f"{lcb:+.3f} ~ {ucb:+.3f}%", (lcb > 0) or not pass_rule["boot_lcb_gt0"]),
        ("Percentile vs. random entries", f"{rnd_pct:.1f}% (random mean {np.nanmean(rnd):+.3f}%, need ≥{pass_rule['random_pctile_min']})", rnd_pct >= pass_rule["random_pctile_min"]),
        (f"Cost x{pass_rule['stress_cost_mult']:g}", f"{stress:+.3f}%", stress >= 0),
        ("First / second half, net", f"{h1:+.3f}% / {h2:+.3f}%", (h1 > 0 and h2 > 0) or not pass_rule["halves_positive"]),
    ]
    if len(bysym) >= 3:
        checks.append(("Profit concentration", f"{bysym.index[0]} {top_share*100:.0f}% (need ≤{pass_rule['max_top_symbol_share']*100:.0f}%)",
                       top_share <= pass_rule["max_top_symbol_share"]))
    passed = all(ok for _, _, ok in checks)
    verdict = "PASS" if passed else ("INVALID (look-ahead)" if la_bad else "FAIL")
    warns = []
    if S["win_rate"] >= 75:
        warns.append(f"Win rate {S['win_rate']:.0f}% — at 75%+ suspect bugs or look-ahead first")
    if S["gross_mean"] > 1.0:
        warns.append(f"Gross mean {S['gross_mean']:+.2f}% per trade — above 1%, hand-check 10 sample trades against raw bars")
    if fam_n > 3:
        warns.append(f"Trial #{fam_n} in family '{family}' — more than 3 (overfitting risk)")

    # --- report
    L = []
    L.append(f"# Audit report — {name} ({'confirm period, sealed, one-time' if mode=='confirm' else 'search period'})\n")
    L.append(f"**{verdict}.** Net {S['net_mean']:+.3f}% per trade after {cost}% cost · {S['n']} trades · gross {S['gross_mean']:+.3f}% "
             f"(beats random entries [{np.nanmean(rnd):+.3f}%] in {rnd_pct:.0f}% of runs).\n")
    L.append("## Decide")
    if la_bad:
        L.append("- **Do not trust these results.** The signal uses data from after the bar (see 'Suspected look-ahead bars'). Every number below is invalid. Fix the strategy code and re-run under a new name.")
    elif passed and mode == "search":
        L.append("- Decide whether to open the confirm period (`--confirm`, once per card; change numbers afterwards and it can never be reopened).")
    elif not passed:
        L.append("- Recommend dropping this card. To retry with different numbers, use a new name (max 3 per family) and write the numbers in the card before running.")
    else:
        L.append("- Decide whether to move to forward (paper) trading on new dates.")
    for w in warns:
        L.append(f"- ⚠ {w}")
    L.append("\n## Changed")
    L.append(f"- Card `{os.path.basename(card_path)}` (hash {h_card}) · strategy `{card['strategy_file']}` (hash {h_strat}). Logged to `{LEDGER}`.")
    L.append(f"- Trial count: #{fam_n} in this family · #{total_n} overall (the more you test, the more likely a lucky result).")
    L.append("\n## Found\n")
    L.append(table([(k, v, "✔" if ok else "✘") for k, v, ok in checks], ["Check", "Value", "Result"]))
    L.append("\n### Summary")
    L.append(table([("Trades / trading days", f"{S['n']} / {S['days']}"), ("Win rate (net > 0)", f"{S['win_rate']:.1f}%"),
                    ("Gross / net per trade", f"{S['gross_mean']:+.3f}% / {S['net_mean']:+.3f}%"),
                    ("Gross edge ÷ cost", f(S["edge_over_cost"], 2)),
                    ("Avg win / avg loss", f"{S['avg_win']:+.3f}% / {S['avg_loss']:+.3f}% (ratio {f(S['payoff'],2)})"),
                    ("Longest losing streak", S["max_consec_loss"]), ("Max drawdown (simple sum of trade %)", f"{S['max_dd_pct_sum']:.2f}%p"),
                    ("Exit reasons", ", ".join(f"{k} {v}" for k, v in t["why"].value_counts().items()))], ["Item", "Value"]))
    L.append("\n### By year")
    L.append(table([(y, len(x), f"{x['net_pct'].mean():+.3f}%", f"{(x['net_pct']>0).mean()*100:.0f}%") for y, x in t.groupby("year")],
                   ["Year", "Trades", "Net mean", "Win rate"]))
    L.append("\n### Long / short")
    L.append(table([("Long" if s > 0 else "Short", len(x), f"{x['net_pct'].mean():+.3f}%") for s, x in t.groupby("side")], ["Side", "Trades", "Net mean"]))
    L.append("\n### Top 10 symbols (net sum)")
    L.append(table([(s, int(r["count"]), f"{r['mean']:+.3f}%", f"{r['sum']:+.2f}%p") for s, r in bysym.head(10).iterrows()],
                   ["Symbol", "Trades", "Mean", "Sum"]))
    if la_bad:
        L.append("\n### Suspected look-ahead bars (first 10)")
        L.append(table([(s, ts, b, a_) for s, ts, b, a_ in la_bad[:10]], ["Symbol", "Bar", "Signal (full data)", "Signal (truncated)"]))
    L.append("\n### Engine assumptions")
    L.append("- Signals are confirmed at bar close -> entry at next bar open. If stop and target are both hit in one bar, the stop wins. If the open gaps past a level, fill at the open.")
    if intraday:
        L.append("- Random baseline: for each trade, same symbol, same day, same side, random entry time (same exits). This filters out directional drift (e.g. longs in a bull market).")
    else:
        L.append("- Random baseline (daily bars): same symbol and side, entry on a random day within the period (same exits).")
    L.append("- Bootstrap is clustered by date (several signals on one day = one bet). Real-world slippage must be included in the cost %.")
    L.append("- This is a historical backtest audit, not investment advice.")
    rep = os.path.join(a.out, f"{name}_{mode}_report.md")
    open(rep, "w", encoding="utf-8").write("\n".join(L))
    append_ledger(dict(time=dt.datetime.now().isoformat(timespec="seconds"), name=name, family=family, mode=mode,
                       card_hash=h_card, strategy_hash=h_strat, verdict=verdict, n=S["n"],
                       net_mean=round(S["net_mean"], 4), gross_mean=round(S["gross_mean"], 4), random_pctile=round(rnd_pct, 1)))
    print("\n".join(L[:3]))
    print(f"[report] {rep}")


if __name__ == "__main__":
    main()
