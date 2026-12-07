# -*- coding: utf-8 -*-
"""
ext_sentiment.py — 심리·예측시장 스냅샷 (매일 1줄씩 쌓기, 과거치 없음 → 전진 시험 전용)
  출처 아이디어·API 주소: TauricResearch/TradingAgents (Apache-2.0) dataflows/vendors 의
  stocktwits.py · reddit.py · polymarket.py 를 참고해 의존성 없이 다시 씀.
  1) StockTwits 종목 스트림 최근 30개 글의 '강세/약세' 표시 수 (SOXL, NVDA, SOXX)
  2) Reddit RSS(wallstreetbets·stocks·investing) 최근 7일 'SOXL' 언급 글 수
  3) Polymarket 공개 검색 'Fed' 상위 시장의 확률 (연준 결정 기대)
결과: research/data_ext/sentiment.csv (같은 날짜·시각대면 덮어쓰지 않고 한 줄 추가)
"""
import csv
import json
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

UA = "soxl-research/0.1 (personal research; based on TradingAgents vendors)"


def get(url, timeout=15):
    req = Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urlopen(req, timeout=timeout) as r:
        return r.read()


def stocktwits(sym):
    try:
        d = json.loads(get(f"https://api.stocktwits.com/api/2/streams/symbol/{sym}.json"))
        msgs = d.get("messages") or []
        bull = sum(1 for m in msgs if ((m.get("entities") or {}).get("sentiment") or {}).get("basic") == "Bullish")
        bear = sum(1 for m in msgs if ((m.get("entities") or {}).get("sentiment") or {}).get("basic") == "Bearish")
        newest = msgs[0].get("created_at") if msgs else ""
        oldest = msgs[-1].get("created_at") if msgs else ""
        return dict(n=len(msgs), bull=bull, bear=bear, span=f"{oldest}~{newest}")
    except Exception as e:  # noqa: BLE001
        return dict(err=str(e)[:80])


def reddit(term="SOXL", subs=("wallstreetbets", "stocks", "investing")):
    tot, per = 0, {}
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for s in subs:
        qs = urlencode({"q": term, "restrict_sr": "on", "sort": "new", "t": "week", "limit": 100})
        try:
            root = ET.fromstring(get(f"https://www.reddit.com/r/{s}/search.rss?{qs}"))
            n = len(root.findall("atom:entry", ns))
        except Exception:  # noqa: BLE001
            n = -1
        per[s] = n
        tot += max(n, 0)
        time.sleep(1.5)
    return dict(total=tot, **per)


def polymarket(topic="Fed", k=3):
    try:
        d = json.loads(get("https://gamma-api.polymarket.com/public-search?" + urlencode({"q": topic, "limit_per_type": 20})))
        out = []
        for ev in d.get("events") or []:
            for m in ev.get("markets") or []:
                if m.get("closed"):
                    continue
                try:
                    p = json.loads(m.get("outcomePrices") or "[]")
                    o = json.loads(m.get("outcomes") or "[]")
                    vol = float(m.get("volume") or 0)
                except Exception:  # noqa: BLE001
                    continue
                if p and o:
                    out.append((vol, m.get("question", "")[:70], f"{o[0]}={float(p[0]):.2f}"))
        out.sort(reverse=True)
        return [f"{q} [{pr}]" for _, q, pr in out[:k]]
    except Exception as e:  # noqa: BLE001
        return [f"err {str(e)[:60]}"]


def main():
    repo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Desktop" / "SOXL_cloud"
    out = repo / "research" / "data_ext" / "sentiment.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    row = {"snap_utc": datetime.now(timezone.utc).isoformat(timespec="minutes")}
    for sym in ("SOXL", "NVDA", "SOXX"):
        st = stocktwits(sym)
        for k, v in st.items():
            row[f"st_{sym}_{k}"] = v
        time.sleep(1)
    for k, v in reddit().items():
        row[f"rd_{k}"] = v
    row["poly_fed"] = " | ".join(polymarket())
    new = not out.exists()
    hdr = list(row)
    if not new:
        with open(out, encoding="utf-8") as f:
            old_hdr = next(csv.reader(f), [])
        hdr = old_hdr + [k for k in row if k not in old_hdr]
    rows = []
    if not new:
        with open(out, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    rows.append(row)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=hdr)
        w.writeheader()
        w.writerows(rows)
    print(f"[sentiment] {row}")


if __name__ == "__main__":
    main()
