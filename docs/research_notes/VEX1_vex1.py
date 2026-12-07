"""VEX1 — 3분봉 EMA9 x 세션 VWAP(OHLC4) 교차. 작업서: claude/VEX1_작업서_VWAP_EMA9교차_3분봉_20261120.md"""
import sys
import numpy as np
import pandas as pd

D = "/home/claude/soxl-research/toss_data/soxl_lab/"
SYMS = ["SOXL", "SOXX", "NVDA", "AMD", "MU", "AVGO", "TSM", "QQQ"]
COST = {"SOXL": 0.13, "QQQ": 0.11}
SPLIT = pd.Timestamp("2025-10-01").date()
MODE = sys.argv[1] if len(sys.argv) > 1 else "run"


def load(sym):
    df = pd.read_csv(D + f"{sym}_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    t = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["t"] = t.dt.tz_localize(None)
    df = df.drop(columns="ts_utc").drop_duplicates("t").sort_values("t")
    m = df.t.dt.hour * 60 + df.t.dt.minute
    df = df[(m >= 570) & (m < 960)].copy()
    df["min"] = df.t.dt.hour * 60 + df.t.dt.minute
    df["date"] = df.t.dt.date
    return df.reset_index(drop=True)


def bars3(df):
    df = df.copy()
    df["b"] = (df["min"] - 570) // 3
    g = df.groupby(["date", "b"])
    b = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
              close=("close", "last"), volume=("volume", "sum"), n=("open", "size")).reset_index()
    b["start"] = 570 + b.b * 3
    b["end"] = b.start + 3
    ohlc4 = (b.open + b.high + b.low + b.close) / 4
    pv = (ohlc4 * b.volume).groupby(b.date).cumsum()
    vv = b.volume.groupby(b.date).cumsum()
    b["vwap"] = pv / vv.replace(0, np.nan)
    b["ema"] = b.close.ewm(span=9, adjust=False).mean()
    s = np.sign(b.ema - b.vwap)
    prev = s.groupby(b.date).shift(1)
    b["cross"] = np.where((s > 0) & (prev < 0), 1, np.where((s < 0) & (prev > 0), -1, 0))
    return b


def day_index(df):
    return {d: g for d, g in df.groupby("date")}


def run_sym(sym, rng):
    m1 = load(sym)
    b = bars3(m1)
    cost = COST.get(sym, 0.12)
    m1d = day_index(m1)
    A, B, R = [], [], []
    nsig = 0
    for d, g in b.groupby("date"):
        g = g.reset_index(drop=True)
        mm = m1d[d]
        mt = mm["min"].values
        o, h, l, c = mm.open.values, mm.high.values, mm.low.values, mm.close.values
        last_close = c[-1]
        sig = [(i, int(g.cross[i])) for i in range(len(g))
               if g.cross[i] != 0 and 585 <= g.end[i] <= 930 and i + 1 < len(g)]
        nsig += len(sig)
        # ---- A: 반대 교차에서 뒤집기
        allx = [(i, int(g.cross[i])) for i in range(len(g)) if g.cross[i] != 0 and i + 1 < len(g)]
        pos = None
        for i, sd in allx:
            px = g.open[i + 1]
            if pos is not None and sd != pos[0]:
                A.append(dict(date=d, side=pos[0], pre=pos[0] * (px - pos[1]) / pos[1] * 100))
                pos = None
            if pos is None and 585 <= g.end[i] <= 930:
                pos = (sd, px)
        if pos is not None:
            A.append(dict(date=d, side=pos[0], pre=pos[0] * (last_close - pos[1]) / pos[1] * 100))
        # ---- B: 손절·익절 2R
        busy_until = -1
        for i, sd in sig:
            st = g.start[i + 1]
            if st < busy_until:
                continue
            e = g.open[i + 1]
            lo5 = g.low[max(0, i - 4):i + 1].min()
            hi5 = g.high[max(0, i - 4):i + 1].max()
            raw = (e - lo5) / e if sd > 0 else (hi5 - e) / e
            sdist = min(max(raw, 0.002), 0.03)
            k0 = np.searchsorted(mt, st)
            res = {}
            for side_try, store in [(sd, "real")] + [(int(rng.choice([-1, 1])), f"r{j}") for j in range(10)]:
                stp = e * (1 - side_try * sdist)
                tp = e * (1 + side_try * 2 * sdist)
                out, ex_t = None, None
                for k in range(k0, len(mt)):
                    if mt[k] >= st + 120:
                        out = side_try * (o[k] - e) / e * 100
                        ex_t = mt[k]
                        break
                    hit_s = l[k] <= stp if side_try > 0 else h[k] >= stp
                    hit_t = h[k] >= tp if side_try > 0 else l[k] <= tp
                    if hit_s:
                        out = -sdist * 100
                        ex_t = mt[k] + 1
                        break
                    if hit_t:
                        out = 2 * sdist * 100
                        ex_t = mt[k] + 1
                        break
                if out is None:
                    out = side_try * (last_close - e) / e * 100
                    ex_t = 960
                res[store] = (out, ex_t)
            B.append(dict(date=d, side=sd, pre=res["real"][0], sd=sdist * 100,
                          win=res["real"][0] > 0))
            R.append(np.mean([res[f"r{j}"][0] for j in range(10)]))
            busy_until = res["real"][1]
    for lst in (A, B):
        for x in lst:
            x["sym"] = sym
            x["post"] = x["pre"] - cost
    for x, r in zip(B, R):
        x["rand"] = r
    ndays = b.date.nunique()
    return A, B, nsig, ndays


def summ(name, df, rand=False):
    f = df[df.date < SPLIT]
    bk = df[df.date >= SPLIT]
    line = (f"{name}: n={len(df)} 승률={(df.pre > 0).mean() * 100:.1f}% 비용전={df.pre.mean():+.3f}% "
            f"비용뒤={df.post.mean():+.3f}% | 앞 n={len(f)} {f.post.mean():+.3f}% / 뒤 n={len(bk)} {bk.post.mean():+.3f}%")
    if rand:
        line += f" | 무작위 비용전={df.rand.mean():+.3f}% 손절폭중앙={df.sd.median():.2f}%"
    print(line)
    per = df.groupby("sym").pre.agg(["size", "mean"])
    print("   종목별 비용전: " + " ".join(f"{s} {r['mean']:+.3f}({int(r['size'])})" for s, r in per.iterrows()),
          f"| 비용전+ 종목 {int((per['mean'] > 0).sum())}/8")
    for sd, nm in [(1, "롱"), (-1, "숏")]:
        x = df[df.side == sd]
        print(f"   {nm}: n={len(x)} 비용전={x.pre.mean():+.3f}% 비용뒤={x.post.mean():+.3f}%")


if __name__ == "__main__":
    rng = np.random.default_rng(7)
    allA, allB = [], []
    for s in SYMS:
        A, B, nsig, nd = run_sym(s, rng)
        print(f"{s}: 날 {nd}, 신호(09:45~15:30) {nsig} = 하루 {nsig / nd:.1f}개, A 매매 {len(A)}, B 매매 {len(B)}", flush=True)
        allA += A
        allB += B
    A = pd.DataFrame(allA)
    B = pd.DataFrame(allB)
    if MODE == "count":
        sys.exit()
    print()
    summ("A 반대교차 뒤집기", A)
    summ("B 손절 5봉극값·익절 2R", B, rand=True)
    A.to_csv("/home/claude/vex1/A_trades.csv", index=False)
    B.to_csv("/home/claude/vex1/B_trades.csv", index=False)
