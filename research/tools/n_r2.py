# -*- coding: utf-8 -*-
"""n_r2.py — R2 프리마켓~개장 직후 (m035 0단계 카탈로그, m037 질문A 규칙). 2026-10-13.
[결과 보기 전에 고정]
기준가 pc = 전 거래일 정규장 마지막 1분봉 종가. 프리마켓 = ET 04:00~09:29 (그날 1분봉 150개 이상 있는 날만).
카탈로그: D1 = 04:00~09:59 중 어느 분 종가든 |c/pc−1| ≥ 5% · D2 = 09:59 봉 종가 |c/pc−1| ≥ 5% · D3 = 09:59 종가 |c/시가−1| ≥ 3%. (20회 미만이면 4% 로 한 번 낮춤)
규칙 (진입은 신호 완성 뒤 다음 분 시가, 하루 1번, 비용 0.08%, 같은 분 손절 우선):
 G1/G2 갭 따라/반대: |시가/pc−1| ≥ 2%, 09:30~09:35 5분봉 방향이 (G1 갭과 같을 때 갭 방향 / G2 갭과 반대일 때 갭 반대) → 09:35 시가 진입.  G3/G4 = 같은데 |갭| ≥ 4%.
 P1/P2 프리 마지막 1시간 따라/반대: |c(09:29)/c(08:29)−1| ≥ 1.5% → 09:30 시가 진입.
 K1/K2 프리 극값에서 5%: 시가가 프리 고가보다 ≥5% 낮으면 '하락', 프리 저가보다 ≥5% 높으면 '상승'(둘 다면 건너뜀). K1 = 그 방향 따라, K2 = 반대. 09:35 시가 진입, 5분봉이 같은 방향일 때만(K2 는 반대 방향일 때만).
청산: E1 = 익절 2%·손절 2%·120분 / E2 = 익절 3%·손절 3%·15:55 / E3 = 익절 1%·손절 1.5%·60분.
기간: 앞 ~2025-09-30, 뒤 2025-10-01~2026-09-22, 새 2026-09-23~.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COST = 0.0008
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)


def load_days():
    df = pd.read_csv(ROOT / "toss_data/soxl_lab/SOXL_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date
    df["t"] = st.dt.hour * 60 + st.dt.minute      # ET 분 (0..1439)
    df = df.drop_duplicates(["d", "t"]).sort_values(["d", "t"])
    out, pc = [], None
    for d, x in df.groupby("d"):
        rth = x[(x.t >= 570) & (x.t < 960)]
        pre = x[(x.t >= 240) & (x.t < 570)]
        full = len(rth) >= 330 and rth.t.iloc[0] == 570
        if full:
            out.append(dict(d=d, pc=pc, rth=rth, pre=pre))
        if len(rth) >= 330:
            pc = float(rth.c.iloc[-1]) if False else float(rth.close.iloc[-1])
    return [o for o in out if o["pc"] is not None]


def catalog(days):
    rows = []
    for D in days:
        pre, rth, pc = D["pre"], D["rth"], D["pc"]
        win = pd.concat([pre, rth[rth.t < 600]])
        o = float(rth.open.iloc[0])
        c1000 = float(rth[rth.t == 599].close.iloc[0]) if (rth.t == 599).any() else np.nan
        mx = (win.close / pc - 1)
        rows.append(dict(d=D["d"], npre=len(pre), gap=o / pc - 1, d1max=float(mx.loc[mx.abs().idxmax()]) if len(mx) else np.nan,
                         d2=c1000 / pc - 1, d3=c1000 / o - 1,
                         pre_hi=float(pre.high.max()) if len(pre) else np.nan, pre_lo=float(pre.low.min()) if len(pre) else np.nan))
    return pd.DataFrame(rows)


def run_trade(rth, t_sig_end, s, tp, sl, hold):
    """t_sig_end: 신호 완성 시각(ET 분) — 이 분의 시가에 진입."""
    m = rth.t.to_numpy(int); o = rth.open.to_numpy(float); h = rth.high.to_numpy(float); l = rth.low.to_numpy(float); c = rth.close.to_numpy(float)
    j = int(np.searchsorted(m, t_sig_end))
    if j >= len(m) or m[j] != t_sig_end:
        return None
    e = o[j]
    stp, tgt = e * (1 - s * sl), e * (1 + s * tp)
    t_end = min(m[j] + hold, 955)
    px = None
    for k in range(j, len(m)):
        if m[k] >= t_end:
            px = o[k]; break
        if (l[k] <= stp) if s > 0 else (h[k] >= stp):
            px = stp if k == j else (min(o[k], stp) if s > 0 else max(o[k], stp)); break
        if (h[k] >= tgt) if s > 0 else (l[k] <= tgt):
            px = tgt; break
    if px is None:
        px = c[k]
    return s * (px / e - 1) - COST


EXITS = {"E1": (0.02, 0.02, 120), "E2": (0.03, 0.03, 385), "E3": (0.01, 0.015, 60)}


def signals(D, cat):
    """규칙 → (방향, 진입 ET 분) 또는 없음"""
    rth, pre, pc = D["rth"], D["pre"], D["pc"]
    o = float(rth.open.iloc[0])
    gap = o / pc - 1
    first5 = rth[rth.t < 575]
    d5 = np.sign(float(first5.close.iloc[-1]) - o) if len(first5) == 5 else 0
    out = {}
    for nm, th in (("G1", .02), ("G3", .04)):
        if abs(gap) >= th and d5 == np.sign(gap):
            out[nm] = (int(np.sign(gap)), 575)
    for nm, th in (("G2", .02), ("G4", .04)):
        if abs(gap) >= th and d5 == -np.sign(gap):
            out[nm] = (int(-np.sign(gap)), 575)
    p = pre.set_index("t").close
    if 509 in p.index and 569 in p.index:
        r = p.loc[569] / p.loc[509] - 1
        if abs(r) >= 0.015:
            out["P1"] = (int(np.sign(r)), 570); out["P2"] = (int(-np.sign(r)), 570)
    if len(pre) >= 150:
        dn = o / pre.high.max() - 1 <= -0.05
        up = o / pre.low.min() - 1 >= 0.05
        if dn != up:
            s = -1 if dn else 1
            if d5 == s:
                out["K1"] = (s, 575)
            if d5 == -s:
                out["K2"] = (-s, 575)
    return out


def streak(ret):
    best, bl, cur, cl = 0, 0.0, 0, 1.0
    for r in ret:
        if r <= 0:
            cur += 1; cl *= (1 + 4 * r)
            if cur > best or (cur == best and cl - 1 < bl):
                best, bl = cur, cl - 1
        else:
            cur, cl = 0, 1.0
    return best, bl


def per(d):
    return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")


def fmt(r):
    if len(r) == 0:
        return "0회"
    r = np.array(r); sn, sl = streak(r)
    return f"{len(r)}회 {np.mean(r > 0):.0%} {r.mean() * 100:+.2f}% 연패{sn}({sl * 100:+.0f}%)"


def main():
    days = load_days()
    cat = catalog(days)
    cat["per"] = cat.d.map(per)
    cat.to_csv(ROOT / "research/dd/n_r2_catalog.csv", index=False)
    print("days", len(cat), "first", cat.d.min(), "last", cat.d.max(), "pre bars median", cat.npre.median(), "days npre>=150", (cat.npre >= 150).sum())
    for th in (5, 4):
        for k, col in (("D1", "d1max"), ("D2", "d2"), ("D3", "d3")):
            t = 3 if k == "D3" else th
            m = cat[col].abs() >= t / 100
            print(f"thr {t}% {k}:", {p: int((m & (cat.per == p)).sum()) for p in ("앞", "뒤", "새")}, "days per", cat.per.value_counts().to_dict())
    big = cat[(cat.d1max.abs() >= .05)]
    print(big.tail(25)[["d", "gap", "d1max", "d2", "d3"]].to_string())
    # 규칙
    res = {}
    byd = {D["d"]: D for D in days}
    for d, D in byd.items():
        row = cat[cat.d == d].iloc[0]
        sg = signals(D, row)
        for nm, (s, ts) in sg.items():
            for xn, (tp, sl, hold) in EXITS.items():
                r = run_trade(D["rth"], ts, s, tp, sl, hold)
                if r is not None:
                    res.setdefault((nm, xn), []).append((d, s, r))
    lines = []
    for (nm, xn), v in sorted(res.items()):
        cells = []
        for p in ("앞", "뒤", "새"):
            rr = [r for d, s, r in v if per(d) == p]
            cells.append(f"{p} {fmt(rr)}")
        lg = sum(1 for d, s, r in v if s > 0)
        lines.append(f"{nm}/{xn} | " + " | ".join(cells) + f" | 롱{lg}/숏{len(v) - lg}")
        print(lines[-1])
    pd.to_pickle(res, ROOT / "research/dd/n_r2_res.pkl")


if __name__ == "__main__":
    main()
