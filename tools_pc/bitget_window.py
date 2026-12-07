# bitget_window.py — 정해진 시간 구간(한국시간)의 비트겟 체결만 골라 거래대금·수수료를 계산한다.
# 사용: SOXL_연구 폴더에서
#   python bitget_window.py                                  (기본: 2026-10-30 02:00 ~ 2026-10-31 02:00 KST)
#   python bitget_window.py "2026-10-30 02:00" "2026-10-31 02:00"
# 먼저 bitget_fetch.py 로 최신 체결을 받아 bitget_fills.csv 를 갱신한 뒤 계산한다. 키 값은 출력하지 않음.
# 결과: 화면 요약 + bitget_window_<시작>_<끝>.csv (그 구간 체결 전체)

import csv, os, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KST = timezone(timedelta(hours=9))


def f(x):
    try:
        return float(x)
    except Exception:
        return 0.0


def main():
    a = sys.argv[1] if len(sys.argv) > 1 else "2026-10-30 02:00"
    b = sys.argv[2] if len(sys.argv) > 2 else "2026-10-31 02:00"
    t0 = datetime.strptime(a, "%Y-%m-%d %H:%M").replace(tzinfo=KST)
    t1 = datetime.strptime(b, "%Y-%m-%d %H:%M").replace(tzinfo=KST)
    ms0, ms1 = int(t0.timestamp() * 1000), int(t1.timestamp() * 1000)

    print("=== 1) 최신 체결 받기 (bitget_fetch.py) ===")
    import bitget_fetch
    bitget_fetch.main()

    src = os.path.join(HERE, "bitget_fills.csv")
    if not os.path.exists(src):
        sys.exit("[오류] bitget_fills.csv 가 없습니다.")
    with open(src, encoding="utf-8-sig") as fh:
        rows = [r for r in csv.DictReader(fh) if ms0 <= int(r["createdTime"] or 0) < ms1]
    rows.sort(key=lambda r: int(r["createdTime"]))

    print(f"\n=== 2) 구간 {a} ~ {b} (한국시간) ===")
    if not rows:
        print("이 구간 체결 0건. (TradFi 종목이 API 에 안 잡히는지 위 '[분류] 체결 n건' 줄을 확인)")
        return

    out = os.path.join(HERE, f"bitget_window_{t0:%Y%m%d%H%M}_{t1:%Y%m%d%H%M}.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("\n[체결 전체]  시각 / 종목 / 매수·매도 / 진입·청산 / 메이커·테이커 / 가격 / 수량 / 거래대금 / 수수료 / 실현손익")
    for r in rows:
        print(f"  {r['time_kst']}  {r['symbol']:<12} {r['side']:<4} {r['tradeSide']:<5} {r['tradeScope']:<5} "
              f"{f(r['execPrice']):>10.4f} {f(r['execQty']):>10.4f} {abs(f(r['execValue'])):>11.2f} "
              f"{f(r['fee']):>+9.4f} {f(r['execPnl']):>+9.4f}")

    vol = sum(abs(f(r["execValue"])) for r in rows)
    fee_net = sum(f(r["fee"]) for r in rows)
    fee_paid = sum(abs(f(r["fee"])) for r in rows)
    pnl = sum(f(r["execPnl"]) for r in rows)

    by = defaultdict(lambda: [0, 0.0, 0.0])
    for r in rows:
        k = r["tradeScope"] or "?"
        by[k][0] += 1
        by[k][1] += abs(f(r["execValue"]))
        by[k][2] += abs(f(r["fee"]))
    sy = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
    for r in rows:
        k = r["symbol"]
        sy[k][0] += 1
        sy[k][1] += abs(f(r["execValue"]))
        sy[k][2] += abs(f(r["fee"]))
        sy[k][3] += f(r["execPnl"])
    orders = len({r["orderId"] for r in rows})

    print("\n[합계]")
    print(f"  체결 {len(rows)}건 / 주문 {orders}개")
    print(f"  거래대금 합계(체결 금액 절댓값 합): {vol:,.2f} USDT")
    print(f"  수수료 합계(낸 금액): {fee_paid:,.4f} USDT   (부호 그대로 합: {fee_net:+,.4f})")
    print(f"  평균 수수료율: {fee_paid / vol * 100:.4f}%" if vol else "")
    print(f"  실현손익 합계(execPnl): {pnl:+,.4f} USDT   여기서 수수료를 또 빼면: {pnl - fee_paid:+,.4f} USDT"
          "  (execPnl 에 수수료가 이미 들어갔는지는 앱 화면과 대조해 확인)")
    print("\n[메이커/테이커]")
    for k, (n, v, fe) in sorted(by.items()):
        print(f"  {k:<6} 체결 {n}건  거래대금 {v:,.2f}  수수료 {fe:,.4f}  요율 {fe / v * 100 if v else 0:.4f}%")
    print("\n[종목별]")
    for k, (n, v, fe, p) in sorted(sy.items(), key=lambda x: -x[1][1]):
        print(f"  {k:<12} 체결 {n}건  거래대금 {v:,.2f}  수수료 {fe:,.4f}  실현손익 {p:+,.4f}")
    print(f"\n저장: {out}")


if __name__ == "__main__":
    main()
