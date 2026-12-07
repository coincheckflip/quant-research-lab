"""
종목 진단 스크립트 (범용)
=====================================================
MTNB 하나만 보던 mtnb_inspect.py를 아무 종목이나 볼 수 있게 일반화한 버전.
윌리엄스 %R -80 상향돌파가 뜬 시점마다 시그널 A/B 조건 중 어디서 통과/실패했는지
전부 컬럼으로 풀어서 보여줌. "신호 뜨고 계속 오르는 자리들"의 공통점을 찾기 위한 용도.

실행:
   python inspect_symbol.py GMEX
   python inspect_symbol.py           (심볼 안 주면 아래 DEFAULT_SYMBOL 사용)

결과:
   - 화면에는 윌리엄스 크로스가 뜬 지점들만 요약 표로 출력
   - toss_backtest_output/{심볼}_inspect.csv 에 전체 봉의 지표+조건 전부 저장
"""

import sys
import time
import os

import requests
import pandas as pd
import numpy as np

CLIENT_ID = os.environ.get("TOSS_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("TOSS_CLIENT_SECRET", "")

BASE_URL = "https://openapi.tossinvest.com"

DEFAULT_SYMBOL = "MTNB"
PAGES = 5              # 200봉 x 5페이지 = 최대 1000봉 (당일 전체 커버 목적)

WILLR_PERIOD = 7
EMA_FAST = 5
EMA_SLOW = 20
MACD_FAST, MACD_SLOW, MACD_SIGNAL = 5, 20, 120
MACD_NEG_STREAK = 3

PUMP_LOOKBACK_MIN = 60
PUMP_MIN_PCT = 15.0
LOWER_WICK_MIN_RATIO = 0.4
EMA_SLOW_TOUCH_TOLERANCE_PCT = 1.0
PULLBACK_VOLUME_MIN_RATIO = 0.15

VWAP_REQUIRE_RECLAIM = True
VWAP_MUST_HAVE_TOUCHED = True
VWAP_TOLERANCE_PCT = 0.3

OUT_DIR = "toss_backtest_output"
RATE_LIMIT_SLEEP = 0.25

_token_cache = {"token": None}


def get_token(force_refresh=False):
    if _token_cache["token"] and not force_refresh:
        return _token_cache["token"]
    r = requests.post(
        f"{BASE_URL}/oauth2/token",
        data={"grant_type": "client_credentials", "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET},
    )
    r.raise_for_status()
    _token_cache["token"] = r.json()["access_token"]
    return _token_cache["token"]


def api_get(path, params):
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(f"{BASE_URL}{path}", params=params, headers=headers)
    if r.status_code == 401:
        token = get_token(force_refresh=True)
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.get(f"{BASE_URL}{path}", params=params, headers=headers)
    if r.status_code == 429:
        wait = float(r.headers.get("Retry-After", 1))
        time.sleep(wait)
        return api_get(path, params)
    r.raise_for_status()
    return r.json()["result"]


def fetch_minute_candles(symbol, pages=PAGES):
    collected = []
    before = None
    for _ in range(pages):
        params = {"symbol": symbol, "interval": "1m", "count": 200, "adjusted": "true"}
        if before:
            params["before"] = before
        result = api_get("/api/v1/candles", params)
        candles = result.get("candles", [])
        if not candles:
            break
        collected.extend(candles)
        before = result.get("nextBefore")
        if not before:
            break
        time.sleep(RATE_LIMIT_SLEEP)

    if not collected:
        return pd.DataFrame()

    df = pd.DataFrame(collected).drop_duplicates(subset="timestamp")
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.tz_localize(None)
    for col in ["openPrice", "highPrice", "lowPrice", "closePrice", "volume"]:
        df[col] = pd.to_numeric(df[col])
    return df.sort_values("timestamp").reset_index(drop=True)


def add_session_vwap(df):
    df = df.copy()
    gaps = df["timestamp"].diff() > pd.Timedelta(hours=2)
    session_id = gaps.cumsum()
    typical_price = (df["highPrice"] + df["lowPrice"] + df["closePrice"]) / 3
    tp_vol = typical_price * df["volume"]
    df["vwap"] = tp_vol.groupby(session_id).cumsum() / df["volume"].groupby(session_id).cumsum()
    return df


def add_indicators(df):
    df = df.copy()
    df["ema5"] = df["closePrice"].ewm(span=EMA_FAST, adjust=False).mean()
    df["ema_slow"] = df["closePrice"].ewm(span=EMA_SLOW, adjust=False).mean()
    df = add_session_vwap(df)

    hh = df["highPrice"].rolling(WILLR_PERIOD).max()
    ll = df["lowPrice"].rolling(WILLR_PERIOD).min()
    df["willr"] = (hh - df["closePrice"]) / (hh - ll) * -100

    ema_fast_macd = df["closePrice"].ewm(span=MACD_FAST, adjust=False).mean()
    ema_slow_macd = df["closePrice"].ewm(span=MACD_SLOW, adjust=False).mean()
    df["macd"] = ema_fast_macd - ema_slow_macd
    df["macd_signal"] = df["macd"].ewm(span=MACD_SIGNAL, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    df["willr_prev"] = df["willr"].shift(1)
    df["willr_cross_up_80"] = (df["willr_prev"] < -80) & (df["willr"] >= -80)

    df["lower_wick_ratio"] = np.where(
        (df["highPrice"] - df["lowPrice"]) > 0,
        (np.minimum(df["openPrice"], df["closePrice"]) - df["lowPrice"]) / (df["highPrice"] - df["lowPrice"]),
        0,
    )
    return df


def diagnose(df):
    """각 봉마다 시그널 A/B 조건을 전부 계산해서 컬럼으로 붙임 (실제 스크립트의 detect_signals와 동일 로직,
    다만 진단을 위해 중간 조건들을 전부 별도 컬럼으로 노출함). 추가로 신호 시점 이후 forward 수익률도 계산."""
    df = add_indicators(df).reset_index(drop=True)

    rows = []
    for i in range(len(df)):
        row = df.iloc[i]
        rec = {
            "timestamp": row["timestamp"], "close": row["closePrice"], "volume": row["volume"],
            "willr": row["willr"], "ema5": row["ema5"], "ema_slow": row["ema_slow"],
            "vwap": row["vwap"], "macd_hist": row["macd_hist"],
            "lower_wick_ratio": row["lower_wick_ratio"],
            "willr_cross_up_80": bool(row["willr_cross_up_80"]),
        }

        had_pump = had_pullback = has_lower_wick = near_or_above_ema = volume_held = vwap_reclaimed = vwap_touched = None
        signal_a = signal_b = False

        if row["willr_cross_up_80"]:
            lookback_start = max(0, i - PUMP_LOOKBACK_MIN)
            window = df.iloc[lookback_start:i + 1]
            if len(window) > 5:
                pump_pct = (window["highPrice"].max() / window["closePrice"].iloc[0] - 1) * 100
                had_pump = pump_pct >= PUMP_MIN_PCT
                pump_idx = window["highPrice"].idxmax()
                pullback = df.iloc[pump_idx:i + 1]
                had_pullback = len(pullback) > 1 and pullback["closePrice"].iloc[-1] < pullback["closePrice"].iloc[0]

                near_ema_slow = abs(row["closePrice"] - row["ema_slow"]) / row["ema_slow"] * 100 <= EMA_SLOW_TOUCH_TOLERANCE_PCT
                above_ema_slow = row["closePrice"] >= row["ema_slow"] * (1 - EMA_SLOW_TOUCH_TOLERANCE_PCT / 100)
                has_lower_wick = row["lower_wick_ratio"] >= LOWER_WICK_MIN_RATIO
                near_or_above_ema = bool(near_ema_slow or above_ema_slow)

                pump_peak_vol = window["volume"].max()
                pullback_avg_vol = pullback["volume"].mean() if len(pullback) > 0 else 0
                volume_held = pump_peak_vol > 0 and (pullback_avg_vol / pump_peak_vol) >= PULLBACK_VOLUME_MIN_RATIO

                vwap_reclaimed = row["closePrice"] >= row["vwap"] * (1 - VWAP_TOLERANCE_PCT / 100)
                vwap_touched = (pullback["closePrice"] <= pullback["vwap"] * (1 + VWAP_TOLERANCE_PCT / 100)).any()

                signal_a = bool(had_pump and had_pullback and has_lower_wick and near_or_above_ema
                                and volume_held and vwap_reclaimed and vwap_touched)

            if i >= MACD_NEG_STREAK and not signal_a:
                recent_hist = df["macd_hist"].iloc[i - MACD_NEG_STREAK:i]
                signal_b = bool((recent_hist < 0).all())

        # 신호 시점 이후 4분/8분/15분 시점 수익률 (있는 만큼만) - 후속 확인 로직 검증용
        for horizon in (4, 8, 15):
            fwd = df.iloc[i + 1: i + 1 + horizon]
            if len(fwd) >= horizon:
                rec[f"fwd_{horizon}m_pct"] = (fwd["closePrice"].iloc[-1] / row["closePrice"] - 1) * 100
            else:
                rec[f"fwd_{horizon}m_pct"] = None

        rec.update({
            "had_pump": had_pump, "had_pullback": had_pullback, "has_lower_wick": has_lower_wick,
            "near_or_above_ema20": near_or_above_ema, "volume_held": volume_held,
            "vwap_reclaimed": vwap_reclaimed, "vwap_touched": vwap_touched,
            "signal_A": signal_a, "signal_B": signal_b,
        })
        rows.append(rec)

    return pd.DataFrame(rows)


def main():
    symbol = sys.argv[1].upper() if len(sys.argv) > 1 else DEFAULT_SYMBOL
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"{symbol} 1분봉 수집 중...")
    df = fetch_minute_candles(symbol)
    if df.empty:
        print("데이터 없음")
        return
    print(f"{len(df)}봉 수집됨 ({df['timestamp'].min()} ~ {df['timestamp'].max()})")

    diag = diagnose(df)
    out_path = f"{OUT_DIR}/{symbol}_inspect.csv"
    diag.to_csv(out_path, index=False)
    print(f"전체 결과 저장: {out_path}")

    crossed = diag[diag["willr_cross_up_80"]]
    print(f"\n윌리엄스 %R -80 상향돌파 지점: {len(crossed)}건")
    with pd.option_context("display.max_columns", None, "display.width", 220):
        print(crossed[["timestamp", "close", "willr", "ema_slow", "vwap", "macd_hist",
                        "had_pump", "had_pullback", "has_lower_wick", "near_or_above_ema20",
                        "volume_held", "vwap_reclaimed", "vwap_touched", "signal_A", "signal_B",
                        "fwd_4m_pct", "fwd_8m_pct", "fwd_15m_pct"]])


if __name__ == "__main__":
    main()
