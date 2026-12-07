"""BIN001: descriptive Binance USD-M instrument-universe screen.

This script downloads public monthly 5-minute kline archives into memory only,
then writes summary artifacts beside this script. It never reads credentials,
places orders, or edits the SOXL harness/logs.
"""
from __future__ import annotations

import csv
import io
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA_END = date(2026, 10, 1)  # last complete archived month is September 2026
BAR_MS = 5 * 60 * 1000
ASSETS = {
    "BTCUSDT": date(2021, 1, 1),
    "ETHUSDT": date(2021, 1, 1),
    "SOLUSDT": date(2021, 1, 1),
    "XAUUSDT": date(2025, 12, 11),
    "TSLAUSDT": date(2026, 1, 28),
    "INTCUSDT": date(2026, 2, 2),
    "HOODUSDT": date(2026, 2, 2),
    "MSTRUSDT": date(2026, 2, 9),
    "AMZNUSDT": date(2026, 2, 9),
    "COINUSDT": date(2026, 2, 9),
    "PLTRUSDT": date(2026, 2, 9),
    "NVDAUSDT": date(2026, 3, 26),
    "METAUSDT": date(2026, 3, 26),
    "SPYUSDT": date(2026, 4, 6),
    "QQQUSDT": date(2026, 4, 6),
    "AAPLUSDT": date(2026, 4, 6),
    "TSMUSDT": date(2026, 4, 6),
    "MUUSDT": date(2026, 4, 7),
    "SNDKUSDT": date(2026, 4, 7),
    "MSFTUSDT": date(2026, 4, 20),
    "AVGOUSDT": date(2026, 4, 20),
    "AMDUSDT": date(2026, 5, 6),
    "QCOMUSDT": date(2026, 5, 6),
    "MRVLUSDT": date(2026, 5, 15),
    "ARMUSDT": date(2026, 5, 26),
    "WDCUSDT": date(2026, 5, 26),
    "SKHYNIXUSDT": date(2026, 6, 2),
    "SAMSUNGUSDT": date(2026, 6, 2),
    "AMATUSDT": date(2026, 6, 8),
    "ASMLUSDT": date(2026, 6, 11),
    "KLACUSDT": date(2026, 6, 22),
    "LRCXUSDT": date(2026, 6, 22),
    "SMHUSDT": date(2026, 7, 29),
}
PERIODS = [
    ("2021-2023", date(2021, 1, 1), date(2024, 1, 1)),
    ("2024-2025", date(2024, 1, 1), date(2026, 1, 1)),
    ("2026-01_to_09", date(2026, 1, 1), DATA_END),
    ("2026-Q2", date(2026, 4, 1), date(2026, 7, 1)),
    ("2026-Q3", date(2026, 7, 1), DATA_END),
]
CRYPTO = {"BTCUSDT", "ETHUSDT", "SOLUSDT"}
SEMI = {"INTCUSDT", "NVDAUSDT", "TSMUSDT", "MUUSDT", "SNDKUSDT", "AVGOUSDT", "AMDUSDT",
        "QCOMUSDT", "MRVLUSDT", "ARMUSDT", "WDCUSDT", "SKHYNIXUSDT", "SAMSUNGUSDT",
        "AMATUSDT", "ASMLUSDT", "KLACUSDT", "LRCXUSDT", "SMHUSDT"}
INDEX_ETF = {"SPYUSDT", "QQQUSDT"}
COMMODITY = {"XAUUSDT"}
US_MARKET_CLOSED_2026 = {
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25",
    "2026-06-19", "2026-07-03", "2026-09-07",
}


def category(symbol: str) -> str:
    if symbol in CRYPTO:
        return "crypto"
    if symbol in SEMI:
        return "semiconductor_equity_or_etf"
    if symbol in INDEX_ETF:
        return "broad_index_etf"
    if symbol in COMMODITY:
        return "commodity"
    return "other_equity"


