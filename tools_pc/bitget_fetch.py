# bitget_fetch.py — 비트겟 통합계좌(UTA) 체결 내역을 읽기 전용으로 받아 CSV 로 쌓는다.
# 사용: SOXL_연구 폴더에서  python bitget_fetch.py
# bitget.env (없으면 .env) 에 BITGET_API_KEY / BITGET_API_SECRET / BITGET_PASSPHRASE 가 있어야 함. 키 값은 절대 출력하지 않음.
# 결과: bitget_fills.csv (체결 1건 = 1줄, execId 로 중복 제거하며 누적), 화면에는 요약만.

import base64, csv, hashlib, hmac, json, os, sys, time, urllib.parse, urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(HERE, "bitget.env")
if not os.path.exists(ENV):
    ENV = os.path.join(HERE, ".env")
OUT = os.path.join(HERE, "bitget_fills.csv")
BASE = "https://api.bitget.com"
PATH = "/api/v3/trade/fills"
KST = timezone(timedelta(hours=9))
FIELDS = ["execId", "orderId", "category", "symbol", "side", "tradeSide", "orderType", "tradeScope",
          "execPrice", "execQty", "execValue", "fee", "feeCoin", "execPnl", "createdTime", "time_kst"]


def load_env():
    keys = {}
    if not os.path.exists(ENV):
        sys.exit("[오류] bitget.env 파일이 없습니다: " + ENV)
    with open(ENV, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            keys[k.strip()] = v.strip().strip('"').strip("'")
    need = ["BITGET_API_KEY", "BITGET_API_SECRET", "BITGET_PASSPHRASE"]
    miss = [k for k in need if not keys.get(k)]
    if miss:
        sys.exit("[오류] " + os.path.basename(ENV) + " 에 없는 항목: " + ", ".join(miss))
    return keys["BITGET_API_KEY"], keys["BITGET_API_SECRET"], keys["BITGET_PASSPHRASE"]


def get(key, secret, phrase, params):
    qs = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
    ts = str(int(time.time() * 1000))
    pre = ts + "GET" + PATH + ("?" + qs if qs else "")
    sign = base64.b64encode(hmac.new(secret.encode(), pre.encode(), hashlib.sha256).digest()).decode()
    req = urllib.request.Request(BASE + PATH + ("?" + qs if qs else ""), headers={
        "ACCESS-KEY": key, "ACCESS-SIGN": sign, "ACCESS-TIMESTAMP": ts,
        "ACCESS-PASSPHRASE": phrase, "Content-Type": "application/json", "locale": "en-US"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode())
        except Exception:
            body = {"code": str(e.code), "msg": "HTTP " + str(e.code)}
        return body


def fetch_all(key, secret, phrase, category):
    rows, now = [], int(time.time() * 1000)
    day = 86400 * 1000
    # 최근 90일을 30일 구간 3개로
    for i in range(3):
        end = now - i * 30 * day
        start = end - 30 * day + 1
        cursor = None
        for _ in range(200):
            res = get(key, secret, phrase, {"category": category, "startTime": start, "endTime": end,
                                            "limit": 100, "cursor": cursor})
            if str(res.get("code")) != "00000":
                return None, f"code={res.get('code')} msg={res.get('msg')}"
            data = res.get("data") or {}
            lst = data.get("list") or []
            rows.extend(lst)
            nxt = data.get("cursor")
            if not lst or not nxt or nxt == cursor:
                break
            cursor = nxt
            time.sleep(0.12)
        time.sleep(0.12)
    return rows, None


def flat(r):
    fee = sum(float(x.get("fee") or 0) for x in (r.get("feeDetail") or []))
    coin = ",".join(sorted({x.get("feeCoin", "") for x in (r.get("feeDetail") or [])}))
    t = int(r.get("createdTime") or 0)
    return {"execId": r.get("execId"), "orderId": r.get("orderId"), "category": r.get("category"),
            "symbol": r.get("symbol"), "side": r.get("side"), "tradeSide": r.get("tradeSide"),
            "orderType": r.get("orderType"), "tradeScope": r.get("tradeScope"),
            "execPrice": r.get("execPrice"), "execQty": r.get("execQty"), "execValue": r.get("execValue"),
            "fee": f"{fee:.8f}", "feeCoin": coin, "execPnl": r.get("execPnl"), "createdTime": t,
            "time_kst": datetime.fromtimestamp(t / 1000, KST).strftime("%Y-%m-%d %H:%M:%S") if t else ""}


def main():
    key, secret, phrase = load_env()
    found, errors = {}, []
    # 주식 선물(TradFi)이 어느 분류로 잡히는지 몰라서, 분류 없이 한 번 + 선물 분류들로 한 번씩
    for cat in [None, "USDT-FUTURES", "USDC-FUTURES", "COIN-FUTURES"]:
        rows, err = fetch_all(key, secret, phrase, cat)
        label = cat or "(분류 없음)"
        if err:
            errors.append(f"{label}: {err}")
            continue
        print(f"[{label}] 체결 {len(rows)}건")
        for r in rows:
            found[r.get("execId")] = flat(r)

    if errors:
        print("\n[오류 응답]")
        for e in errors:
            print("  " + e)

    old = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                old[r["execId"]] = r
    before = len(old)
    old.update(found)
    rows = sorted(old.values(), key=lambda r: int(r["createdTime"] or 0))
    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    print(f"\n저장: {OUT}  (전체 {len(rows)}건, 새로 추가 {len(rows) - before}건)")
    if not rows:
        print("체결이 0건입니다. 오류 응답이 없다면 TradFi 종목이 이 API 에 안 잡히는 것일 수 있습니다.")
        return

    sym = defaultdict(int)
    for r in rows:
        sym[(r["category"], r["symbol"])] += 1
    print("\n[종목별 체결 수]")
    for (c, s), n in sorted(sym.items(), key=lambda x: -x[1]):
        print(f"  {s:<14} {c:<14} {n}건")

    day = defaultdict(lambda: [0.0, 0.0, 0])
    for r in rows:
        d = r["time_kst"][:10]
        day[d][0] += float(r["execPnl"] or 0)
        day[d][1] += float(r["fee"] or 0)
        day[d][2] += 1
    print("\n[날짜별 (한국시간) 청산 손익 / 수수료 / 체결 수]")
    for d in sorted(day):
        p, fee, n = day[d]
        print(f"  {d}  손익 {p:+.4f}  수수료 {fee:.4f}  체결 {n}")


if __name__ == "__main__":
    main()
