"""backfill_long.py — 스윙(트랙 SW)·다종목(트랙 X) 연구용 긴 데이터 받기 (사용자 PC 에서 실행, 2026-10-14)
클라우드 연구 세션은 외부 인터넷이 막혀 있어서, 여기서 받아 research/data_ext/ 에 넣고 push 한다.

받는 것
  1) 일봉 최대 기간 (yfinance): SOXL SOXX ^SOX SMH QQQ TQQQ SPY UPRO DIA ^GSPC ^NDX ^VIX BTC-USD ETH-USD
     → research/data_ext/daily_long/<이름>.csv   (Date,Open,High,Low,Close,Volume — 배당·분할 조정)
  2) 코인 5분봉 2020-01 ~ 어제 (바이낸스 공개 API, 키 필요 없음): BTCUSDT ETHUSDT
     → research/data_ext/crypto/<심볼>_5m.csv.gz  (open_time_utc,open,high,low,close,volume)
     이미 받은 부분은 건너뛰고 이어 받음. 처음엔 몇 분 걸림.
실행: python research\\tools\\backfill_long.py         (SOXL_cloud 폴더에서)
"""
import csv, gzip, json, os, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # SOXL_cloud
OUT_D = ROOT / "research" / "data_ext" / "daily_long"
OUT_C = ROOT / "research" / "data_ext" / "crypto"
DAILY = ["SOXL", "SOXX", "^SOX", "SMH", "QQQ", "TQQQ", "SPY", "UPRO", "DIA", "^GSPC", "^NDX", "^VIX", "BTC-USD", "ETH-USD"]
COINS = ["BTCUSDT", "ETHUSDT"]


def daily():
    try:
        import yfinance as yf
    except ImportError:
        print("yfinance 없음 → pip install yfinance 후 다시 실행"); return False
    OUT_D.mkdir(parents=True, exist_ok=True)
    ok = True
    for t in DAILY:
        try:
            df = yf.Ticker(t).history(period="max", interval="1d", auto_adjust=True)
            if df is None or df.empty:
                print(f"  {t}: 비어 있음"); ok = False; continue
            name = t.replace("^", "IDX_").replace("-", "_")
            with open(OUT_D / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh); w.writerow(["Date", "Open", "High", "Low", "Close", "Volume"])
                for ix, r in df.iterrows():
                    w.writerow([ix.strftime("%Y-%m-%d"), f"{r['Open']:.6g}", f"{r['High']:.6g}", f"{r['Low']:.6g}", f"{r['Close']:.6g}", int(r.get("Volume", 0) or 0)])
            print(f"  {t}: {len(df)}일 ({df.index[0]:%Y-%m-%d} ~ {df.index[-1]:%Y-%m-%d})")
        except Exception as e:  # noqa: BLE001
            print(f"  {t}: 실패 {e}"); ok = False
    return ok


def get(url):
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "soxl-research"}), timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print(f"    재시도 {k + 1}: {e}"); time.sleep(3 + 3 * k)
    raise RuntimeError("바이낸스 응답 없음")


def crypto(sym):
    OUT_C.mkdir(parents=True, exist_ok=True)
    p = OUT_C / f"{sym}_5m.csv.gz"
    rows, start = [], int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    if p.exists():
        with gzip.open(p, "rt", newline="") as fh:
            rows = list(csv.reader(fh))[1:]
        if rows:
            start = int(rows[-1][0]) + 300_000
    end = int(datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).timestamp() * 1000)
    n0, cur = len(rows), start
    while cur < end:
        k = get(f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=5m&startTime={cur}&limit=1000")
        if not k:
            break
        for x in k:
            if x[0] >= end:
                break
            rows.append([str(x[0]), x[1], x[2], x[3], x[4], x[5]])
        cur = k[-1][0] + 300_000
        if len(rows) % 50_000 < 1000:
            print(f"    {sym}: {datetime.fromtimestamp(cur / 1000, timezone.utc):%Y-%m-%d} 까지 {len(rows):,}봉")
        time.sleep(0.15)
    with gzip.open(p, "wt", newline="") as fh:
        w = csv.writer(fh); w.writerow(["open_time_utc_ms", "open", "high", "low", "close", "volume"]); w.writerows(rows)
    print(f"  {sym}: 새로 {len(rows) - n0:,}봉 · 전체 {len(rows):,}봉 → {p.name} ({p.stat().st_size / 1e6:.1f}MB)")


if __name__ == "__main__":
    print("1) 일봉 최대 기간 (yfinance)"); daily()
    print("2) 코인 5분봉 (바이낸스)")
    for s in COINS:
        try:
            crypto(s)
        except Exception as e:  # noqa: BLE001
            print(f"  {s}: 실패 {e}")
    print("끝 — 이제 push_now.ps1 로 클라우드에 올리세요.")
