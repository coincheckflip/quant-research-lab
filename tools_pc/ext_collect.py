# -*- coding: utf-8 -*-
"""
ext_collect.py - 탐색 엔진용 외부 데이터 수집 (무료, yfinance). daily_collect.ps1 이 매일 부른다.
  1) 지수·변동성 일봉: ^VIX ^VIX9D ^VVIX ^SOX SOXX QQQ  → research/data_ext/daily/<이름>.csv (5년치를 매번 통째로 갱신)
  2) SOXL 옵션 체인 스냅샷(가까운 만기 8개): research/data_ext/options/SOXL_YYYY-MM-DD.csv
     → 과거치는 무료로 못 구하므로 오늘부터 쌓는다. 같은 날짜 파일이 있으면 건너뜀(하루 1장).
     06:40 KST 실행분이 미국 장 마감 직후라 그날 미결제약정·내재변동성이 담긴다.
사용:  python ext_collect.py [--repo 경로]
"""
import argparse
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import yfinance as yf
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "yfinance"], check=False)
    import yfinance as yf
import pandas as pd

try:   # 윈도우 콘솔(cp949)에서 특수문자 출력 오류 방지 (2026-10-06)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

ET = timezone(timedelta(hours=-4))  # 대략값(파일 이름용 날짜만 씀)
DAILY = {"VIX": "^VIX", "VIX9D": "^VIX9D", "VVIX": "^VVIX", "SOX": "^SOX", "SOXX": "SOXX", "QQQ": "QQQ",
         # 2026-10-06 추가 (TradingAgents 의 거시 분석가 아이디어 - 과거치가 있어 날 필터로 백테스트 가능)
         "TNX": "^TNX", "IRX": "^IRX", "DXY": "DX-Y.NYB", "OIL": "CL=F", "NQ": "NQ=F", "GOLD": "GC=F", "SMH": "SMH"}


def log(m):
    print(f"[ext {datetime.now():%H:%M:%S}] {m}", flush=True)


def daily(out):
    out.mkdir(parents=True, exist_ok=True)
    for name, tk in DAILY.items():
        try:
            df = yf.download(tk, period="5y", interval="1d", progress=False, auto_adjust=False)
            if df is None or df.empty:
                log(f"{name}: 비어 있음")
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = [c[0] for c in df.columns]
            df.index.name = "date"
            df[["Open", "High", "Low", "Close", "Volume"]].to_csv(out / f"{name}.csv", float_format="%.4f")
            log(f"{name}: {len(df)}일 ~ {df.index[-1].date()}")
        except Exception as e:  # noqa: BLE001
            log(f"{name}: 실패 {e}")


def options(out, sym="SOXL", n_exp=8):
    out.mkdir(parents=True, exist_ok=True)
    day = datetime.now(ET).date()
    # 미국 장 마감 전(한국 오후 실행)이면 전날 장 데이터 → 전날 날짜로 저장
    if datetime.now(ET).hour < 16:
        day = day - timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    path = out / f"{sym}_{day}.csv"
    if path.exists():
        log(f"옵션 {path.name}: 이미 있음 - 건너뜀")
        return
    t = yf.Ticker(sym)
    rows = []
    spot = None
    try:
        spot = float(t.history(period="1d")["Close"].iloc[-1])
    except Exception:  # noqa: BLE001
        pass
    for exp in list(t.options)[:n_exp]:
        try:
            ch = t.option_chain(exp)
        except Exception as e:  # noqa: BLE001
            log(f"옵션 {exp}: 실패 {e}")
            continue
        for kind, df in (("C", ch.calls), ("P", ch.puts)):
            d = df[["strike", "lastPrice", "bid", "ask", "volume", "openInterest", "impliedVolatility", "lastTradeDate"]].copy()
            d.insert(0, "type", kind)
            d.insert(0, "expiry", exp)
            rows.append(d)
    if not rows:
        log("옵션: 받은 것 없음")
        return
    df = pd.concat(rows)
    df.insert(0, "spot", spot)
    df.insert(0, "snap_utc", datetime.now(timezone.utc).isoformat(timespec="minutes"))
    df.to_csv(path, index=False, float_format="%.4f")
    log(f"옵션 {path.name}: {len(df)}줄 · 만기 {df['expiry'].nunique()}개 · 기초자산 {spot}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path.home() / "Desktop" / "SOXL_cloud"))
    a = ap.parse_args()
    base = Path(a.repo) / "research" / "data_ext"
    daily(base / "daily")
    options(base / "options")
    try:   # 심리·예측시장 스냅샷 (과거치 없음, 매일 쌓기)
        import subprocess
        subprocess.run([sys.executable, str(Path(__file__).with_name("ext_sentiment.py")), a.repo], timeout=180)
    except Exception as e:  # noqa: BLE001
        log(f"sentiment 실패 {e}")
    log("끝")


if __name__ == "__main__":
    main()
