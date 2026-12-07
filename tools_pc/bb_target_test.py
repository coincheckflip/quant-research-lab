#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bb_target_test.py — 익절가(+3%)가 볼린저 밴드(200, 2σ) 바깥에 있으면 도달하기 어려운가? (토스 1분봉 1년치)
=============================================================================================================

밴드는 토스 차트처럼 모든 시간대(프리·정규·애프터·데이마켓) 5분봉을 이어서 계산, 모표준편차.
② 매매(현재 규칙)마다 진입 시점에 이미 완성된 5분봉의 밴드를 보고
  롱: +3% 익절가가 상단 밴드보다 위(밴드 바깥)인가 / 숏: -3% 익절가가 하단 밴드보다 아래인가
로 나눠 익절 비율과 1회 평균 R 을 비교한다. 참고로 진입가에서 밴드까지 거리별로도 본다.

판정(결과 전에 정함): '밴드 바깥' 매매가 '밴드 안쪽'보다 1회 평균 0.2R 이상 낮고 t ≤ -2 이면
  "밴드가 익절가보다 가까우면 패스" 규칙을 검토할 근거가 된다. 아니면 지금처럼 +3% 고정.

실행 (클로드 폴더)
  & "C:\\Users\\user\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe" "C:\\Users\\user\\Desktop\\클로드\\bb_target_test.py"
결과: 화면 + bb_target_test.txt
"""
import argparse
import bisect
import csv
import math
import sys
from datetime import datetime, timedelta, timezone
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

N, K = 200, 2.0


def mean(x):
    return sum(x) / len(x) if x else float("nan")


def welch(a, b):
    if len(a) < 3 or len(b) < 3:
        return float("nan")
    ma, mb = mean(a), mean(b)
    va = sum((x - ma) ** 2 for x in a) / (len(a) - 1)
    vb = sum((x - mb) ** 2 for x in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    return (ma - mb) / se if se > 0 else float("nan")


def bands(csv_path, shift):
    """모든 시간대 1분봉 → 연속 5분봉 → BB(200). (5분봉 끝 시각 목록, 상단, 하단)"""
    buckets = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            ts = M.parse_ts(r.get("ts_utc") or r.get("timestamp"))
            if ts is None:
                continue
            try:
                c = float(r["close"])
            except (ValueError, KeyError):
                continue
            t = ts + timedelta(minutes=shift)
            k = t.replace(second=0, microsecond=0, minute=t.minute - t.minute % 5)
            b = buckets.get(k)
            if b is None or t >= b[0]:
                buckets[k] = (t, c)
    keys = sorted(buckets)
    closes = [buckets[k][1] for k in keys]
    ends, up, lo = [], [], []
    s = s2 = 0.0
    for i, c in enumerate(closes):
        s += c
        s2 += c * c
        if i >= N:
            s -= closes[i - N]
            s2 -= closes[i - N] ** 2
        if i >= N - 1:
            m = s / N
            sd = math.sqrt(max(s2 / N - m * m, 0.0))
            ends.append(keys[i] + timedelta(minutes=5))
            up.append(m + K * sd)
            lo.append(m - K * sd)
    return ends, up, lo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(HERE / "toss_data" / "soxl_lab" / "SOXL_1m.csv"))
    ap.add_argument("--shift", type=int, choices=[-1, 0], default=None)
    ap.add_argument("--cost", type=float, default=0.15)
    args = ap.parse_args()
    M.RULE["cost"] = args.cost / 100
    p = Path(args.csv)
    if args.shift is None:
        shift, _ = M.detect_shift_csv(p)
        shift = shift or 0
    else:
        shift = args.shift
    by_day, ds = M.load_days(p, 0, shift)
    ends, up, lo = bands(p, shift)
    trades = []
    for d in ds:
        b1 = by_day[d]
        b5 = M.rth_bars(b1, d, 5)
        vw = M.vwap_series(b5)
        done = {1: False, -1: False}
        took = False
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = M.pull_at(b5, vw, i, side)
                if ref is None:
                    continue
                done[side] = True
                te = (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
                first = [x for x in b1 if x[0] >= te]
                if not first:
                    continue
                sd, raw = M.stop_dist(first[0][1], ref, side)
                if sd is None:
                    continue
                st, e, R_, tx, why = M.track(b1, te, side, sd)
                if st != "closed":
                    continue
                j = bisect.bisect_right(ends, te) - 1
                if j < 0:
                    continue
                band = up[j] if side > 0 else lo[j]
                tgt = e * (1 + side * M.RULE["tp"])
                trades.append(dict(R=R_, win=why == "익절", outside=(tgt - band) * side > 0,
                                   dist=side * (band / e - 1)))
                took = True
                break
            if took:
                break
    print(f"\n② 매매 {len(trades)}회 · 볼린저 밴드({N}, {K:g}σ, 모든 시간대 5분봉) · 비용 {args.cost:.2f}%")
    ins = [t for t in trades if not t["outside"]]
    out = [t for t in trades if t["outside"]]
    for nm, g in (("익절가가 밴드 안쪽", ins), ("익절가가 밴드 바깥", out)):
        if g:
            print(f"   {nm:<14} {len(g):>3}회 · 익절 {mean([t['win'] for t in g]):.0%} · 1회 평균 {mean([t['R'] for t in g]):+.2f}R")
    if ins and out:
        a, b = [t["R"] for t in out], [t["R"] for t in ins]
        t_ = welch(a, b)
        flag = mean(a) - mean(b) <= -0.2 and t_ <= -2
        print(f"   바깥 - 안쪽 = {mean(a) - mean(b):+.2f}R (t={t_:+.1f}) → "
              f"{'밴드 패스 규칙 검토할 근거 있음' if flag else '차이 없음 — +3% 고정 유지'}")
    print("\n   진입가에서 밴드까지 거리별 (익절 방향)")
    bins = [(-1, 0.0, "이미 밴드 밖"), (0.0, 0.015, "0~1.5%"), (0.015, 0.03, "1.5~3%"), (0.03, 0.05, "3~5%"), (0.05, 9, "5% 넘게")]
    for a, b, nm in bins:
        g = [t for t in trades if a <= t["dist"] < b]
        if g:
            print(f"     {nm:<12} {len(g):>3}회 · 익절 {mean([t['win'] for t in g]):.0%} · 1회 평균 {mean([t['R'] for t in g]):+.2f}R")


if __name__ == "__main__":
    out = HERE / "bb_target_test.txt"
    tee = M._Tee(out)
    sys.stdout = tee
    try:
        main()
    finally:
        sys.stdout = tee.o
        tee.f.close()
    print(f"\n결과를 파일로도 저장했습니다: {out}")
