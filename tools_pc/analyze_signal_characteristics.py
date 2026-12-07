"""
승자 시그널 특징 분석 스크립트
=====================================================
목적: toss_backtest_windows.py가 이미 만들어놓은 all_signals_with_outcomes.csv(86,000+ 건,
30분 결과 포함)를 가지고, "30분 내 최대상승률 WIN_THRESHOLD_PCT% 이상"인 시그널(승자)과
그렇지 않은 시그널(패자)을 나눠서, 지금 시그널 정의(윌리엄스/EMA/MACD/VWAP)에는 안 쓰는
추가 지표들(RSI, 볼린저밴드, 상대거래량, ATR, 캔들 모양, 눌림 깊이, 타이밍 등)을 계산해
두 그룹의 평균/중앙값을 비교한다. 목표는 "하루 10번 이내로, 대부분 수익권"이 되도록
시그널 조건을 더 좁힐 수 있는 단서를 찾는 것.

전제: toss_backtest_windows.py 백테스트가 이미 완료되어 toss_backtest_output/ 안에
all_signals_with_outcomes.csv 와 {symbol}_{date}_1min.csv 파일들이 있어야 함.
API 호출 전혀 없음(전부 로컬 캐시 파일만 사용) - 그래서 실행이 빠름.

실행: python analyze_signal_characteristics.py
결과:
  - 화면에 시그널 타입별(A/B) 승/패 그룹의 지표 비교 표 출력
  - toss_backtest_output/signal_features.csv 에 시그널별 전체 피처+승패 라벨 저장
    (나중에 엑셀이나 다른 분석 도구로 더 파고들 때 이 파일 쓰면 됨)
"""

import os
import numpy as np
import pandas as pd

OUT_DIR = "toss_backtest_output"
SIGNALS_CSV = f"{OUT_DIR}/all_signals_with_outcomes.csv"
WIN_THRESHOLD_PCT = 10.0   # 30분 내 최대상승률이 이 이상이면 "승자"

FEATURE_COLS = [
    "rsi14", "bb_pctb", "bb_width_pct", "rel_volume", "atr14_pct",
    "body_ratio", "upper_wick_ratio", "consec_up", "pct_off_session_high", "mins_since_session_start",
]


def load_signals():
    df = pd.read_csv(SIGNALS_CSV)
    before = len(df)
    # 재실행할 때마다 똑같은 결과가 파일 끝에 다시 쌓이는 문제가 있었어서, 완전 동일한 행은 중복 제거
    df = df.drop_duplicates(subset=["symbol", "date", "signal_type", "signal_time", "signal_idx"])
    print(f"시그널 로드: {before}행 -> 중복 제거 후 {len(df)}행")
    return df


def compute_extra_indicators(minute_df):
    df = minute_df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    delta = df["closePrice"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi14"] = 100 - (100 / (1 + rs))

    ma20 = df["closePrice"].rolling(20).mean()
    std20 = df["closePrice"].rolling(20).std()
    bb_upper = ma20 + 2 * std20
    bb_lower = ma20 - 2 * std20
    df["bb_pctb"] = (df["closePrice"] - bb_lower) / (bb_upper - bb_lower)
    df["bb_width_pct"] = (bb_upper - bb_lower) / ma20.replace(0, np.nan) * 100

    avg_vol20 = df["volume"].rolling(20).mean()
    df["rel_volume"] = df["volume"] / avg_vol20.replace(0, np.nan)

    high_low = df["highPrice"] - df["lowPrice"]
    high_close = (df["highPrice"] - df["closePrice"].shift()).abs()
    low_close = (df["lowPrice"] - df["closePrice"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr14 = tr.rolling(14).mean()
    df["atr14_pct"] = atr14 / df["closePrice"].replace(0, np.nan) * 100

    body = (df["closePrice"] - df["openPrice"]).abs()
    rng = (df["highPrice"] - df["lowPrice"]).replace(0, np.nan)
    df["body_ratio"] = body / rng
    df["upper_wick_ratio"] = (df["highPrice"] - df[["openPrice", "closePrice"]].max(axis=1)) / rng

    up = (df["closePrice"] > df["openPrice"]).astype(int)
    grp = (up != up.shift()).cumsum()
    df["consec_up"] = up.groupby(grp).cumsum() * up

    df["session_high_so_far"] = df["highPrice"].cummax()
    df["pct_off_session_high"] = (df["closePrice"] / df["session_high_so_far"] - 1) * 100

    df["mins_since_session_start"] = (df["timestamp"] - df["timestamp"].iloc[0]).dt.total_seconds() / 60

    return df


def main():
    signals = load_signals()
    signals["winner"] = signals["max_runup_pct"] >= WIN_THRESHOLD_PCT

    rows = []
    cache = {}
    missing = 0

    total = len(signals)
    for n, (_, sig) in enumerate(signals.iterrows(), 1):
        if n % 5000 == 0:
            print(f"  진행 {n}/{total}...")

        key = (sig["symbol"], sig["date"])
        path = f"{OUT_DIR}/{sig['symbol']}_{sig['date']}_1min.csv"

        if key not in cache:
            if not os.path.exists(path):
                cache[key] = None
            else:
                try:
                    mdf = pd.read_csv(path, parse_dates=["timestamp"])
                    cache[key] = compute_extra_indicators(mdf)
                except Exception:
                    cache[key] = None
        mdf = cache[key]
        if mdf is None:
            missing += 1
            continue

        idx = int(sig["signal_idx"])
        if idx >= len(mdf):
            missing += 1
            continue

        row = mdf.iloc[idx]
        rec = {
            "symbol": sig["symbol"], "date": sig["date"], "signal_type": sig["signal_type"],
            "signal_time": sig["signal_time"], "max_runup_pct": sig["max_runup_pct"],
            "close_30min_pct": sig["close_30min_pct"], "winner": sig["winner"],
        }
        for col in FEATURE_COLS:
            rec[col] = row.get(col)
        rows.append(rec)

    feat_df = pd.DataFrame(rows)
    out_path = f"{OUT_DIR}/signal_features.csv"
    feat_df.to_csv(out_path, index=False)
    print(f"\n분석 대상: {len(feat_df)}건 (원본 {total}건 중 {missing}건은 캐시된 1분봉 없어서 제외)")
    print(f"전체 피처 데이터 저장: {out_path}")

    for stype in sorted(feat_df["signal_type"].unique()):
        sub = feat_df[feat_df["signal_type"] == stype]
        win = sub[sub["winner"]]
        lose = sub[~sub["winner"]]
        win_rate = len(win) / len(sub) * 100 if len(sub) else 0
        print(f"\n{'=' * 70}")
        print(f"{stype}  (전체 {len(sub)}건 / 승자 {len(win)}건 / 승률 {win_rate:.1f}%, "
              f"기준: 30분내 최대상승률 >= {WIN_THRESHOLD_PCT}%)")
        print("=" * 70)
        summary = pd.DataFrame({
            "승자_중앙값": win[FEATURE_COLS].median(),
            "패자_중앙값": lose[FEATURE_COLS].median(),
            "승자_평균": win[FEATURE_COLS].mean(),
            "패자_평균": lose[FEATURE_COLS].mean(),
        })
        with pd.option_context("display.float_format", "{:.2f}".format):
            print(summary)


if __name__ == "__main__":
    main()
