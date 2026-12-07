#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
levels_test.py — 지지·저항 라인 시험 + 손절 방식 비교 (토스 1분봉 1년치, API 호출 없음)
=========================================================================================

① 라인이 실제로 막는가
   전일 고가·저가·종가 / 전일 VWAP / 전일 거래량 분포(POC·가치영역 상단·하단) / 프리마켓 고가·저가 /
   플로어 피벗(P·R1·S1) / 5일 고가·저가 / 라운드 넘버($5·$10, 달러 가격일 때만)
   → 정규장에서 처음 닿았을 때, 60분 안에 1% 되돌아가는지(막힘) 1% 뚫고 가는지(돌파)
   → 같은 방식으로 만든 '가짜 라인'(진짜 라인에서 0.6~2% 떨어진 아무 가격)과 비교. 진짜가 가짜보다 확실히
     더 자주 막아야 의미가 있다.

② ② 매매에서 라인이 익절을 가로막으면
   진입가와 +3% 익절 사이에 라인이 끼어 있던 매매 vs 없던 매매. 그리고 '라인 바로 앞에서 익절' 규칙 비교.

③ 손절 방식
   닿으면 손절(현재) / 여유 +0.2%·+0.5% / 1분봉 종가가 넘으면 손절 / 5분봉 종가가 넘으면 손절
   (종가 방식은 손절 폭의 2배에 비상 손절). '꼬리에 털린 뒤 2시간 안에 익절가까지 간 매매' 수도 센다.

실행 (클로드 폴더, soxl_monitor.py 와 같은 폴더)
  & "C:\\Users\\user\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe" "C:\\Users\\user\\Desktop\\클로드\\levels_test.py"