def month_starts(first: date, end_exclusive: date):
    y, m = first.year, first.month
    while date(y, m, 1) < end_exclusive:
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def download_month(symbol: str, year: int, month: int):
    stamp = f"{year}-{month:02d}"
    url = (
        "https://data.binance.vision/data/futures/um/monthly/klines/"
        f"{symbol}/5m/{symbol}-5m-{stamp}.zip"
    )
    request = urllib.request.Request(url, headers={"User-Agent": "research-universe-screen/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                payload = response.read()
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                csv_names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
                if not csv_names:
                    return None, "empty-zip"
                with archive.open(csv_names[0]) as stream:
                    raw = pd.read_csv(stream, header=None, usecols=[0, 1, 2, 3, 4, 5, 7])
            raw.columns = ["open_time_ms", "open", "high", "low", "close", "volume", "quote_volume"]
            raw["open_time_ms"] = pd.to_numeric(raw["open_time_ms"], errors="coerce")
            for col in ("open", "high", "low", "close", "volume", "quote_volume"):
                raw[col] = pd.to_numeric(raw[col], errors="coerce")
            raw = raw.dropna().astype({"open_time_ms": "int64"})
            return raw, "ok"
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None, "not-published"
            if exc.code in (403, 451):
                return None, f"http-{exc.code}"
            if attempt == 4:
                return None, f"http-{exc.code}"
        except Exception as exc:  # network and archive transient errors
            if attempt == 4:
                return None, f"{type(exc).__name__}: {exc}"
        time.sleep(1 + attempt)
    return None, "retry-exhausted"


def load_asset(symbol: str, listed: date):
    frames, statuses = [], []
    for year, month in month_starts(listed, DATA_END):
        frame, status = download_month(symbol, year, month)
        statuses.append((f"{year}-{month:02d}", status))
        if frame is not None and not frame.empty:
            frames.append(frame)
        time.sleep(0.08)
    if not frames:
        return pd.DataFrame(), statuses
    df = pd.concat(frames, ignore_index=True)
    df = df.drop_duplicates("open_time_ms").sort_values("open_time_ms")
    df = df[(df.open_time_ms >= int(datetime.combine(listed, datetime.min.time(), timezone.utc).timestamp() * 1000))]
    df = df[(df.open_time_ms < int(datetime.combine(DATA_END, datetime.min.time(), timezone.utc).timestamp() * 1000))]
    df["time"] = pd.to_datetime(df.open_time_ms, unit="ms", utc=True)
    return df.reset_index(drop=True), statuses


def daily_efficiency(df: pd.DataFrame, time_col: str, key_col: str, session: str, period: str):
    if df.empty:
        return {"session": session, "period": period, "days": 0, "mean_abs_net_pct": np.nan,
                "median_efficiency": np.nan, "mean_efficiency": np.nan, "days_eff_ge_0_25": np.nan,
                "days_eff_ge_0_40": np.nan, "days_eff_ge_0_60": np.nan,
                "days_abs_net_ge_1pct": np.nan, "days_abs_net_ge_2pct": np.nan,
                "median_daily_notional_usdt": np.nan, "p10_daily_notional_usdt": np.nan}
    records = []
    for key, group in df.groupby(key_col, sort=True):
        group = group.sort_values(time_col)
        if len(group) < 2:
            continue
        net = np.log(group.close.iloc[-1] / group.open.iloc[0])
        close_log = np.log(group.close.to_numpy(dtype=float))
        path = abs(np.log(group.close.iloc[0] / group.open.iloc[0])) + np.abs(np.diff(close_log)).sum()
        eff = abs(net) / path if path > 0 else np.nan
        notional = float(group.quote_volume.to_numpy(dtype=float).sum())
        records.append((float(net), float(eff), notional))
    if not records:
        return {"session": session, "period": period, "days": 0, "mean_abs_net_pct": np.nan,
                "median_efficiency": np.nan, "mean_efficiency": np.nan, "days_eff_ge_0_25": np.nan,
                "days_eff_ge_0_40": np.nan, "days_eff_ge_0_60": np.nan,
                "days_abs_net_ge_1pct": np.nan, "days_abs_net_ge_2pct": np.nan,
                "median_daily_notional_usdt": np.nan, "p10_daily_notional_usdt": np.nan}
    vals = np.array(records, dtype=float)
    pct = (np.exp(vals[:, 0]) - 1) * 100
    return {"session": session, "period": period, "days": len(vals),
            "mean_abs_net_pct": float(np.mean(np.abs(pct))),
            "median_efficiency": float(np.nanmedian(vals[:, 1])),
            "mean_efficiency": float(np.nanmean(vals[:, 1])),
            "days_eff_ge_0_25": int(np.sum(vals[:, 1] >= .25)),
            "days_eff_ge_0_40": int(np.sum(vals[:, 1] >= .40)),
            "days_eff_ge_0_60": int(np.sum(vals[:, 1] >= .60)),
            "days_abs_net_ge_1pct": int(np.sum(np.abs(pct) >= 1)),
            "days_abs_net_ge_2pct": int(np.sum(np.abs(pct) >= 2)),
            "median_daily_notional_usdt": float(np.median(vals[:, 2])),
            "p10_daily_notional_usdt": float(np.quantile(vals[:, 2], .10))}


def bootstrap_ci(trades: pd.DataFrame, seed: int = 19, reps: int = 2000):
    if trades.empty:
        return np.nan, np.nan
    daily = trades.groupby("day").net_dir.agg(["sum", "count"]).to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    n = len(daily)
    boot = np.empty(reps)
    for b in range(reps):
        sample = daily[rng.integers(0, n, size=n)]
        boot[b] = sample[:, 0].sum() / sample[:, 1].sum()
    return float(np.quantile(boot, .025) * 100), float(np.quantile(boot, .975) * 100)


def momentum_screen(df: pd.DataFrame, symbol: str, period_name: str, h_bars: int,
                    session: str = "24/7"):
    """Past 30m sign, next-open entry, fixed holding horizon; non-overlapping samples."""
    chunks = []
    if df.empty:
        return None
    groups = [("all", df)]
    if session == "US_RTH":
        et = df.time.dt.tz_convert("America/New_York")
        minute = et.dt.hour * 60 + et.dt.minute
        open_day = ~et.dt.strftime("%Y-%m-%d").isin(US_MARKET_CLOSED_2026)
        mask = (et.dt.dayofweek < 5) & open_day & (minute >= 9 * 60 + 30) & (minute < 16 * 60)
        rth = df.loc[mask].copy()
        etr = et.loc[mask]
        rth["session_day"] = etr.dt.strftime("%Y-%m-%d").to_numpy()
        groups = list(rth.groupby("session_day", sort=True))
    else:
        groups = [("all", df)]
    for _, group in groups:
        group = group.reset_index(drop=True)
        if len(group) <= h_bars + 6:
            continue
        opens = group.open.to_numpy(dtype=float)
        closes = group.close.to_numpy(dtype=float)
        times = group.open_time_ms.to_numpy(dtype=np.int64)
        # Each sample is a fixed horizon apart, beginning with a 30m lookback.
        idx = np.arange(6, len(group) - h_bars, h_bars, dtype=int)
        contiguous = ((times[idx] - times[idx - 6]) == 6 * BAR_MS) & ((times[idx + h_bars] - times[idx]) == h_bars * BAR_MS)
        idx = idx[contiguous]
        if idx.size == 0:
            continue
        signal = closes[idx] / closes[idx - 6] - 1
        future = closes[idx + h_bars] / opens[idx + 1] - 1
        keep = np.isfinite(signal) & np.isfinite(future) & (signal != 0)
        idx, signal, future = idx[keep], signal[keep], future[keep]
        if idx.size == 0:
            continue
        day = pd.to_datetime(times[idx], unit="ms", utc=True).strftime("%Y-%m-%d")
        chunks.append(pd.DataFrame({"day": day, "signal": signal, "net_dir": np.sign(signal) * future}))
    if not chunks:
        return None
    trades = pd.concat(chunks, ignore_index=True)
    ci_low, ci_high = bootstrap_ci(trades, seed=19 + h_bars)
    return {"symbol": symbol, "period": period_name, "session": session, "horizon_h": h_bars / 12,
            "n": len(trades), "hit_rate_pct": float((trades.net_dir > 0).mean() * 100),
            "mean_gross_directional_pct": float(trades.net_dir.mean() * 100),
            "median_gross_directional_pct": float(trades.net_dir.median() * 100),
            "cluster_bootstrap_95_low_pct": ci_low, "cluster_bootstrap_95_high_pct": ci_high,
            "mean_abs_lookback30m_pct": float(trades.signal.abs().mean() * 100)}


def main():
    input_rows, momentum_rows, day_rows, coverage_rows = [], [], [], []
    for symbol, listed in ASSETS.items():
        print(f"Downloading {symbol} 5m archives from {listed} ...", flush=True)
        data, statuses = load_asset(symbol, listed)
        ok_months = sum(status == "ok" for _, status in statuses)
        failed = [(month, status) for month, status in statuses if status not in ("ok", "not-published")]
        coverage_rows.append({"symbol": symbol, "category": category(symbol), "listed_date_from_exchange_info": listed.isoformat(),
                              "first_bar_utc": data.time.min().isoformat() if not data.empty else "",
                              "last_bar_utc": data.time.max().isoformat() if not data.empty else "",
                              "bars_5m": len(data), "archive_months_ok": ok_months,
                              "missing_5m_slots_from_gaps": int(np.maximum(np.diff(data.open_time_ms.to_numpy()) // BAR_MS - 1, 0).sum()) if len(data) > 1 else 0,
                              "max_gap_minutes": int(np.diff(data.open_time_ms.to_numpy()).max() // 60_000) if len(data) > 1 else 0,
                              "archive_months_missing_or_error": ";".join(f"{m}:{s}" for m, s in failed)})
        if data.empty:
            continue
        data["utc_day"] = data.time.dt.strftime("%Y-%m-%d")
        is_equity = symbol not in (CRYPTO | COMMODITY)
        for pname, pstart, pend in PERIODS:
            period = data[(data.time.dt.date >= pstart) & (data.time.dt.date < pend)].copy()
            if period.empty:
                continue
            day_rows.append({"symbol": symbol, "category": category(symbol), **daily_efficiency(period, "time", "utc_day", "UTC_24h", pname)})
            if is_equity:
                et = period.time.dt.tz_convert("America/New_York")
                mins = et.dt.hour * 60 + et.dt.minute
                open_day = ~et.dt.strftime("%Y-%m-%d").isin(US_MARKET_CLOSED_2026)
                rthmask = (et.dt.dayofweek < 5) & open_day & (mins >= 570) & (mins < 960)
                rth = period.loc[rthmask].copy()
                rth["et_day"] = et.loc[rthmask].dt.strftime("%Y-%m-%d").to_numpy()
                day_rows.append({"symbol": symbol, "category": category(symbol), **daily_efficiency(rth, "time", "et_day", "US_RTH", pname)})
            for h in (12, 36, 72):
                res = momentum_screen(period, symbol, pname, h, "24/7")
                if res:
                    res["category"] = category(symbol)
                    momentum_rows.append(res)
                if is_equity and h in (12, 36):
                    res = momentum_screen(period, symbol, pname, h, "US_RTH")
                    if res:
                        res["category"] = category(symbol)
                        momentum_rows.append(res)
        del data
    pd.DataFrame(coverage_rows).to_csv(ROOT / "coverage.csv", index=False)
    pd.DataFrame(momentum_rows).to_csv(ROOT / "momentum_screen.csv", index=False, float_format="%.6f")
    pd.DataFrame(day_rows).to_csv(ROOT / "daily_directionality.csv", index=False, float_format="%.6f")
    print("Wrote coverage.csv, momentum_screen.csv, daily_directionality.csv", flush=True)


if __name__ == "__main__":
    main()
