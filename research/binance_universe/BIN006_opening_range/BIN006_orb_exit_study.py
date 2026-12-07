"""BIN006: frozen opening-range continuation and exit comparison.

Signals use only completed RTH bars. Historical archive through 2026-09-30 is
split Q2 (discovery) / Q3 (validation); public Oct 1-16 bars are also reported
separately as a cross-sectional exploratory check. No raw bars are saved.
"""
from __future__ import annotations

import importlib.util
import json
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "BIN002_equity_screen" / "BIN002_equity_screen.py"
spec = importlib.util.spec_from_file_location("bin002", BASE)
bin002 = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(bin002)

# Fixed before reading strategy-level Q2/Q3/October results. QQQ and SPY are
# relative-strength/broad-market controls, not members of the single-name pool.
LISTED = {
    "SNDKUSDT": date(2026, 4, 7), "MUUSDT": date(2026, 4, 7),
    "AMDUSDT": date(2026, 5, 6), "COINUSDT": date(2026, 2, 9),
    "NVDAUSDT": date(2026, 3, 26), "QQQUSDT": date(2026, 4, 6),
    "SPYUSDT": date(2026, 4, 6),
}
BAR_MS = 300_000
OCT_START = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
OCT_END = int(datetime(2026, 10, 17, tzinfo=timezone.utc).timestamp() * 1000)


def get_oct(symbol: str) -> pd.DataFrame:
    rows, cursor = [], OCT_START
    while cursor < OCT_END:
        query = urllib.parse.urlencode({"symbol": symbol, "interval": "5m", "startTime": cursor,
                                        "endTime": OCT_END - 1, "limit": 1500})
        req = urllib.request.Request("https://fapi.binance.com/fapi/v1/klines?" + query,
                                     headers={"User-Agent": "bin006-rth-research/1.0"})
        with urllib.request.urlopen(req, timeout=40) as resp:
            page = json.load(resp)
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
                                    "close_time_ms", "quote_volume", "trades", "taker_base",
                                    "taker_quote", "ignore"])
    df["open_time_ms"] = pd.to_numeric(df.open_time_ms).astype("int64")
    for col in ("open", "high", "low", "close", "volume", "quote_volume"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["open", "high", "low", "close", "volume"])
    df = df.drop_duplicates("open_time_ms").sort_values("open_time_ms")
    df["time"] = pd.to_datetime(df.open_time_ms, unit="ms", utc=True)
    return df.reset_index(drop=True)


def get_funding(symbol: str, listed: date) -> pd.DataFrame:
    start = int(datetime(listed.year, listed.month, listed.day, tzinfo=timezone.utc).timestamp() * 1000)
    rows, cursor = [], start
    while cursor < OCT_END:
        query = urllib.parse.urlencode({"symbol": symbol, "startTime": cursor,
                                        "endTime": OCT_END - 1, "limit": 1000})
        req = urllib.request.Request("https://fapi.binance.com/fapi/v1/fundingRate?" + query,
                                     headers={"User-Agent": "bin006-rth-research/1.0"})
        with urllib.request.urlopen(req, timeout=40) as resp:
            page = json.load(resp)
        if not page:
            break
        rows.extend(page)
        cursor = int(page[-1]["fundingTime"]) + 1
        if len(page) < 1000:
            break
        time.sleep(.12)
    if not rows:
        return pd.DataFrame(columns=["fundingTime", "fundingRate"])
    f = pd.DataFrame(rows)
    f["fundingTime"] = pd.to_numeric(f.fundingTime).astype("int64")
    f["fundingRate"] = pd.to_numeric(f.fundingRate)
    return f.drop_duplicates("fundingTime").sort_values("fundingTime").reset_index(drop=True)


def session_groups(df: pd.DataFrame):
    if df.empty:
        return {}
    et = df.time.dt.tz_convert("America/New_York")
    minute = et.dt.hour * 60 + et.dt.minute
    holidays = set(bin002.US_MARKET_CLOSED_2026)
    mask = ((et.dt.dayofweek < 5) & (~et.dt.strftime("%Y-%m-%d").isin(holidays)) &
            (minute >= 570) & (minute < 960))
    work = df.loc[mask].copy()
    work["day"] = et.loc[mask].dt.strftime("%Y-%m-%d").to_numpy()
    work["slot"] = ((et.loc[mask].dt.hour * 60 + et.loc[mask].dt.minute) - 570).to_numpy() // 5
    return {day: g.sort_values("open_time_ms").reset_index(drop=True)
            for day, g in work.groupby("day", sort=True)}