결과: 화면 + levels_test.txt
"""
import argparse
import csv
import math
import random
import sys
from datetime import datetime, timedelta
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

OPEN_M, CLOSE_M, ET, UTC = M.OPEN_M, M.CLOSE_M, M.ET, M.UTC
REACT = 0.01          # 되돌림/돌파 판정 폭
REACT_WIN = 60        # 분
EDGE = 0.003          # 진입가 바로 옆 라인은 '가로막음'으로 안 봄
CORE = ("전일 고가", "전일 저가", "프리마켓 고가", "프리마켓 저가", "라운드 $10")   # 결과 보기 전에 정한 핵심 라인


# ─────────────────────────────────────────────────────────────
def load(csv_path, shift_arg):
    if shift_arg is None:
        shift, msg = M.detect_shift_csv(csv_path)
        shift = shift or 0
    else:
        shift, msg = shift_arg, "직접 지정"
    print(f"봉 시각: {msg}")
    days = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            ts = M.parse_ts(r.get("ts_utc") or r.get("timestamp"))
            if ts is None:
                continue
            try:
                o, h, l, c = (float(r[k]) for k in ("open", "high", "low", "close"))
                v = float(r.get("volume") or 0)
            except (ValueError, KeyError):
                continue
            t = ts + timedelta(minutes=shift)
            d, mm = M.et_min(t)
            if 240 <= mm < CLOSE_M:
                days.setdefault(d, []).append((t, o, h, l, c, v, mm))
    for d in days:
        days[d].sort()
    return days


def rth(bars):
    return [b[:6] for b in bars if OPEN_M <= b[6] < CLOSE_M]


def complete(bars):
    r = [b for b in bars if OPEN_M <= b[6] < CLOSE_M]
    return len(r) >= 0.85 * 390 and r and r[0][6] == OPEN_M


def volume_profile(r, bucket):
    vol = {}
    for t, o, h, l, c, v in r:
        k = round(((h + l + c) / 3) / bucket)
        vol[k] = vol.get(k, 0.0) + v
    if not vol or sum(vol.values()) <= 0:
        return None
    ks = sorted(vol)
    poc = max(ks, key=lambda k: vol[k])
    total, acc = sum(vol.values()), vol[poc]
    lo = hi = poc
    while acc < 0.7 * total and (lo > ks[0] or hi < ks[-1]):
        up = vol.get(hi + 1, 0.0) if hi < ks[-1] else -1
        dn = vol.get(lo - 1, 0.0) if lo > ks[0] else -1
        if up >= dn:
            hi += 1
            acc += max(up, 0)
        else:
            lo -= 1
            acc += max(dn, 0)
    return poc * bucket, (hi + 0.5) * bucket, (lo - 0.5) * bucket


def day_levels(days, order, idx, usd):
    """idx 번째 날 개장 전에 알 수 있는 라인들 {이름: [가격, ...]}"""
    d = order[idx]
    prevs = [order[j] for j in range(idx - 1, -1, -1) if len(rth(days[order[j]])) >= 100][:5]
    if not prevs:
        return None
    pr = rth(days[prevs[0]])
    H = max(b[2] for b in pr)
    L = min(b[3] for b in pr)
    C = pr[-1][4]
    pv = sum((b[2] + b[3] + b[4]) / 3 * b[5] for b in pr)
    vv = sum(b[5] for b in pr)
    lv = {"전일 고가": [H], "전일 저가": [L], "전일 종가": [C]}
    if vv > 0:
        lv["전일 VWAP"] = [pv / vv]
    vp = volume_profile(pr, C * 0.001)
    if vp:
        lv["전일 POC"], lv["전일 가치영역 상단"], lv["전일 가치영역 하단"] = [vp[0]], [vp[1]], [vp[2]]
    P = (H + L + C) / 3
    lv["피벗 P"], lv["피벗 R1"], lv["피벗 S1"] = [P], [2 * P - L], [2 * P - H]
    pre = [b for b in days[d] if b[6] < OPEN_M]
    if len(pre) >= 30:
        lv["프리마켓 고가"] = [max(b[2] for b in pre)]
        lv["프리마켓 저가"] = [min(b[3] for b in pre)]
    if len(prevs) >= 3:
        lv["5일 고가"] = [max(max(b[2] for b in rth(days[p])) for p in prevs)]
        lv["5일 저가"] = [min(min(b[3] for b in rth(days[p])) for p in prevs)]
    if usd:
        o = rth(days[d])[0][1]
        r5 = [k * 5.0 for k in range(int(o * 0.88 / 5), int(o * 1.12 / 5) + 2)]
        lv["라운드 $10"] = [x for x in r5 if round(x) % 10 == 0]
        lv["라운드 $5"] = [x for x in r5 if round(x) % 10 != 0]
    return lv


def first_test(r, L):
    """정규장에서 L 에 처음 닿은 순간 → (+1=막힘, -1=돌파, None=판정 불가). 방향은 닿기 직전 종가 기준."""
    for k in range(1, len(r)):
        pc = r[k - 1][4]
        t, o, h, l, c, v = r[k]
        if pc < L <= h:
            side = 1          # 아래에서 올라와 닿음 = 저항 시험
        elif pc > L >= l:
            side = -1         # 위에서 내려와 닿음 = 지지 시험
        else:
            continue
        end = t + timedelta(minutes=REACT_WIN)
        back, thru = L * (1 - side * REACT), L * (1 + side * REACT)
        for t2, o2, h2, l2, c2, v2 in r[k + 1:]:
            if t2 >= end:
                return None
            hb = (l2 <= back) if side > 0 else (h2 >= back)
            ht = (h2 >= thru) if side > 0 else (l2 <= thru)
            if hb and ht:
                return None
            if hb:
                return 1
            if ht:
                return -1
        return None
    return None


def z2(k1, n1, k2, n2):
    if n1 == 0 or n2 == 0:
        return float("nan")
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return (k1 / n1 - k2 / n2) / se if se > 0 else float("nan")


def welch_t(a, b):
    if len(a) < 3 or len(b) < 3:
        return float("nan")
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((x - ma) ** 2 for x in a) / (len(a) - 1)
    vb = sum((x - mb) ** 2 for x in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    return (ma - mb) / se if se > 0 else float("nan")


# ─────────────────────────────────────────────────────────────
def sim(b1, t_entry, side, sd, style="touch", buf=0.0, tp=None, hold=None, cost=None):
    tp = M.RULE["tp"] if tp is None else tp
    hold = M.RULE["hold"] if hold is None else hold
    cost = M.RULE["cost"] if cost is None else cost
    after = [b for b in b1 if b[0] >= t_entry]
    if not after or (after[0][0] - t_entry) >= timedelta(minutes=2):
        return None
    e = after[0][1]
    unit = sd + buf
    stop = e * (1 - side * unit)
    hard = e * (1 - side * 2 * sd)
    tgt = e * (1 + side * tp)
    end = t_entry + timedelta(minutes=hold)
    last = None
    for t, o, h, l, c, v in after:
        if t >= end:
            break
        last = (t, c)
        if style == "touch":
            if (l <= stop) if side > 0 else (h >= stop):
                return dict(e=e, R=(-unit - cost) / unit, out=-1, t=t, tgt=tgt, end=end)
            if (h >= tgt) if side > 0 else (l <= tgt):
                return dict(e=e, R=(tp - cost) / unit, out=1, t=t, tgt=tgt, end=end)
        else:
            if (l <= hard) if side > 0 else (h >= hard):
                return dict(e=e, R=(-2 * sd - cost) / sd, out=-1, t=t, tgt=tgt, end=end)
            if (h >= tgt) if side > 0 else (l <= tgt):
                return dict(e=e, R=(tp - cost) / sd, out=1, t=t, tgt=tgt, end=end)
            mm = M.et_min(t)[1]
            if (style == "close1" or (mm - OPEN_M) % 5 == 4) and ((c <= stop) if side > 0 else (c >= stop)):
                return dict(e=e, R=(side * (c / e - 1) - cost) / sd, out=-1, t=t, tgt=tgt, end=end)
    if last is None:
        return None
    return dict(e=e, R=(side * (last[1] / e - 1) - cost) / unit, out=0, t=last[0], tgt=tgt, end=end)


def plan_trades(days, order):
    """② (현재 규칙 A) 매매: 하루 1회, 방향별 첫 신호"""
    out = []
    for d in order:
        if not complete(days[d]):
            continue
        b1 = rth(days[d])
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
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=ET) + timedelta(minutes=OPEN_M + b5[i]["m"] + 5)).astimezone(UTC)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                sd, raw = M.stop_dist(first[0][1], ref, side)
                if sd is None:
                    continue
                base = sim(b1, t_entry, side, sd)
                if base is None:
                    continue
                out.append(dict(d=d, side=side, t_entry=t_entry, sd=sd, b1=b1, base=base))
                took = True
                break
            if took:
                break
    return out


# ─────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(HERE / "toss_data" / "soxl_lab" / "SOXL_1m.csv"))
    ap.add_argument("--shift", type=int, choices=[-1, 0], default=None)
    ap.add_argument("--cost", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    M.RULE["cost"] = args.cost / 100
    p = Path(args.csv)
    if not p.exists():
        sys.exit(f"{p} 가 없습니다.")
    days = load(p, args.shift)
    order = sorted(days)
    prices = [b[4] for d in order[-20:] for b in rth(days[d])[::30]]
    usd = sorted(prices)[len(prices) // 2] < 1000 if prices else True
    rnd = random.Random(args.seed)

    # ① 라인 반응
    stats, fake = {}, [0, 0]
    all_levels = {}
    for idx, d in enumerate(order):
        if not complete(days[d]):
            continue
        lv = day_levels(days, order, idx, usd)
        if not lv:
            continue
        all_levels[d] = lv
        r = rth(days[d])
        reals = [x for xs in lv.values() for x in xs]
        for name, xs in lv.items():
            for L in xs:
                res = first_test(r, L)
                if res is not None:
                    s = stats.setdefault(name, [0, 0])
                    s[0] += res == 1
                    s[1] += 1
                for _ in range(2):
                    for _try in range(20):
                        F = L * (1 + rnd.choice((-1, 1)) * rnd.uniform(0.006, 0.02))
                        if all(abs(F / x - 1) > 0.003 for x in reals):
                            break
                    else:
                        continue
                    rf = first_test(r, F)
                    if rf is not None:
                        fake[0] += rf == 1
                        fake[1] += 1
    fb = fake[0] / fake[1] if fake[1] else float("nan")
    print(f"\n{len(all_levels)}일 · 가격 단위: {'달러' if usd else '원화(라운드 넘버 시험 생략)'} · 비용 {args.cost:.2f}%")
    print(f"\n① 라인에 처음 닿은 뒤 60분 안에 1% 되돌아갔나(막힘) vs 1% 더 갔나(돌파)")
    print(f"   가짜 라인 기준선: {fake[1]}번 중 막힘 {fb:.0%}  (진짜 라인이 이보다 확실히 높아야 '막는 라인')\n")
    print(f"   {'라인':<16}{'시험':>6}{'막힘':>7}{'차이':>8}{'z':>6}")
    rows = []
    for name, (k, n) in stats.items():
        if n < 15:
            continue
        rows.append((name, n, k / n, k / n - fb, z2(k, n, fake[0], fake[1])))
    for name, n, pb, df, z in sorted(rows, key=lambda x: -x[4]):
        mark = "  ← 확실히 막음" if z >= 2 else ("  ← 오히려 잘 뚫림" if z <= -2 else "")
        print(f"   {name:<16}{n:>6}{pb:>7.0%}{df * 100:>+7.0f}%p{z:>+6.1f}{mark}")
    kk = sum(s[0] for s in stats.values())
    nn = sum(s[1] for s in stats.values())
    print(f"   {'전체':<16}{nn:>6}{kk / nn:>7.0%}{(kk / nn - fb) * 100:>+7.0f}%p{z2(kk, nn, fake[0], fake[1]):>+6.1f}")
    print("   (라인 종류를 여럿 동시에 보니 한두 개가 |z| 2 를 넘는 건 우연으로도 흔하다)")

    # ② ② 매매와 라인
    trades = plan_trades(days, order)
    ref_run = M.run_days({d: rth(days[d]) for d in order if complete(days[d])},
                         [d for d in order if complete(days[d])], M.RULE["t0"])[0]
    same = [round(t["base"]["R"], 6) for t in trades] == [round(x["R"], 6) for x in ref_run]
    print(f"\n② ② 매매 {len(trades)}회 (모니터 리플레이와 {'같음' if same else '다름 — 확인 필요'})")
    for label, names in (("핵심 라인(전일 고·저, 프리마켓 고·저, $10)", CORE), ("모든 라인", None)):
        blocked, free = [], []
        for T in trades:
            lv = all_levels.get(T["d"]) or {}
            e, side = T["base"]["e"], T["side"]
            lo, hi = sorted((e * (1 + side * EDGE), e * (1 + side * M.RULE["tp"])))
            obs = [x for nm, xs in lv.items() if names is None or nm in names for x in xs if lo < x < hi]
            near = min((abs(x / e - 1) for x in obs), default=None)
            if names is CORE:
                T["near"] = near
            (blocked if obs else free).append(T)
        print(f"   [{label}]")
        for nm, g in (("익절 길에 라인 있음", blocked), ("라인 없음", free)):
            if g:
                n = len(g)
                print(f"     {nm:<16}{n:>4}회 · 익절 {sum(t['base']['out'] == 1 for t in g) / n:.0%} · 1회 평균 "
                      f"{sum(t['base']['R'] for t in g) / n:+.2f}R")
        if blocked and free:
            a = [t["base"]["R"] for t in blocked]
            b = [t["base"]["R"] for t in free]
            print(f"     차이 {sum(a) / len(a) - sum(b) / len(b):+.2f}R (t={welch_t(a, b):+.1f})")
    # 라인 바로 앞에서 익절
    adj = []
    for T in trades:
        near = T["near"]
        if near is not None and near > 0.01:
            r = sim(T["b1"], T["t_entry"], T["side"], T["sd"], tp=near - 0.001)
        else:
            r = T["base"]
        if r:
            adj.append(r["R"])
    base_R = [t["base"]["R"] for t in trades]
    if adj:
        print(f"   규칙 '핵심 라인이 가로막으면 그 0.1% 앞에서 익절(1% 넘을 때만)': 1회 평균 {sum(adj) / len(adj):+.2f}R vs 지금 "
              f"{sum(base_R) / len(base_R):+.2f}R")

    # ③ 손절 방식
    print(f"\n③ 손절 방식 비교 (같은 ② 매매 {len(trades)}회, 익절 +3% · 2시간 동일)")
    print(f"   {'방식':<30}{'익절':>6}{'1회 평균':>9}{'손실 평균':>9}{'최악':>7}")
    styles = [("닿으면 손절 (현재)", dict(style="touch")),
              ("여유 +0.2%", dict(style="touch", buf=0.002)),
              ("여유 +0.5%", dict(style="touch", buf=0.005)),
              ("1분봉 종가가 넘으면 (비상 2배)", dict(style="close1")),
              ("5분봉 종가가 넘으면 (비상 2배)", dict(style="close5"))]
    for name, kw in styles:
        rs = [sim(T["b1"], T["t_entry"], T["side"], T["sd"], **kw) for T in trades]
        rs = [r for r in rs if r]
        if not rs:
            continue
        R_ = [r["R"] for r in rs]
        loss = [x for x in R_ if x < 0]
        print(f"   {name:<30}{sum(r['out'] == 1 for r in rs) / len(rs):>6.0%}{sum(R_) / len(R_):>+9.2f}"
              f"{(sum(loss) / len(loss) if loss else 0):>+9.2f}{min(R_):>+7.2f}")
    # 꼬리에 털린 뒤 익절가까지 간 매매
    wiped = 0
    stopped = [T for T in trades if T["base"]["out"] == -1]
    for T in stopped:
        tb, side = T["base"], T["side"]
        for t, o, h, l, c, v in T["b1"]:
            if t <= tb["t"]:
                continue
            if t >= tb["end"]:
                break
            if (h >= tb["tgt"]) if side > 0 else (l <= tb["tgt"]):
                wiped += 1
                break
    if stopped:
        print(f"\n   현재 방식으로 손절된 {len(stopped)}회 중, 손절 뒤 2시간 안에 원래 익절가까지 간 매매 {wiped}회 ({wiped / len(stopped):.0%})")
    print("\n   읽는 법: 종가 방식이 '1회 평균'에서 확실히 나아야 털림 대비 효과가 있는 것. '최악'은 한 번에 잃을 수 있는 크기.")


if __name__ == "__main__":
    out = HERE / "levels_test.txt"
    tee = M._Tee(out)
    sys.stdout = tee
    try:
        main()
    finally:
        sys.stdout = tee.o
        tee.f.close()
    print(f"\n결과를 파일로도 저장했습니다: {out}")
