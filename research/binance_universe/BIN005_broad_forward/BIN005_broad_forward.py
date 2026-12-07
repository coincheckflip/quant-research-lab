"""BIN005: broad RTH universe check of the already-frozen BIN003 momentum rule.

This applies one identical rule to the whole prior US-equity discovery pool on
2026-10-01..16. It is a cross-sectional diagnostic, not a fresh untouched test
for symbols already examined in BIN002/BIN003.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
BASE_SCRIPT = ROOT.parent / "BIN003_stock_forward_check.py"
spec = importlib.util.spec_from_file_location("bin003", BASE_SCRIPT)
bin003 = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(bin003)

SYMBOLS = [
    "TSLAUSDT", "INTCUSDT", "HOODUSDT", "MSTRUSDT", "AMZNUSDT", "COINUSDT",
    "PLTRUSDT", "NVDAUSDT", "METAUSDT", "SPYUSDT", "QQQUSDT", "AAPLUSDT",
    "TSMUSDT", "MUUSDT", "SNDKUSDT", "MSFTUSDT", "AVGOUSDT", "AMDUSDT",
    "QCOMUSDT", "MRVLUSDT", "ARMUSDT", "WDCUSDT", "AMATUSDT", "ASMLUSDT",
    "KLACUSDT", "LRCXUSDT", "SMHUSDT",
]


def main():
    rows = []
    for symbol in SYMBOLS:
        print(f"Fetching forward bars: {symbol}", flush=True)
        bars = bin003.get_klines(symbol)
        trades = bin003.evaluate(symbol, bars)
        print(f"  {len(bars):,} bars, {len(trades)} trades", flush=True)
        rows.extend(trades)
    detail = pd.DataFrame(rows)
    detail.to_csv(ROOT / "BIN005_oct_broad_trades.csv", index=False, float_format="%.8f")
    if detail.empty:
        print("No trades formed", flush=True)
        return
    summary = detail.groupby("symbol").gross_directional_return_pct.agg(
        trades="size", mean_pct="mean", median_pct="median",
        hit_rate_pct=lambda x: (x > 0).mean() * 100,
        sum_pct="sum").reset_index()
    summary = summary.sort_values("mean_pct", ascending=False)
    summary.to_csv(ROOT / "BIN005_oct_broad_summary.csv", index=False, float_format="%.6f")
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
