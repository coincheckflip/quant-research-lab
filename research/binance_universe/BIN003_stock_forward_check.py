"""BIN003: frozen forward check of selected US-equity TradFi contracts.

Selection rule was fixed from the preceding cross-asset screen:
at the 10:05 ET bar close, take the sign of the 30-minute close-to-close move
from the 09:35 close; enter the next 5-minute bar open and exit 3 hours later.
The dates 2026-10-01 through 2026-10-16 were not part of BIN002 archives.
"""
from __future__ import annotations

import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
SYMBOLS = ["MUUSDT", "SNDKUSDT", "NVDAUSDT"]
BAR_MS = 300_000
START_MS = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
END_MS = int(datetime(2026, 10, 17, tzinfo=timezone.utc).timestamp() * 1000)


def get_klines(symbol: str) -> pd.DataFrame:
    rows, cursor = [], START_MS
    while cursor < END_MS:
        query = urllib.parse.urlencode({"symbol": symbol, "interval": "5m", "startTime": cursor,
                                        "endTime": END_MS - 1, "limit": 1500})
        req = urllib.request.Request("https://fapi.binance.com/fapi/v1/klines?" + query,
                                     headers={"User-Agent": "research-forward-check/1.0"})
        with urllib.request.urlopen(req, timeout=30) as response:
            page = __import__("json").load(response)
        if not page:
            break
        rows.extend(page)
        cursor = int(page[-1][0]) + BAR_MS
        if len(page) < 1500:
            break
        time.sleep(.12)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows, columns=["open_time_ms", "open", "high", "low", "close", "volume",
                                    "close_time_ms", "quote_volume", "trades", "taker_buy_volume",
                                    "taker_buy_quote_volume", "ignore"])
    df["open_time_ms"] = pd.to_numeric(df.open_time_ms).astype("int64")
    for col in ("open", "high", "low", "close", "volume", "quote_volume"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["open", "close"]).drop_duplicates("open_time_ms").sort_values("open_time_ms")
    df = df[(df.open_time_ms >= START_MS) & (df.open_time_ms < END_MS)].copy()
    df["time_utc"] = pd.to_datetime(df.open_time_ms, unit="ms", utc=True)
    df["time_et"] = df.time_utc.dt.tz_convert("America/New_York")
    return df.reset_index(drop=True)


def evaluate(symbol: str, df: pd.DataFrame):
    rows = []
    if df.empty:
        return rows
    closed_2026 = set()  # No full NYSE market-close holidays fall in this forward window.
    df = df[(df.time_et.dt.dayofweek < 5) & (~df.time_et.dt.strftime("%Y-%m-%d").isin(closed_2026))].copy()
    for day, g in df.groupby(df.time_et.dt.strftime("%Y-%m-%d"), sort=True):
        g = g.sort_values("open_time_ms").reset_index(drop=True)
        local = g.time_et.dt.hour * 60 + g.time_et.dt.minute
        g = g[(local >= 570) & (local < 960)].reset_index(drop=True)
        if len(g) < 43:
            continue
        # Row 6 starts 10:00 ET; its close is the signal timestamp, 10:05 ET.
        i, h = 6, 36
        if g.time_et.iloc[0].hour * 60 + g.time_et.iloc[0].minute != 570:
            continue
        if g.time_et.iloc[i].hour * 60 + g.time_et.iloc[i].minute != 600:
            continue
        if g.time_et.iloc[i + 1].hour * 60 + g.time_et.iloc[i + 1].minute != 605:
            continue
        if g.open_time_ms.iloc[i] - g.open_time_ms.iloc[0] != 6 * BAR_MS:
            continue
        if g.open_time_ms.iloc[i + h] - g.open_time_ms.iloc[i] != h * BAR_MS:
            continue
        signal = float(g.close.iloc[i] / g.close.iloc[i - 6] - 1)
        entry = float(g.open.iloc[i + 1])
        exit_price = float(g.close.iloc[i + h])
        direction = 1 if signal > 0 else -1 if signal < 0 else 0
        if direction == 0:
            continue
        ret = direction * (exit_price / entry - 1)
        rows.append({"symbol": symbol, "date_et": day, "signal_30m_pct": signal * 100,
                     "side": "long" if direction > 0 else "short", "entry_time_et": g.time_et.iloc[i + 1].isoformat(),
                     "entry": entry, "exit_time_et": g.time_et.iloc[i + h].isoformat(), "exit": exit_price,
                     "gross_directional_return_pct": ret * 100,
                     "quote_volume_entry_bar_usdt": float(g.quote_volume.iloc[i + 1])})
    return rows


def main():
    all_rows = []
    for symbol in SYMBOLS:
        print(f"Fetching forward bars: {symbol}", flush=True)
        bars = get_klines(symbol)
        print(f"  {len(bars):,} bars", flush=True)
        all_rows.extend(evaluate(symbol, bars))
    detail = pd.DataFrame(all_rows)
    detail.to_csv(ROOT / "BIN003_oct_forward_trades.csv", index=False, float_format="%.8f")
    if detail.empty:
        print("No trades formed", flush=True)
        return
    summary = detail.groupby("symbol").gross_directional_return_pct.agg(
        trades="size", mean_pct="mean", median_pct="median", hit_rate=lambda x: (x > 0).mean() * 100,
        total_pct="sum").reset_index()
    summary.to_csv(ROOT / "BIN003_oct_forward_summary.csv", index=False, float_format="%.6f")
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
