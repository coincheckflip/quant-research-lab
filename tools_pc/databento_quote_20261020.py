# -*- coding: utf-8 -*-
"""Databento 1분봉 견적 조회 (2026-10-20, 데이터는 받지 않음 / 크레딧 안 씀)
실행 전: pip install databento
API 키는 환경변수 DATABENTO_API_KEY 에서만 읽음 (채팅·파일에 적지 말 것)
결과: 같은 폴더 databento_quote.txt
"""
import os, sys
import databento as db

SYMBOLS = ("AAPL APP GEV HOOD INTC LITE LRCX MSFT MSTR MU NVDA ORCL SMH TSM WDC "
           "AMAT AMD AMZN ASML AVGO BE DELL GOOGL LLY META MRVL NFLX PANW PLTR TSLA SNDK "
           "QQQ SOXL SOXX").split()
WANT_START = "2018-05-01"
END = "2024-12-01"          # 토스 데이터(2024-10~)와 겹치는 2개월 포함 → 비교용
CANDIDATES = ["XNAS.ITCH", "EQUS.MINI", "EQUS.ALL", "EQUS.MAX", "XNYS.PILLAR", "ARCX.PILLAR"]

out = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

key = os.environ.get("DATABENTO_API_KEY")
if not key:
    sys.exit("DATABENTO_API_KEY 환경변수가 없음. PowerShell: setx DATABENTO_API_KEY \"키\" 후 새 창에서 실행")
c = db.Historical(key)

try:
    ds_all = c.metadata.list_datasets()
    p("사용 가능한 데이터셋:", ", ".join(ds_all))
except Exception as e:
    ds_all = []; p("list_datasets 실패:", e)

for ds in CANDIDATES:
    if ds_all and ds not in ds_all:
        continue
    p("\n==", ds)
    try:
        schemas = c.metadata.list_schemas(dataset=ds)
        if "ohlcv-1m" not in schemas:
            p("  ohlcv-1m 없음"); continue
        rng = c.metadata.get_dataset_range(dataset=ds)
        start = max(WANT_START, str(rng["start"])[:10])
        p("  보관 기간:", rng["start"], "~", rng["end"], "/ 견적 기간:", start, "~", END)
        cost = c.metadata.get_cost(dataset=ds, symbols=SYMBOLS, schema="ohlcv-1m",
                                   start=start, end=END, stype_in="raw_symbol")
        size = c.metadata.get_billable_size(dataset=ds, symbols=SYMBOLS, schema="ohlcv-1m",
                                            start=start, end=END, stype_in="raw_symbol")
        p(f"  전체 {len(SYMBOLS)}종목 견적: ${cost:,.2f}  (청구 크기 {size/1e9:.2f} GB)")
        # 종목 하나 견적 (어디서 비용이 큰지 감 잡기)
        one = c.metadata.get_cost(dataset=ds, symbols=["NVDA"], schema="ohlcv-1m",
                                  start=start, end=END, stype_in="raw_symbol")
        p(f"  NVDA 한 종목: ${one:,.2f}")
    except Exception as e:
        p("  실패:", e)

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "databento_quote.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n저장: databento_quote.txt")
