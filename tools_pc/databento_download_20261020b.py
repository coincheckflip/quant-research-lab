# -*- coding: utf-8 -*-
"""Databento 1분봉 다운로드 v2 (2026-10-20) — 무료 크레딧 $125 안에서 우선순위대로
API 키: 환경변수 DATABENTO_API_KEY
저장: toss_data/databento_1m/<데이터셋>/<종목>.csv  (ts_event = UTC, 분할 미반영 원본)
- 종목마다 받기 전에 견적 → 누적이 CAP 을 넘으면 그 종목부터 건너뜀
- 이미 받은 파일은 건너뜀(끊겨도 다시 실행하면 이어 받음, 이미 받은 건 비용에 안 더함)
- 마지막에 스프레드(호가) 데이터 1개월 견적만 출력(받지 않음)
"""
import os, sys, datetime as dt
import databento as db

CAP = 110.0   # 누적 견적 상한($). 크레딧 125 에서 여유 15 남김

CORE = ("AAPL APP GEV HOOD INTC LITE LRCX MSFT MSTR MU NVDA ORCL SMH TSM WDC "
        "AMAT AMD AMZN ASML AVGO BE DELL GOOGL LLY META MRVL NFLX PANW PLTR TSLA SNDK "
        "QQQ SOXL SOXX FB").split()          # FB = META 의 2022-06 이전 티커
EXTRA = (
    # 지수·섹터 ETF
    "SPY IWM TQQQ SQQQ SOXS XLK XLF XLE ARKK TLT GLD EWY "
    # 반도체
    "QCOM SMCI ARM ON MCHP TXN ADI NXPI KLAC MPWR TER ENTG SWKS COHR CRDO "
    # 고변동 기술·성장
    "CRWD NOW COIN MARA RIOT SHOP UBER ABNB NET SNOW DDOG RBLX AFRM SOFI RIVN UPST "
    "ROKU ZS MDB TTD CRM ADBE INTU PYPL DKNG CVNA SPOT IONQ RKLB VST CEG"
).split()

key = os.environ.get("DATABENTO_API_KEY")
if not key:
    sys.exit("DATABENTO_API_KEY 환경변수 없음")
c = db.Historical(key)
here = os.path.dirname(os.path.abspath(__file__))
base = os.path.join(here, "toss_data", "databento_1m"); os.makedirs(base, exist_ok=True)
log = open(os.path.join(base, "databento_download.log"), "a", encoding="utf-8")
def p(m):
    print(m); log.write(m + "\n"); log.flush()

def rng(ds):
    r = c.metadata.get_dataset_range(dataset=ds)
    return str(r["start"])[:10], str(r["end"])[:10]

xs, xe = rng("XNAS.ITCH")
ms, me = rng("EQUS.MINI")
JOBS = [  # 우선순위 순
    ("XNAS.ITCH", CORE,  xs, xe),
    ("EQUS.MINI", CORE,  ms, me),
    ("XNAS.ITCH", EXTRA, xs, xe),
    ("EQUS.MINI", EXTRA, ms, me),
]
p(f"\n=== 시작 {dt.datetime.now():%Y-%m-%d %H:%M}  CAP ${CAP}")
spent = 0.0
for ds, syms, s, e in JOBS:
    d = os.path.join(base, ds.replace(".", "_")); os.makedirs(d, exist_ok=True)
    p(f"\n== {ds} {s}~{e} ({len(syms)}종목)")
    for sym in syms:
        fp = os.path.join(d, f"{sym}.csv")
        if os.path.exists(fp) and os.path.getsize(fp) > 0:
            continue
        try:
            cost = c.metadata.get_cost(dataset=ds, symbols=[sym], schema="ohlcv-1m",
                                       start=s, end=e, stype_in="raw_symbol")
        except Exception as ex:
            p(f"{ds} {sym} 견적 실패: {ex}"); continue
        if spent + cost > CAP:
            p(f"{ds} {sym} 건너뜀 (누적 ${spent:.2f} + ${cost:.2f} > CAP)"); continue
        try:
            df = c.timeseries.get_range(dataset=ds, symbols=[sym], schema="ohlcv-1m",
                                        start=s, end=e, stype_in="raw_symbol").to_df()
            spent += cost
            if df.empty:
                p(f"{ds} {sym} 0행 (${cost:.2f})"); continue
            df = df[["open", "high", "low", "close", "volume"]]
            df.to_csv(fp + ".part"); os.replace(fp + ".part", fp)
            p(f"{ds} {sym} {len(df):,}행 {str(df.index.min())[:10]}~{str(df.index.max())[:10]} "
              f"${cost:.2f} 누적 ${spent:.2f}")
        except Exception as ex:
            p(f"{ds} {sym} 실패: {ex}")

p(f"\n이번 실행 사용 견적 합계 ${spent:.2f}")

# 참고: 비용 모형(Q5)용 호가 데이터 견적만 — 받지 않음
try:
    one = ["NVDA", "MU", "LRCX", "MSTR", "QQQ"]
    for sch in ["tbbo", "bbo-1m"]:
        q = c.metadata.get_cost(dataset="EQUS.MINI", symbols=one, schema=sch,
                                start="2026-09-01", end="2026-10-01", stype_in="raw_symbol")
        p(f"[견적만] EQUS.MINI {sch} 5종목 2026-09 한 달: ${q:.2f}")
except Exception as ex:
    p(f"[견적만] 호가 견적 실패: {ex}")
log.close()
print("끝. 로그: toss_data/databento_1m/databento_download.log")
