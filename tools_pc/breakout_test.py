#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
breakout_test.py — VWAP 을 큰 몸통으로 뚫은 5분봉, 그 뒤 어떻게 됐나 (토스 1분봉 1년치, API 호출 없음)
=====================================================================================================

신호: 정규장(ET 09:35~15:30) 5분봉이 VWAP 을 가로지르며(시가는 VWAP 반대편, 종가는 돌파 쪽)
      몸통이 1.5% 이상 / 2% 이상 / 1.5% 이상+거래량 2배 인 봉. 그 봉이 끝난 다음 1분봉 시가에 진입.
      하루에 방향별 첫 신호만 센다(같은 날 비슷한 신호가 겹쳐 부풀려지지 않게).

모든 숫자는 '같은 순간 반대 방향(되돌림)'과 나란히 보여준다. 큰 봉은 변동성이 큰 순간에 나오므로
아무 때나 들어간 기준선과 비교하면 좋아 보이는 착시가 생기기 때문.

① 3% 익절 / 1.5% 손절 / 2시간: 추격 vs 되돌림
② 돌파 뒤 그날 고점(하락 돌파면 저점)까지: 얼마나 더 갔나, 몇 분 걸렸나, 그 전에 얼마나 밀렸나
   (그날 고점은 장이 끝나야 알 수 있는 사후 값 — 목표·시간 청산을 정하는 참고용)

실행 (클로드 폴더)
  & "C:\\Users\\user\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe" "C:\\Users\\user\\Desktop\\클로드\\breakout_test.py"
  새 날짜만:  ... breakout_test.py --since 2026-09-23