def period(day: str) -> str:
    if day < "2026-07-01":
        return "Q2"
    if day < "2026-10-01":
        return "Q3"
    return "Oct"


def simulate_exit(g: pd.DataFrame, entry_i: int, side: int, atr: float, mode: str):
    entry = float(g.open.iloc[entry_i])
    one_r = 1.25 * atr
    if not np.isfinite(one_r) or one_r <= 0 or one_r / entry > .018:
        return None
    stop = entry - side * one_r
    target = entry + side * 2 * one_r if mode == "fixed_2r" else None
    best_close = entry
    partial_done = False
    pnl = 0.0
    rem = 1.0
    exit_price = float(g.close.iloc[-1])
    exit_i = len(g) - 1
    reason = "session_close"
    for j in range(entry_i, len(g)):
        o, h, l, c = map(float, (g.open.iloc[j], g.high.iloc[j], g.low.iloc[j], g.close.iloc[j]))
        # Stops are live before each bar; stop wins any same-bar ambiguity.
        stopped = l <= stop if side > 0 else h >= stop
        if stopped:
            exit_price = min(o, stop) if side > 0 else max(o, stop)
            exit_i, reason = j, "stop_or_trail"
            pnl += rem * side * (exit_price / entry - 1)
            rem = 0.0
            break
        if mode == "fixed_2r" and target is not None:
            hit = h >= target if side > 0 else l <= target
            if hit:
                exit_price, exit_i, reason = target, j, "2R_target"
                pnl += rem * side * (exit_price / entry - 1)
                rem = 0.0
                break
        if mode == "partial_trail":
            partial = entry + side * 1.5 * one_r
            hit = (h >= partial) if side > 0 else (l <= partial)
            if hit and not partial_done:
                pnl += (1 / 3) * side * (partial / entry - 1)
                rem = 2 / 3
                partial_done = True
                reason = "partial_then_trail"
        # Trailing changes only after a fully completed bar; it applies next bar.
        if mode in ("partial_trail", "open_trail"):
            favorable = side * (c - entry)
            best_close = max(best_close, c) if side > 0 else min(best_close, c)
            if mode == "open_trail" and favorable >= one_r:
                trail = best_close - side * 2.5 * atr
                stop = max(stop, trail) if side > 0 else min(stop, trail)
            elif mode == "partial_trail" and partial_done:
                trail = best_close - side * 2.5 * atr
                stop = max(stop, trail) if side > 0 else min(stop, trail)
    if rem > 0:
        if mode == "partial_trail" and partial_done:
            exit_price, exit_i = float(g.close.iloc[-1]), len(g) - 1
            if reason == "partial_then_trail":
                reason = "partial_then_session_close"
        pnl += rem * side * (exit_price / entry - 1)
    # Sensitivity: all-in round-trip friction charged on full notional.
    return {"exit": exit_price, "exit_i": exit_i, "reason": reason,
            "gross_pct": pnl * 100, "net_cost010_pct": pnl * 100 - .10,
            "net_cost020_pct": pnl * 100 - .20,
            "bars_held": exit_i - entry_i + 1, "partial_taken": partial_done}


