# -*- coding: utf-8 -*-
"""Databento 체결·호가(trades / tbbo) 견적 조회 (2026-10-21) — 데이터는 받지 않음, 크레딧 안 씀
API 키는 환경변수 DATABENTO_API_KEY 에서만 읽음 (출력·저장 안 함)
결과: 같은 폴더 databento_quote_tbbo.txt
"""
import os, sys, csv
import databento as db

here = os.path.dirname(os.path.abspath(__file__))
uni = [r["sym"] for r in csv.DictReader(open(os.path.join(here, "P4", "universe_m.csv"), encoding="utf-8-sig"))]
SETS = {"SOXL": ["SOXL"], "85종목+SOXL": sorted(set(uni + ["SOXL"]))}
PERIODS = {"8년 2018-05~2024-12": ("2018-05-01", "2024-12-01"),
           "1년 2023-12~2024-12": ("2023-12-01", "2024-12-01"),
           "1개월 2024-11": ("2024-11-01", "2024-12-01")}
DATASETS = ["XNAS.ITCH", "ARCX.PILLAR", "XNYS.PILLAR", "EQUS.MINI"]
SCHEMAS = ["trades", "tbbo", "ohlcv-1m"]   # ohlcv-1m 은 비교용

out = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

key = os.environ.get("DATABENTO_API_KEY")
if not key:
    sys.exit("DATABENTO_API_KEY 환경변수가 없음")
c = db.Historical(key)
p("종목 수:", {k: len(v) for k, v in SETS.items()})
for ds in DATASETS:
    try:
        rng = c.metadata.get_dataset_range(dataset=ds)
        sch = c.metadata.list_schemas(dataset=ds)
    except Exception as e:
        p(f"\n== {ds}: 조회 실패 {type(e).__name__}: {e}"); continue
    p(f"\n== {ds}  보관: {rng.get('start','?')} ~ {rng.get('end','?')}  · tbbo 있음: {'tbbo' in sch} · trades 있음: {'trades' in sch}")
    for sc in SCHEMAS:
        if sc not in sch: continue
        for sn, syms in SETS.items():
            for pn, (a, b) in PERIODS.items():
                a2 = max(a, str(rng.get("start", a))[:10])
                try:
                    cost = c.metadata.get_cost(dataset=ds, symbols=syms, schema=sc, start=a2, end=b)
                    size = c.metadata.get_billable_size(dataset=ds, symbols=syms, schema=sc, start=a2, end=b)
                    p(f"  {sc:9s} {sn:12s} {pn:20s} ${cost:,.2f}  ({size/1e9:,.2f} GB)" + ("" if a2 == a else f"  * {a2}부터"))
                except Exception as e:
                    p(f"  {sc:9s} {sn:12s} {pn:20s} 실패: {type(e).__name__}: {str(e)[:120]}")
open(os.path.join(here, "databento_quote_tbbo.txt"), "w", encoding="utf-8").write("\n".join(out))
p("\n저장: databento_quote_tbbo.txt")
