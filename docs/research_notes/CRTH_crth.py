"""CRT-H — 범위 쓸기 뒤 복귀 (손매매용 SOXL). 작업서: claude/CRTH_작업서_쓸기복귀_20261113.md
사용: python crth.py bitget <csv> [--stage0]   |   python crth.py toss <csv> [--stage0]
"""
import sys, numpy as np, pandas as pd

FEE = 0.0008            # 왕복 0.04% x 2
BUF = 0.001             # 손절 여유 0.10%
RECENT = pd.Timestamp("2026-08-14")   # ET
LEVS = {20: 0.015, 35: 0.30 / 35, 50: 0.006}
NRAND, SEED = 20, 20261113
SESS_LEN = {"N": 480, "P": 330, "R": 390, "A": 240, "W": 2880}


# ---------------- 데이터 ----------------
def load_bitget(path):
    d = pd.read_csv(path)
    d["ts"] = pd.to_datetime(d.ts, unit="ms", utc=True)
    return d[["ts", "o", "h", "l", "c", "v"]]


def load_toss(path):
    d = pd.read_csv(path)
    cols = {c.lower(): c for c in d.columns}
    pick = lambda *ns: next(cols[n] for n in ns if n in cols)
    tcol = pick("datetime", "time", "timestamp", "ts", "date", "dt", "kst")
    t = pd.to_datetime(d[tcol])
    if t.dt.tz is None:
        t = t.dt.tz_localize("Asia/Seoul")
    out = pd.DataFrame({"ts": t.dt.tz_convert("UTC"),
                        "o": d[pick("open", "o")], "h": d[pick("high", "h")],
                        "l": d[pick("low", "l")], "c": d[pick("close", "c")],
                        "v": d[pick("volume", "vol", "v")]})
    out = out[out.ts >= pd.Timestamp("2024-10-01", tz="Asia/Seoul")].sort_values("ts")
    return clean_toss(out.drop_duplicates("ts").reset_index(drop=True))


def clean_toss(d):
    """PB1 0절 규칙. 정리한 분 수를 출력."""
    k = d.ts.dt.tz_convert("Asia/Seoul")
    hm = k.dt.hour * 100 + k.dt.minute
    et = d.ts.dt.tz_convert("America/New_York")
    em = et.dt.hour * 60 + et.dt.minute
    regular = (em >= 570) & (em < 960) & (et.dt.weekday < 5)
    pc = d.c.shift(1)
    sw = (((hm >= 1800) & (hm <= 1807)) | ((hm >= 2200) & (hm <= 2205)) | (hm == 1000)) & pc.notna()
    d.loc[sw, "o"] = pc[sw]
    d.loc[sw, "h"] = np.maximum(pc[sw], d.c[sw])
    d.loc[sw, "l"] = np.minimum(pc[sw], d.c[sw])
    top, bot = np.maximum(d.o, d.c), np.minimum(d.o, d.c)
    wh = (~regular) & (d.h > top * 1.015)
    wl = (~regular) & (d.l < bot * 0.985)
    d.loc[wh, "h"] = top[wh]
    d.loc[wl, "l"] = bot[wl]
    pc, nc = d.c.shift(1), d.c.shift(-1)
    up = (d.c > pc * 1.015) & (d.c > nc * 1.015)
    dn = (d.c < pc * 0.985) & (d.c < nc * 0.985)
    sp = up | dn
    d.loc[sp, "c"] = ((pc + nc) / 2)[sp]
    d["h"] = np.maximum(d.h, np.maximum(d.o, d.c))
    d["l"] = np.minimum(d.l, np.minimum(d.o, d.c))
    print(f"[토스 정리] 장 바뀌는 분 {int(sw.sum())} · 위꼬리 {int(wh.sum())} · 아래꼬리 {int(wl.sum())} · 튄 종가 {int(sp.sum())}")
    return d