def trade_signals(symbol: str, groups, qqq_groups, funding):
    records, vol_hist = [], {slot: [] for slot in range(78)}
    for day, g in groups.items():
        q = qqq_groups.get(day)
        # Require full RTH bar coverage for clean next-open and end-of-day fills.
        if len(g) < 77 or int(g.slot.iloc[0]) != 0 or g.slot.nunique() < 77:
            continue
        qmap = {} if q is None else {int(s): (float(o), float(c)) for s, o, c in zip(q.slot, q.open, q.close)}
        if 0 not in qmap:
            continue
        highs, lows = g.high.to_numpy(float), g.low.to_numpy(float)
        opens, closes = g.open.to_numpy(float), g.close.to_numpy(float)
        vols, slots = g.volume.to_numpy(float), g.slot.to_numpy(int)
        times = g.open_time_ms.to_numpy(np.int64)
        tr = np.maximum(highs - lows, np.maximum(np.abs(highs - np.r_[opens[0], closes[:-1]]),
                                                   np.abs(lows - np.r_[opens[0], closes[:-1]])))
        atr = pd.Series(tr).rolling(14, min_periods=14).mean().to_numpy()
        typical = (highs + lows + closes) / 3
        vwap = np.cumsum(typical * vols) / np.maximum(np.cumsum(vols), 1e-12)
        or_hi, or_lo = float(highs[:3].max()), float(lows[:3].min())
        chosen = None
        for i in range(3, min(len(g) - 1, 60)):  # signal 09:45–14:25; next bar entry
            slot = int(slots[i])
            history = vol_hist[slot]
            if len(history) < 20 or not np.isfinite(atr[i]):
                continue
            rvol = vols[i] / max(float(np.median(history[-20:])), 1e-12)
            extension = abs(closes[i] - vwap[i]) / atr[i]
            # QQQ and candidate must have valid contemporaneous completed bars.
            et_time = pd.to_datetime(times[i], unit="ms", utc=True).tz_convert("America/New_York")
            qslot = (et_time.hour * 60 + et_time.minute - 570) // 5
            if qslot not in qmap:
                continue
            q_start = qmap.get(0, (np.nan, np.nan))[0]
            q_now = qmap[qslot][1]
            if not np.isfinite(q_start) or not np.isfinite(q_now) or q_start <= 0:
                continue
            symbol_move = closes[i] / opens[0] - 1
            qqq_move = q_now / q_start - 1
            rs = symbol_move - qqq_move
            long_ok = closes[i] > or_hi and closes[i] > vwap[i] and rs > 0
            short_ok = closes[i] < or_lo and closes[i] < vwap[i] and rs < 0
            if rvol < 1.5 or extension > 1.5 or not (long_ok or short_ok):
                continue
            if times[i + 1] - times[i] != BAR_MS:
                continue
            chosen = (i, 1 if long_ok else -1, rvol, rs, atr[i], or_hi, or_lo)
            break
        # Every day contributes volume to the clock-slot reference only after
        # the day's signal has been chosen, preventing same-day lookahead.
        for s, v in zip(slots, vols):
            vol_hist[int(s)].append(float(v))
        if chosen is None:
            continue
        i, side, rvol, rs, a, hi, lo = chosen
        entry_i = i + 1
        signal_time = pd.to_datetime(times[entry_i], unit="ms", utc=True).tz_convert("America/New_York")
        for mode in ("fixed_2r", "partial_trail", "open_trail"):
            result = simulate_exit(g, entry_i, side, a, mode)
            if result is None:
                continue
            entry_ms = int(times[entry_i])
            exit_bar_close_ms = int(times[result["exit_i"]]) + BAR_MS
            paid = funding[(funding.fundingTime > entry_ms) & (funding.fundingTime < exit_bar_close_ms)]
            funding_cost_pct = side * float(paid.fundingRate.sum()) * 100 if not paid.empty else 0.0
            result["funding_cost_pct"] = funding_cost_pct
            result["net_cost010_pct"] -= funding_cost_pct
            result["net_cost020_pct"] -= funding_cost_pct
            records.append({"symbol": symbol, "date_et": day, "period": period(day),
                            "mode": mode, "side": "long" if side > 0 else "short",
                            "signal_time_et": signal_time.isoformat(), "rvol": rvol,
                            "relative_strength_vs_qqq_pct": rs * 100,
                            "atr5m_pct": a / closes[i] * 100,
                            "entry_time_et": pd.to_datetime(times[entry_i], unit="ms", utc=True).tz_convert("America/New_York").isoformat(),
                            "entry": float(opens[entry_i]), "or_high": hi, "or_low": lo, **result})
    return records


def main():
    loaded = {}
    for sym, listed in LISTED.items():
        print(f"Downloading archive bars: {sym}", flush=True)
        raw, statuses = bin002.load_asset(sym, listed)
        print(f"  {len(raw):,} rows; {sum(s == 'ok' for _, s in statuses)} months available", flush=True)
        loaded[sym] = raw
    print("Fetching Oct holdout-period bars", flush=True)
    for sym in LISTED:
        oct_df = get_oct(sym)
        if not oct_df.empty:
            loaded[sym] = pd.concat([loaded[sym], oct_df], ignore_index=True).drop_duplicates("open_time_ms").sort_values("open_time_ms").reset_index(drop=True)
        print(f"  {sym}: {len(oct_df):,} Oct rows", flush=True)
    groups = {s: session_groups(d) for s, d in loaded.items()}
    qqq = groups["QQQUSDT"]
    rows = []
    for symbol in ("SNDKUSDT", "MUUSDT", "AMDUSDT", "COINUSDT", "NVDAUSDT"):
        print(f"Evaluating frozen ORB: {symbol}", flush=True)
        funding = get_funding(symbol, LISTED[symbol])
        print(f"  {len(funding)} funding settlements", flush=True)
        rows.extend(trade_signals(symbol, groups[symbol], qqq, funding))
    trades = pd.DataFrame(rows)
    trades.to_csv(ROOT / "BIN006_trades.csv", index=False, float_format="%.8f")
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
    summary.to_csv(ROOT / "BIN006_summary.csv", index=False, float_format="%.6f")
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
