"""BIN007: broad prior-screen US equity/ETF pool on BIN006's fixed rule."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "BIN006_opening_range" / "BIN006_orb_exit_study.py"
spec = importlib.util.spec_from_file_location("bin006", BASE)
bin006 = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(bin006)
bin006.ROOT = ROOT

# Fixed full US-session research pool from BIN002; Korean listings are excluded
# because 10:05 ET is not their cash-market session. QQQ remains the control.
EXCLUDE = {"BTCUSDT", "ETHUSDT", "SOLUSDT", "XAUUSDT", "SAMSUNGUSDT", "SKHYNIXUSDT"}
POOL = {s: d for s, d in bin006.bin002.ASSETS.items() if s not in EXCLUDE}
bin006.LISTED = POOL


def main():
    loaded = {}
    for sym, listed in POOL.items():
        print(f"Downloading archive bars: {sym}", flush=True)
        try:
            raw, statuses = bin006.bin002.load_asset(sym, listed)
        except Exception as exc:
            print(f"  ERROR {type(exc).__name__}: {exc}", flush=True)
            raw = pd.DataFrame()
        print(f"  {len(raw):,} rows", flush=True)
        loaded[sym] = raw
    print("Fetching Oct 1-16 bars", flush=True)
    for sym in POOL:
        try:
            oct_df = bin006.get_oct(sym)
            if not oct_df.empty:
                loaded[sym] = pd.concat([loaded[sym], oct_df], ignore_index=True).drop_duplicates("open_time_ms").sort_values("open_time_ms").reset_index(drop=True)
            print(f"  {sym}: {len(oct_df):,} bars", flush=True)
        except Exception as exc:
            print(f"  {sym}: Oct ERROR {type(exc).__name__}: {exc}", flush=True)
    groups = {s: bin006.session_groups(d) for s, d in loaded.items()}
    qqq = groups.get("QQQUSDT", {})
    if not qqq:
        raise RuntimeError("QQQ control has no bars")
    rows = []
    controls = {"SPYUSDT", "QQQUSDT"}
    for sym in POOL:
        if sym in controls or not groups.get(sym):
            continue
        print(f"Evaluating: {sym}", flush=True)
        try:
            funding = bin006.get_funding(sym, POOL[sym])
            rows.extend(bin006.trade_signals(sym, groups[sym], qqq, funding))
        except Exception as exc:
            print(f"  EVALUATION ERROR {type(exc).__name__}: {exc}", flush=True)
    trades = pd.DataFrame(rows)
    trades.to_csv(ROOT / "BIN007_trades.csv", index=False, float_format="%.8f")
    if trades.empty:
        print("No trades formed", flush=True)
        return
    summary = trades.groupby(["symbol", "period", "mode"]).agg(
        trades=("gross_pct", "size"), mean_gross_pct=("gross_pct", "mean"),
        mean_funding_cost_pct=("funding_cost_pct", "mean"),
        mean_net_cost010_pct=("net_cost010_pct", "mean"),
        mean_net_cost020_pct=("net_cost020_pct", "mean"),
        median_net_cost020_pct=("net_cost020_pct", "median"),
        hit_rate_cost020_pct=("net_cost020_pct", lambda x: (x > 0).mean() * 100),
        sum_net_cost020_pct=("net_cost020_pct", "sum")).reset_index()
    summary.to_csv(ROOT / "BIN007_summary.csv", index=False, float_format="%.6f")
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