def make_grid(d):
    t0, t1 = d.ts.min(), d.ts.max()
    utc = pd.date_range(t0, t1, freq="1min")
    g = pd.DataFrame(index=utc)
    g = g.join(d.set_index("ts")[["o", "h", "l", "c", "v"]])
    et = utc.tz_convert("America/New_York")
    loc = et.tz_localize(None)
    g["et"] = loc
    g["lmin"] = ((loc - pd.Timestamp("1970-01-01")) // pd.Timedelta("1min")).astype("int64")
    s = loc - pd.Timedelta(hours=20)
    sm = s.hour * 60 + s.minute
    typ = np.select([sm < 480, sm < 810, sm < 1200], ["N", "P", "R"], "A")
    wk = np.isin(s.weekday, [4, 5])
    typ = np.where(wk, "W", typ)
    sday = s.normalize()
    sday = np.where(wk, (sday - pd.to_timedelta(s.weekday - 4, unit="D")), sday)
    g["stype"] = typ
    g["skey"] = pd.Series(pd.to_datetime(sday)).dt.strftime("%Y%m%d").values + typ
    g["utc_h"] = utc.hour
    g["utc_m"] = utc.minute
    return g


def runs(key):
    """연속 구간 → (시작, 끝(배타)) 배열."""
    key = np.asarray(key)
    ch = np.r_[True, key[1:] != key[:-1]]
    st = np.flatnonzero(ch)
    en = np.r_[st[1:], len(key)]
    return st, en


# ---------------- 신호 ----------------
def buckets(g, ref):
    lm = g.lmin.values
    if ref == "RS":
        st, en = runs(g.skey.values)
        exp = np.array([SESS_LEN[t] for t in g.stype.values[st]])
        ok = np.abs((en - st) - exp) <= 60
        return st, en, ok, exp
    L = {"R15": 15, "R60": 60, "R240": 240}[ref]
    st, en = runs(lm // L)
    ok = (en - st) == L
    return st, en, ok, np.full(len(st), L)


def find_signals(g, ref, conf):
    o, h, l, c, v = (g[k].values for k in "ohlcv")
    lm = g.lmin.values
    pres = ~np.isnan(c)
    st, en, ok, exp = buckets(g, ref)
    sig, skip = [], {"stop": 0, "mid": 0, "noentry": 0}
    N = len(c)
    for k in range(len(st) - 1):
        s0, e0 = st[k], en[k]
        if not ok[k] or pres[s0:e0].sum() < 0.8 * (e0 - s0):
            continue
        H, L = np.nanmax(h[s0:e0]), np.nanmin(l[s0:e0])
        if not (H > L):
            continue
        M = (H + L) / 2
        ws, we = st[k + 1], en[k + 1]
        hi, lo, ihi, ilo = -np.inf, np.inf, -1, -1
        for j in range(ws, we):
            if not pres[j]:
                continue
            if h[j] > hi: hi, ihi = h[j], j
            if l[j] < lo: lo, ilo = l[j], j
            if hi > H and lo < L:
                break
            if conf == "C5" and (lm[j] + 1) % 5 != 0:
                continue
            if not (L < c[j] < H):
                continue
            if hi > H:
                d, S, ext, tgt2 = -1, hi * (1 + BUF), ihi, L
            elif lo < L:
                d, S, ext, tgt2 = 1, lo * (1 - BUF), ilo, H
            else:
                continue
            i0 = j + 1
            if i0 >= N or not pres[i0]:
                skip["noentry"] += 1; break
            E = o[i0]
            if (d == -1 and E >= S) or (d == 1 and E <= S):
                skip["stop"] += 1; break
            if (d == -1 and E <= M) or (d == 1 and E >= M):
                skip["mid"] += 1; break
            a = max(ext - 20, 0)
            vm = np.nanmean(v[a:ext]) if ext > a else np.nan
            if ref == "RS":
                # 진입이 속한 세션의 다음 세션 끝
                kk = np.searchsorted(st, i0, side="right") - 1
                T = en[kk + 1] - 1 if kk + 1 < len(st) else N - 1
            else:
                T = i0 + exp[k] - 1
            T = min(T, N - 1)
            sig.append(dict(i0=i0, T=T, d=d, E=E, S=S, M=M, P2=tgt2, H=H, L=L,
                            volsweep=bool(v[ext] >= 2 * vm) if vm == vm and vm > 0 else False))
            break
    return pd.DataFrame(sig), skip


# ---------------- 매매 흉내 ----------------
def sim(A, i0, T, d, E, S, tg, opt=False):
    """tg: [(비중, 목표가)]. 반환: 총수익(비용 전), 마지막 청산 종류, 보유분, 최대 역행(비율)."""
    o, h, l, c = A
    hh, ll, oo, cc = h[i0:T + 1], l[i0:T + 1], o[i0:T + 1], c[i0:T + 1]
    n = len(hh)
    if d == -1:
        sh = hh >= S
        if opt: sh[0] = cc[0] >= S
        adv = hh / E - 1
    else:
        sh = ll <= S
        if opt: sh[0] = cc[0] <= S
        adv = 1 - ll / E
    ks = int(np.argmax(sh)) if sh.any() else n
    sfill = S
    if ks < n and ks > 0:
        if (d == -1 and oo[ks] >= S) or (d == 1 and oo[ks] <= S):
            sfill = oo[ks]
    vc = np.flatnonzero(~np.isnan(cc))
    tlast = vc[-1] if len(vc) else 0
    ret, kend, kind = 0.0, 0, "time"
    for w, P in tg:
        th = (ll <= P) if d == -1 else (hh >= P)
        kt = int(np.argmax(th)) if th.any() else n
        if ks < n and ks <= kt:
            x, k, kd = sfill, ks, "stop"
        elif kt < n:
            x, k, kd = P, kt, "tp"
        else:
            x, k, kd = cc[tlast], tlast, "time"
        ret += w * (d * (x - E) / E)
        if k >= kend:
            kend, kind = k, kd
    pre = np.nanmax(adv[:kend]) if kend > 0 else -np.inf
    atk = (d * (E - sfill) / E) if kind == "stop" else adv[kend]
    mae = max(pre, atk if atk == atk else -np.inf, 0.0)
    return ret, kind, kend + 1, mae


def targets(ex, M, P2):
    return {"Ta": [(1.0, M)], "Tb": [(1.0, P2)], "Tc": [(0.5, M), (0.5, P2)]}[ex]


def run_cell(g, sig, ex, A, rng, tod_idx, tod_of, ref):
    rows, last_exit = [], -1
    for s in sig.itertuples():
        if s.i0 <= last_exit:
            continue
        tg = targets(ex, s.M, s.P2)
        r, kind, hold, mae = sim(A, s.i0, s.T, s.d, s.E, s.S, tg)
        ro, *_ = sim(A, s.i0, s.T, s.d, s.E, s.S, tg, opt=True)
        last_exit = s.i0 + hold - 1
        # 무작위 기준선: 다른 날 같은 시각
        sd = abs(s.S / s.E - 1)
        tgp = [(w, abs(P / s.E - 1)) for w, P in tg]
        cand = tod_idx[tod_of[s.i0]]
        cand = cand[(np.abs(cand - s.i0) >= 1440) & (cand + (s.T - s.i0) < len(A[3]))]
        rr = []
        if len(cand):
            for j in rng.choice(cand, size=min(NRAND, len(cand)), replace=False):
                E2 = A[0][j]
                S2 = E2 * (1 - s.d * sd)
                tg2 = [(w, E2 * (1 + s.d * p)) for w, p in tgp]
                rr.append(sim(A, j, j + (s.T - s.i0), s.d, E2, S2, tg2)[0])
        nf = 0
        if ref in ("R240", "RS"):
            um = g.utc_m.values[s.i0:s.i0 + hold]; uh = g.utc_h.values[s.i0:s.i0 + hold]
            nf = int(((um == 0) & np.isin(uh, [0, 8, 16])).sum())
        rows.append(dict(et=g.et.values[s.i0], d=s.d, gross=r, net=r - FEE, opt_net=ro - FEE,
                         kind=kind, hold=hold, mae=mae, sdist=sd, rand=np.mean(rr) if rr else np.nan,
                         sess=g.stype.values[s.i0], volsweep=s.volsweep, nfund=nf))
    return pd.DataFrame(rows)


# ---------------- 보고 ----------------
def summ(t):
    if len(t) == 0:
        return {}
    h = len(t) // 2
    return dict(n=len(t), win=(t.net > 0).mean() * 100, gross=t.gross.mean() * 100, net=t.net.mean() * 100,
                first=t.net.iloc[:h].mean() * 100, second=t.net.iloc[h:].mean() * 100,
                recent=t[t.et >= RECENT].net.mean() * 100, n_recent=int((t.et >= RECENT).sum()),
                before=t[t.et < RECENT].net.mean() * 100,
                rand_diff=(t.gross - t.rand).mean() * 100, opt_net=t.opt_net.mean() * 100,
                tp=(t.kind == "tp").mean() * 100, stop=(t.kind == "stop").mean() * 100, time=(t.kind == "time").mean() * 100,
                hold=t.hold.median(), sd25=t.sdist.quantile(.25) * 100, sd50=t.sdist.median() * 100, sd75=t.sdist.quantile(.75) * 100,
                **{f"m30_{L}x": (t.mae >= th).mean() * 100 for L, th in LEVS.items()},
                nfund=t.nfund.mean())


def main():
    src, path = sys.argv[1], sys.argv[2]
    stage0 = "--stage0" in sys.argv
    d = load_bitget(path) if src == "bitget" else load_toss(path)
    g = make_grid(d)
    days = (g.index[-1] - g.index[0]).total_seconds() / 86400
    print(f"[데이터] {src} {g.et.iloc[0]} ~ {g.et.iloc[-1]} ET · {days:.1f}일 · 분 {len(g)} · 빈 분 {g.c.isna().mean()*100:.2f}%")
    A = tuple(g[k].values for k in "ohlc")
    tod_of = (g.et.dt.hour * 60 + g.et.dt.minute).values
    pres = ~np.isnan(g.c.values)
    tod_idx = {m: np.flatnonzero((tod_of == m) & pres) for m in range(1440)}
    rng = np.random.default_rng(SEED)
    out, trades = [], {}
    for ref in ["R15", "R60", "R240", "RS"]:
        for conf in ["C1", "C5"]:
            sig, skip = find_signals(g, ref, conf)
            print(f"[0단계] {ref} {conf}: 신호 {len(sig)} (하루 {len(sig)/days:.2f}) · 건너뜀 손절밖 {skip['stop']} · M지남 {skip['mid']} · 진입분없음 {skip['noentry']}"
                  + (f" · 숏 {int((sig.d==-1).sum())}/롱 {int((sig.d==1).sum())}" if len(sig) else ""))
            if stage0 or len(sig) == 0:
                continue
            for ex in ["Ta", "Tb", "Tc"]:
                t = run_cell(g, sig, ex, A, rng, tod_idx, tod_of, ref)
                trades[(ref, conf, ex)] = t
                out.append(dict(ref=ref, conf=conf, ex=ex, **summ(t)))
    if stage0:
        return
    res = pd.DataFrame(out)
    res["per_day"] = res.n / days
    res["pass"] = ((res.n >= 100) & (res.net > 0) & (res.first > 0) & (res.second > 0) & (res.recent > 0) & (res.rand_diff >= 0.08))
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    res.to_csv(f"crth_{src}_cells.csv", index=False)
    print(res.round(3).to_string())
    # 나눠 보기
    br = []
    for key, t in trades.items():
        for col in ["sess", "d", "volsweep"]:
            for val, sub in t.groupby(col):
                br.append(dict(ref=key[0], conf=key[1], ex=key[2], by=col, val=val, n=len(sub),
                               net=sub.net.mean() * 100, win=(sub.net > 0).mean() * 100, rand_diff=(sub.gross - sub.rand).mean() * 100))
        b = pd.cut(t.sdist, [0, 0.004, 0.01, 1], labels=["<0.4", "0.4-1", ">=1"])
        for val, sub in t.groupby(b, observed=True):
            br.append(dict(ref=key[0], conf=key[1], ex=key[2], by="sdist", val=val, n=len(sub),
                           net=sub.net.mean() * 100, win=(sub.net > 0).mean() * 100, rand_diff=(sub.gross - sub.rand).mean() * 100))
    pd.DataFrame(br).to_csv(f"crth_{src}_breakdown.csv", index=False)
    pd.concat({f"{k[0]}_{k[1]}_{k[2]}": v for k, v in trades.items()}).to_csv(f"crth_{src}_trades.csv")


if __name__ == "__main__":
    main()