결과: 화면 + breakout_test.txt
"""
import argparse
import math
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import soxl_monitor as M
except Exception as e:
    sys.exit(f"soxl_monitor.py 를 같은 폴더에 두세요 ({e})")

OPEN_M, ET, UTC = M.OPEN_M, M.ET, M.UTC
SL = 0.015
SEGS = [("09:35~10:30", 5, 60), ("10:30~12:00", 60, 150), ("12:00~15:30", 150, 361)]


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def z2(k1, n1, k2, n2):
    if n1 == 0 or n2 == 0:
        return float("nan")
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return (k1 / n1 - k2 / n2) / se if se > 0 else float("nan")


def paired_t(d):
    d = [x for x in d if not math.isnan(x)]
    if len(d) < 3:
        return float("nan")
    m = sum(d) / len(d)
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1))
    return m / (sd / math.sqrt(len(d))) if sd > 0 else float("nan")


def day_run(b1, k0, side):
    """진입 봉(k0)부터 장 끝까지: 그 방향 최대 이익(%), 걸린 분, 그 전 최대 역행(%)"""
    e = b1[k0][1]
    best, bi = -1.0, k0
    for k in range(k0, len(b1)):
        v = (b1[k][2] / e - 1) if side > 0 else (1 - b1[k][3] / e)
        if v > best:
            best, bi = v, k
    worst = 0.0
    for k in range(k0, bi + 1):
        a = (1 - b1[k][3] / e) if side > 0 else (b1[k][2] / e - 1)
        worst = max(worst, a)
    mins = (b1[bi][0] - b1[k0][0]).total_seconds() / 60
    return best, mins, worst


def events(by_day, ds, th, volx=None):
    out = []
    for d in ds:
        b1 = by_day[d]
        b5 = M.rth_bars(b1, d, 5)
        vw = M.vwap_series(b5)
        seen = {1: False, -1: False}
        for i in range(1, len(b5) - 1):
            b = b5[i]
            if b["m"] < 5 or b["m"] > 360:
                continue
            for side in (1, -1):
                if seen[side]:
                    continue
                pv = vw[i - 1]
                if math.isnan(pv) or math.isnan(vw[i]):
                    continue
                if not ((b["o"] - pv) * side < 0 and (b["c"] - vw[i]) * side > 0):
                    continue
                if (b["c"] / b["o"] - 1) * side < th:
                    continue
                if volx:
                    prev = [x["v"] for x in b5[max(0, i - 20):i]]
                    if len(prev) < 5 or b["v"] < volx * (sum(prev) / len(prev)):
                        continue
                seen[side] = True
                t_e = (datetime(d.year, d.month, d.day, tzinfo=ET) + timedelta(minutes=OPEN_M + b["m"] + 5)).astimezone(UTC)
                k0 = next((k for k, x in enumerate(b1) if x[0] >= t_e), None)
                if k0 is None or (b1[k0][0] - t_e) >= timedelta(minutes=2):
                    continue
                f = M.track(b1, t_e, side, SL)
                r = M.track(b1, t_e, -side, SL)
                if f[0] != "closed" or r[0] != "closed":
                    continue
                fm, ft, fa = day_run(b1, k0, side)
                rm, rt, ra = day_run(b1, k0, -side)
                out.append(dict(d=d, k0=k0, m=b["m"], side=side, body=(b["c"] / b["o"] - 1) * side,
                                dist=(b1[k0][1] / vw[i] - 1) * side,
                                fR=f[2], fwin=f[4] == "익절", rR=r[2], rwin=r[4] == "익절",
                                fmfe=fm, fmin=ft, fmae=fa, rmfe=rm, rmin=rt, rmae=ra,
                                left=len(b1) - k0))
    return out


WIDE = dict(sl=0.03, tp=0.05)     # 결과 보기 전에 정한 값 — 바꾸지 말 것


def sim_wide(b1, k0, side, sl=WIDE["sl"], tp=WIDE["tp"]):
    """진입 봉부터 장 끝까지: 손절 먼저(같은 봉이면 손절), 익절, 둘 다 아니면 마지막 종가 청산. R = 손절 폭 단위"""
    e = b1[k0][1]
    stop, tgt = e * (1 - side * sl), e * (1 + side * tp)
    cost = M.RULE["cost"]
    for t, o, h, l, c, v in b1[k0:]:
        if (l <= stop) if side > 0 else (h >= stop):
            return (-sl - cost) / sl, "손절"
        if (h >= tgt) if side > 0 else (l <= tgt):
            return (tp - cost) / sl, "익절"
    last = b1[-1][4]
    return (side * (last / e - 1) - cost) / sl, "마감"


def report_wide(name, ev, by_day, half):
    n = len(ev)
    print(f"\n━━ {name} — {n}번")
    if n < 5:
        print("   표본이 너무 적습니다.")
        return
    F = [sim_wide(by_day[e["d"]], e["k0"], e["side"]) for e in ev]
    Rv = [sim_wide(by_day[e["d"]], e["k0"], -e["side"]) for e in ev]
    for lab, X in (("추격(돌파 방향)", F), ("되돌림(반대 방향)", Rv)):
        R_ = [x[0] for x in X]
        h1 = sum(x[0] for x, e in zip(X, ev) if e["d"] < half)
        h2 = sum(x[0] for x, e in zip(X, ev) if e["d"] >= half)
        print(f"   {lab:<12}: 익절 {sum(x[1] == '익절' for x in X) / n:.0%} · 손절 {sum(x[1] == '손절' for x in X) / n:.0%} · "
              f"마감 청산 {sum(x[1] == '마감' for x in X) / n:.0%} · 1회 평균 {sum(R_) / n:+.2f}R · 합계 {sum(R_):+.1f}R "
              f"(앞 절반 {h1:+.1f} / 뒤 절반 {h2:+.1f})")
    d = [a[0] - b[0] for a, b in zip(F, Rv)]
    fa = sum(x[0] for x in F) / n
    t = paired_t(d)
    fh1 = sum(x[0] for x, e in zip(F, ev) if e["d"] < half)
    fh2 = sum(x[0] for x, e in zip(F, ev) if e["d"] >= half)
    ok = fa > 0 and sum(d) / n >= 0.2 and t >= 2 and fh1 > 0 and fh2 > 0
    print(f"   추격 - 되돌림 = {sum(d) / n:+.2f}R (같은 순간끼리 t={t:+.1f}) → {'통과' if ok else '불통과'}")


def report(name, ev):
    n = len(ev)
    print(f"\n━━ {name} — {n}번 (롱 {sum(e['side'] > 0 for e in ev)} / 숏 {sum(e['side'] < 0 for e in ev)})")
    if n < 5:
        print("   표본이 너무 적습니다.")
        return
    fw, rw = sum(e["fwin"] for e in ev), sum(e["rwin"] for e in ev)
    fR, rR = [e["fR"] for e in ev], [e["rR"] for e in ev]
    print(f"   다음 봉 시가의 VWAP 이격 중앙 {pct([e['dist'] for e in ev], .5) * 100:.1f}%")
    print(f"   ① +3% / -1.5% / 2시간 (비용 {M.RULE['cost'] * 100:.2f}%)")
    print(f"      추격(돌파 방향)  : 익절 먼저 {fw / n:.0%} · 1회 평균 {sum(fR) / n:+.2f}R")
    print(f"      되돌림(반대 방향): 익절 먼저 {rw / n:.0%} · 1회 평균 {sum(rR) / n:+.2f}R")
    print(f"      차이 {sum(fR) / n - sum(rR) / n:+.2f}R (같은 순간끼리 비교 t={paired_t([a - b for a, b in zip(fR, rR)]):+.1f})"
          f" · 손익분기 익절 비율 33%")
    print(f"   ② 그날 장 끝까지 (사후 값)")
    for lab, mfe, mins, mae in (("추격 방향", "fmfe", "fmin", "fmae"), ("되돌림 방향", "rmfe", "rmin", "rmae")):
        xs = [e[mfe] for e in ev]
        ts = [e[mins] for e in ev]
        ms = [e[mae] for e in ev]
        print(f"      {lab}: 그날 최고 도달까지 +{pct(xs, .5) * 100:.1f}% (25~75%: {pct(xs, .25) * 100:.1f}~{pct(xs, .75) * 100:.1f}%)"
              f" · 걸린 시간 중앙 {pct(ts, .5):.0f}분 (25~75%: {pct(ts, .25):.0f}~{pct(ts, .75):.0f}분)"
              f" · 그 전에 밀린 폭 중앙 {pct(ms, .5) * 100:.1f}%")
    for th in (0.01, 0.02, 0.03, 0.05):
        a = sum(e["fmfe"] >= th for e in ev)
        b = sum(e["rmfe"] >= th for e in ev)
        print(f"      그날 안에 +{th * 100:.0f}% 이상 간 비율: 추격 {a / n:.0%} vs 되돌림 {b / n:.0%} (z={z2(a, n, b, n):+.1f})")
    q = [e["fmin"] for e in ev]
    print(f"      추격 방향 고점이 나온 시점: 30분 안 {sum(x <= 30 for x in q) / n:.0%} · 60분 안 {sum(x <= 60 for x in q) / n:.0%}"
          f" · 2시간 안 {sum(x <= 120 for x in q) / n:.0%}")
    print(f"   시간대별 (추격 1회 평균 R / 되돌림 1회 평균 R)")
    for lab, a, b in SEGS:
        g = [e for e in ev if a <= e["m"] < b]
        if g:
            print(f"      ET {lab} (KST +13h): {len(g):>3}번 · 추격 {sum(e['fR'] for e in g) / len(g):+.2f}R · "
                  f"되돌림 {sum(e['rR'] for e in g) / len(g):+.2f}R · 그날 최고까지 추격 +{pct([e['fmfe'] for e in g], .5) * 100:.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(HERE / "toss_data" / "soxl_lab" / "SOXL_1m.csv"))
    ap.add_argument("--shift", type=int, choices=[-1, 0], default=None)
    ap.add_argument("--cost", type=float, default=0.15)
    ap.add_argument("--since", default=None)
    ap.add_argument("--wide", action="store_true", help="미리 정한 한 번짜리 시험: 손절 3%% · 익절 5%% · 장 마감 청산")
    args = ap.parse_args()
    M.RULE["cost"] = args.cost / 100
    if args.since:
        M.SINCE = date.fromisoformat(args.since)
    by_day, ds = M.load_days(Path(args.csv), 0, args.shift)
    print(f"\n{len(ds)}일 · 정규장 ET 09:35~15:30 · 하루에 방향별 첫 신호만")
    if args.wide:
        half = ds[len(ds) // 2]
        print(f"미리 정한 한 번짜리 시험: 손절 {WIDE['sl'] * 100:g}% · 익절 {WIDE['tp'] * 100:g}% · 장 마감 청산 · 비용 {args.cost:.2f}%")
        print("통과 기준(결과 전에 정함): 추격 1회 평균 > 0, 추격-되돌림 ≥ +0.2R 이고 t ≥ 2, 앞·뒤 절반 모두 추격 플러스")
        for name, th, vx in (("VWAP 돌파 5분봉 몸통 1.5% 이상", 0.015, None),
                             ("VWAP 돌파 5분봉 몸통 2% 이상", 0.02, None),
                             ("몸통 1.5% 이상 + 거래량 2배", 0.015, 2.0)):
            report_wide(name, events(by_day, ds, th, vx), by_day, half)
        print("\n두 신호(1.5%·2%)가 같은 봉을 많이 공유하므로 둘 다 통과해도 독립된 두 번의 확인은 아니다.")
        return
    for name, th, vx in (("VWAP 돌파 5분봉 몸통 1.5% 이상", 0.015, None),
                         ("VWAP 돌파 5분봉 몸통 2% 이상", 0.02, None),
                         ("몸통 1.5% 이상 + 거래량 20봉 평균의 2배 이상", 0.015, 2.0)):
        report(name, events(by_day, ds, th, vx))
    print("\n읽는 법: '추격'이 '되돌림'보다 1회 평균 R 이 확실히 높고(t 2 근처 이상), 그날 +3% 이상 간 비율도 확실히 높아야"
          "\n'큰 돌파 봉 = 그 방향 추세'로 볼 근거가 된다. 그날 고점은 사후 값이라 그대로 목표가 될 수는 없고, 목표·시간 청산의 참고용.")


if __name__ == "__main__":
    out = HERE / ("breakout_wide.txt" if "--wide" in sys.argv else "breakout_test.txt")
    tee = M._Tee(out)
    sys.stdout = tee
    try:
        main()
    finally:
        sys.stdout = tee.o
        tee.f.close()
    print(f"\n결과를 파일로도 저장했습니다: {out}")
