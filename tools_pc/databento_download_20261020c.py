import os, sys, shutil
import databento as db
CORE = ("AAPL APP GEV HOOD INTC LITE LRCX MSFT MSTR MU NVDA ORCL SMH TSM WDC "
        "AMAT AMD AMZN ASML AVGO BE DELL GOOGL LLY META MRVL NFLX PANW PLTR TSLA SNDK "
        "QQQ SOXL SOXX FB").split()
EXTRA = ("SPY IWM TQQQ SQQQ SOXS XLK XLF XLE ARKK TLT GLD EWY "
         "QCOM SMCI ARM ON MCHP TXN ADI NXPI KLAC MPWR TER ENTG SWKS COHR CRDO "
         "CRWD NOW COIN MARA RIOT SHOP UBER ABNB NET SNOW DDOG RBLX AFRM SOFI RIVN UPST "
         "ROKU ZS MDB TTD CRM ADBE INTU PYPL DKNG CVNA SPOT IONQ RKLB VST CEG").split()
budget = float(sys.argv[1]) - 5 if len(sys.argv) > 1 else None
c = db.Historical(os.environ["DATABENTO_API_KEY"])
here = os.getcwd(); base = os.path.join(here, "toss_data", "databento_1m")
log = open(os.path.join(base, "databento_download.log"), "a", encoding="utf-8")
def p(m): print(m, flush=True); log.write(m + "\n"); log.flush()
def rng(ds):
    r = c.metadata.get_dataset_range(dataset=ds); return str(r["start"])[:10], str(r["end"])[:10]
print("기간 확인 중...", flush=True)
xs, xe = rng("XNAS.ITCH"); ms, me = rng("EQUS.MINI")
JOBS = [("XNAS.ITCH", CORE, xs, xe), ("EQUS.MINI", CORE, ms, me),
        ("XNAS.ITCH", EXTRA, xs, xe), ("EQUS.MINI", EXTRA, ms, me)]
todo = []; total = 0.0
for ds, syms, s, e in JOBS:
    d = os.path.join(base, ds.replace(".", "_")); os.makedirs(d, exist_ok=True)
    left = [x for x in syms if not (os.path.exists(os.path.join(d, x + ".csv.gz")) or os.path.exists(os.path.join(d, x + ".csv")))]
    if not left: continue
    need = [x for x in left if not os.path.exists(os.path.join(d, x + ".dbn.zst"))]
    jc = c.metadata.get_cost(dataset=ds, symbols=need, schema="ohlcv-1m", start=s, end=e, stype_in="raw_symbol") if need else 0.0
    total += jc
    print(f"{ds} 남은 {len(left)}개 견적 ${jc:.2f}: {' '.join(left)}", flush=True)
    todo += [(ds, x, s, e, os.path.join(d, x)) for x in left]
p(f"\n=== 남은 {len(todo)}개, 견적 합계 ${total:.2f}")
if budget is None:
    sys.exit("견적만 출력. 받으려면 끝에 남은크레딧 숫자를 붙여 실행")
spent = 0.0
for i, (ds, sym, s, e, f) in enumerate(todo, 1):
    if shutil.disk_usage(here).free < 2e9: p("남은 공간 2GB 미만 → 멈춤"); break
    try:
        cost = 0.0
        if not os.path.exists(f + ".dbn.zst"):
            cost = c.metadata.get_cost(dataset=ds, symbols=[sym], schema="ohlcv-1m", start=s, end=e, stype_in="raw_symbol")
            if spent + cost > budget: p(f"[{i}/{len(todo)}] {ds} {sym} 건너뜀 (한도)"); continue
            print(f"[{i}/{len(todo)}] {ds} {sym} 받는 중 (${cost:.2f})...", flush=True)
            c.timeseries.get_range(dataset=ds, symbols=[sym], schema="ohlcv-1m", start=s, end=e,
                                   stype_in="raw_symbol", path=f + ".dbn.zst")
            spent += cost
        df = db.DBNStore.from_file(f + ".dbn.zst").to_df()
        if df.empty: p(f"[{i}/{len(todo)}] {ds} {sym} 0행"); continue
        df[["open", "high", "low", "close", "volume"]].to_csv(f + ".csv.gz.part", compression="gzip")
        os.replace(f + ".csv.gz.part", f + ".csv.gz"); os.remove(f + ".dbn.zst")
        p(f"[{i}/{len(todo)}] {ds} {sym} {len(df):,}행 {str(df.index.min())[:10]}~{str(df.index.max())[:10]} 누적 ${spent:.2f}")
    except Exception as ex:
        p(f"[{i}/{len(todo)}] {ds} {sym} 실패: {ex}")
p(f"끝. 이번 사용 ${spent:.2f}, 남은 공간 {shutil.disk_usage(here).free/1e9:.1f}GB")
