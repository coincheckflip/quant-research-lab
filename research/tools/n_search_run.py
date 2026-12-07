# -*- coding: utf-8 -*-
"""n_search_run.py — 단계별 실행. 사용: python3.13 research/tools/n_search_run.py v1|v2|rand"""
import sys, time, pickle
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n_search as N

STAGE = sys.argv[1] if len(sys.argv) > 1 else "v1"
import os
RIDGE_LAM = float(os.environ.get('RIDGE_LAM', 1.0)); RIDGE_MONTHS = int(os.environ.get('RIDGE_MONTHS', 12))
NULL_SEED = int(os.environ["NULL_SEED"]) if os.environ.get("NULL_SEED") else None
V1_DIRS = ["AM_trend", "VWAP_side", "PrevClose", "RangePos", "Last30", "LunchBreak", "EMA2050", "First30", "QQQ_am", "Vol30Move"]
V1_FLT = ["none", "amrng_", "vwdist_", "vol_", "gap_", "prev_", "am3_", "pos_"]


def prep():
    t = time.time()
    days = N.L0.load()
    other = {k: N.load_other(k) for k in ("QQQ", "SOXX", "UUP", "IEF", "NVDA") + N.EXTRA}
    ext = N.daily_ext()
    N.OTHER = other
    F = N.features(days, other)
    vch = N.vix_prev_change(days, ext)
    N.day_level(days, F, ext)
    (N.build_bands if STAGE in ("band", "randband") else N.build_triggers)(days)
    print("prep", round(time.time() - t), "s", len(days), "days", flush=True)
    if STAGE in ("v7", "rand7", "v8", "rand8",  "bond", "randbond", "bond2", "randbond2", "bond3", "randbond3"):
        R = N.build_R3(days); N.CB = N.CB3
    elif STAGE in ("v5", "rand5"):
        R = N.build_R2(days); N.NC = len(N.CB2); N.CB = N.CB2
    else:
        R = N.build_R(days)
    print("R", round(time.time() - t), "s", flush=True)
    return days, F, vch, R


def select(stage):
    if stage == "v1":
        return (lambda k: k[:-1] in V1_DIRS), (lambda k: any(k.startswith(p) for p in V1_FLT))
    return (lambda k: True), (lambda k: True)


def make(days, F, vch, stage, rand_seed=None):
    if stage == "bond3":
        # [결과 전 고정, N-B3] 장 시작 첫 30분(09:30→10:00) 채권 수익률만: BondZ30 = (IEF30/0.05% + TLT30/0.075%)/2, |Z|≥1 부호 반대. 진입 시각은 기존 5개.
        rng = np.random.default_rng(rand_seed) if rand_seed is not None else None
        dirs, flts = {}, {}
        z = np.zeros(len(days))
        for i, x in enumerate(days):
            zz = []
            for nm, th in (("IEF", 0.0005), ("TLT", 0.00075)):
                o_ = N.OTHER[nm].get(x["d"])
                zz.append(0.0 if o_ is None or not np.isfinite(o_[1][29]) or not np.isfinite(o_[0]) else (o_[1][29] / o_[0] - 1) / th)
            z[i] = sum(zz) / 2
        for T in N.TIMES:
            v = np.where(np.abs(z) >= 1, np.sign(z), 0.0)
            if rng is not None: v = np.where(v != 0, (rng.integers(0, 2, len(v)) * 2 - 1).astype(float), 0.0)
            dirs[T] = {"BondZ30-": -v, "BondZ30+": v}
            flts[T] = {k: v_ for k, v_ in N.filters(F[T], days, T).items()}
        return dirs, flts
    if stage == "bond2":
        # [결과 전 고정, N-B2] N-B1 과 같은 합성이지만 오전 전체가 아니라 '진입 직전 90분' 수익률: BondZ2 = (IEF90/0.10% + TLT90/0.15%)/2, |Z|≥1 부호 반대.
        rng = np.random.default_rng(rand_seed) if rand_seed is not None else None
        dirs, flts = {}, {}
        for T in N.TIMES:
            z = np.zeros(len(days))
            for i, x in enumerate(days):
                zz = []
                for nm, th in (("IEF", 0.001), ("TLT", 0.0015)):
                    o_ = N.OTHER[nm].get(x["d"])
                    if o_ is None: zz.append(0.0); continue
                    a = o_[1]; r = a[T - 1] / a[T - 91] - 1 if T >= 91 and np.isfinite(a[T - 1]) and np.isfinite(a[T - 91]) else 0.0
                    zz.append(r / th)
                z[i] = sum(zz) / 2
            v = np.where(np.abs(z) >= 1, np.sign(z), 0.0)
            if rng is not None: v = np.where(v != 0, (rng.integers(0, 2, len(v)) * 2 - 1).astype(float), 0.0)
            dirs[T] = {"BondZ90-": -v, "BondZ90+": v}
            flts[T] = {k: v_ for k, v_ in N.filters(F[T], days, T).items()}
        return dirs, flts
    if stage == "bond":
        # [결과 전 고정] BondZ = (IEF 오전수익률/0.10% + TLT 오전수익률/0.15%)/2. |BondZ| ≥ 1 이면 부호 반대 방향(N-B1, 채권 내리면 롱). +/- 둘 다.
        rng = np.random.default_rng(rand_seed) if rand_seed is not None else None
        dirs, flts = {}, {}
        for T in N.TIMES:
            z = (np.nan_to_num(F[T]["ief"]) / 0.001 + np.nan_to_num(F[T]["tlt"]) / 0.0015) / 2
            v = np.where(np.abs(z) >= 1, np.sign(z), 0.0)
            if rng is not None: v = np.where(v != 0, (rng.integers(0, 2, len(v)) * 2 - 1).astype(float), 0.0)
            dirs[T] = {"BondZ+": v, "BondZ-": -v}
            flts[T] = {k: v_ for k, v_ in N.filters(F[T], days, T).items()}
        return dirs, flts
    if stage == "v8":
        # [결과 전 고정] 다른 종목·자산의 오전(09:30→진입 직전) 수익률 부호 규칙 6개(따라/반대): TLT ±0.15% · USO ±0.5% · AMD/AVGO/MU/TSM ±0.5%
        rng = np.random.default_rng(rand_seed) if rand_seed is not None else None
        thr = {"tlt": 0.0015, "uso": 0.005, "amd": 0.005, "avgo": 0.005, "mu": 0.005, "tsm": 0.005}
        dirs, flts = {}, {}
        for T in N.TIMES:
            d = {}
            for k, th in thr.items():
                v = N.sg(F[T][k], th)
                if rng is not None: v = np.where(v != 0, (rng.integers(0, 2, len(v)) * 2 - 1).astype(float), 0.0)
                d[k.upper() + "_am+"] = v; d[k.upper() + "_am-"] = -v
            dirs[T] = d
            flts[T] = {k: v for k, v in N.filters(F[T], days, T).items()}
        return dirs, flts
    if stage == "cal":
        # [결과 전 고정] 전일/달력 방향 부품 5개(따라/반대): PrevCloseLoc(전일 종가가 전일 고저 상위 25% → +1, 하위 25% → -1) ·
        # PrevBig(전일 |수익률|≥5% 이면 그 부호) · Cons3(3일 연속 하락 → +1, 3일 연속 상승 → -1; '따라'=반등 기대 방향) ·
        # MonthEnd(월 마지막 2거래일 → +1) · MonthStart(월 첫 2거래일 → +1). 필터 8종: none·noevent·vix_hi·vix_lo·wd 5.
        nd = len(days); rng = np.random.default_rng(rand_seed) if rand_seed is not None else None
        dc = np.array([x["c"][-1] for x in days]); dh = np.array([x["h"].max() for x in days]); dl = np.array([x["l"].min() for x in days])
        loc = np.full(nd, np.nan); loc[1:] = (dc[:-1] - dl[:-1]) / np.maximum(dh[:-1] - dl[:-1], 1e-9)
        pr = np.full(nd, np.nan); pr[2:] = dc[1:-1] / dc[:-2] - 1
        c3 = np.zeros(nd)
        for i in range(4, nd):
            r = np.diff(dc[i - 4:i]); c3[i] = 1 if (r < 0).all() else (-1 if (r > 0).all() else 0)
        me = np.zeros(nd); ms = np.zeros(nd)
        for i in range(nd):
            d = days[i]["d"]
            nxt = [days[k]["d"] for k in (i + 1, i + 2) if k < nd]
            if len(nxt) < 2 or nxt[1].month != d.month: me[i] = 1 if (len(nxt) == 2 and nxt[-1].month != d.month) or (len(nxt) >= 1 and nxt[0].month != d.month) else 0
            if i >= 1 and (days[i - 1]["d"].month != d.month or (i >= 2 and days[i - 2]["d"].month != d.month)): ms[i] = 1
        base = {"PrevCloseLoc": np.where(loc >= 0.75, 1.0, np.where(loc <= 0.25, -1.0, 0.0)), "PrevBig": np.nan_to_num(np.where(np.abs(pr) >= 0.05, np.sign(pr), 0.0)),
                "Cons3": c3, "MonthEnd": me, "MonthStart": ms}
        base = {k: np.nan_to_num(v) for k, v in base.items()}
        dirs, flts = {}, {}
        for T in N.TIMES:
            d = {}
            for k, v in base.items():
                if rng is not None:
                    v = np.where(v != 0, (rng.integers(0, 2, nd) * 2 - 1).astype(float), 0.0)
                d[k + "+"] = v; d[k + "-"] = -v
            dirs[T] = d
            f = N.filters(F[T], days, T)
            flts[T] = {k: v for k, v in f.items() if k in ("none", "noevent", "vix_hi", "vix_lo") or k.startswith("wd_")}
        return dirs, flts
    if stage == "band":
        rng = np.random.default_rng(rand_seed) if rand_seed is not None else None
        f0 = N.filters(F[150], days, 150)
        DAYF = ("none", "vix_", "event", "noevent", "wd_", "prev_", "gap_", "d5_")
        dirs, flts = {}, {}
        for nm in N.TRIG_NAMES:
            sg_ = N.TRIG[nm][1]
            if rng is not None:
                z = (rng.integers(0, 2, len(days)) * 2 - 1).astype(float); dirs[nm] = {"RNDf": z, "RNDa": -z}
            else:
                dirs[nm] = {"follow": sg_, "fade": -sg_}
            flts[nm] = {k: v for k, v in f0.items() if any(k.startswith(p) for p in DAYF)}
        return dirs, flts
    dsel, fsel = select(stage)
    dirs, flts = {}, {}
    rng = np.random.default_rng(rand_seed) if rand_seed is not None else None
    for T in N.TIMES:
        d = N.dir_rules(F[T], vch, T)
        d = {k: v for k, v in d.items() if dsel(k)}
        if rng is not None:
            d = {f"RND{r}{sg}": (rng.integers(0, 2, len(days)) * 2 - 1).astype(float) * sgn
                 for r, sgn in [(0, 1)] for sg in ("+",)} if False else None
            base = N.dir_rules(F[T], vch, T)
            n = len([k for k in base if dsel(k)]) // 2
            d = {}
            for r in range(n):
                z = (rng.integers(0, 2, len(days)) * 2 - 1).astype(float)
                d[f"RND{r}+"] = z; d[f"RND{r}-"] = -z
        dirs[T] = d
        f = N.filters(F[T], days, T)
        flts[T] = {k: v for k, v in f.items() if fsel(k)}
    if stage == "vote":
        # [결과 전 고정] 28개 방향 규칙(따라 기준)의 부호 합 S. S>=k 롱 / S<=-k 숏 (follow), 반대 방향 = fade. k=3,5,8
        for T in N.TIMES:
            base = N.dir_rules(F[T], vch, T)
            S = sum(v for k, v in base.items() if k.endswith("+"))
            d = {}
            for k in (3, 5, 8):
                z = np.where(S >= k, 1.0, np.where(S <= -k, -1.0, 0.0))
                d[f"Vote{k}_follow"] = z; d[f"Vote{k}_fade"] = -z
            dirs[T] = d
        return dirs, flts
    if stage == "ridge":
        # [결과 전 고정] 릿지(λ=전체 분산의 1.0, 표준화 특징 25개) — 매달 직전 12개월(60일 이상)로 학습, 목표 = T 시가→15:55 시가 수익률.
        # 예측 ŷ 부호 = 방향(ridge_all) / |ŷ| 가 학습 구간 |ŷ| 중앙값 이상일 때만(ridge_hi). 반대 방향도 같이. 무조건 롱·숏 기준선 포함.
        dts = np.array([x["d"] for x in days])
        keys = ["am", "vw", "pc", "pos", "r30", "f30", "qqq", "volr30", "d5", "gap", "vwdist", "amrng", "soxx", "pdlast", "uup", "ief",
                "nvda", "lag", "slope", "aroon", "obv", "streak", "eff", "rv", "lunch"]
        kE = [int(np.searchsorted(x["m"], N.EOD)) for x in days]
        for T in N.TIMES:
            f = F[T]
            X = np.column_stack([np.nan_to_num(f[k]) for k in keys])
            jj = np.array([np.searchsorted(x["m"], T) for x in days])
            y = np.array([(x["o"][min(kE[i], len(x["m"]) - 1)] / x["o"][jj[i]] - 1) if jj[i] < len(x["m"]) else np.nan for i, x in enumerate(days)])
            ok = np.isfinite(y) & np.isfinite(f["j"])
            if NULL_SEED is not None:
                yy_ = y[ok].copy(); np.random.default_rng(NULL_SEED * 7 + T).shuffle(yy_); y = y.copy(); y[ok] = yy_
            pred = np.zeros(len(days)); hi = np.zeros(len(days), bool)
            months = sorted({(d.year, d.month) for d in dts if d >= date(2025, 1, 1)})
            for (yy, mo) in months:
                ms = date(yy, mo, 1); ps = date(yy - 1, mo, 1) if RIDGE_MONTHS == 12 else (date(yy, mo - 6, 1) if mo > 6 else date(yy - 1, mo + 6, 1))
                tr = ok & (dts >= ps) & (dts < ms); te = (dts >= ms) & (dts < date(yy + (mo == 12), mo % 12 + 1, 1))
                if tr.sum() < 60: continue
                mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
                Z = (X - mu) / sd; Zt = Z[tr]; yt = y[tr] - y[tr].mean()
                w = np.linalg.solve(Zt.T @ Zt + len(Zt) * RIDGE_LAM * np.eye(Z.shape[1]), Zt.T @ yt)
                pt = Zt @ w; pred[te] = Z[te] @ w; hi[te] = np.abs(Z[te] @ w) >= np.median(np.abs(pt))
            d = {}
            for nm, mask in (("ridge_all", np.ones(len(days), bool)), ("ridge_hi", hi)):
                z = np.where(mask & (pred != 0), np.sign(pred), 0.0)
                d[nm + "+"] = z; d[nm + "-"] = -z
            d["AlwaysLong"] = np.ones(len(days)); d["AlwaysShort"] = -np.ones(len(days))
            dirs[T] = d
        flts = {T: {k: v for k, v in flts[T].items() if k in ("none", "noevent", "vix_hi", "vix_lo", "amrng_hi", "amrng_lo")} for T in N.TIMES}
        return dirs, flts
    if stage != "v1":
        DAYF = ("none", "vix_", "event", "noevent", "wd_", "prev_", "gap_", "d5_")
        f0 = N.filters(F[150], days, 150)
        for nm in N.TRIG_NAMES:
            sg_ = N.TRIG[nm][1]
            if rng is not None:
                z = (rng.integers(0, 2, len(days)) * 2 - 1).astype(float)
                dirs[nm] = {"RNDf": z, "RNDa": -z}
            else:
                dirs[nm] = {"follow": sg_, "fade": -sg_}
            flts[nm] = {k: v for k, v in f0.items() if any(k.startswith(p) for p in DAYF)}
    return dirs, flts


if __name__ == "__main__":
    days, F, vch, R = prep()
    if STAGE in ("rand", "rand5", "randband", "randcal", "rand7", "rand8", "randbond", "randbond2", "randbond3"):
        out = []
        for s in range(5 if STAGE == "rand" else 3):
            dirs, flts = make(days, F, vch, "band" if STAGE == "randband" else ("cal" if STAGE == "randcal" else ("v8" if STAGE == "rand8" else ("bond" if STAGE == "randbond" else ("bond2" if STAGE == "randbond2" else ("bond3" if STAGE == "randbond3" else "v2"))))), rand_seed=1000 + s)
            ev = N.evaluate(days, R, dirs, flts, wf=True)
            out.append(ev); print("rand", s, ev["ngroups"], flush=True)
        pickle.dump(out, open(sys.argv[2], "wb"))
    else:
        dirs, flts = make(days, F, vch, "v2" if STAGE in ("v5", "v7") else ("bond" if STAGE == "bondf" else STAGE))
        if STAGE == "ridge":
            pass
        if STAGE == "vote":
            flts = {T: {k: v for k, v in flts[T].items() if k in ("none", "vix_hi", "vix_lo", "noevent")} for T in N.TIMES}
        ev = N.evaluate(days, R, dirs, flts, wf=(STAGE not in ("vote", "ridge")))
        print("groups", ev["ngroups"], flush=True)
        pickle.dump(ev, open(sys.argv[2], "wb"))


def prep_for_chain(days):
    other = {k: N.load_other(k) for k in ("QQQ", "SOXX", "UUP", "IEF", "NVDA") + N.EXTRA}
    ext = N.daily_ext()
    F = N.features(days, other)
    vch = N.vix_prev_change(days, ext)
    N.day_level(days, F, ext)
    return F, vch, F[150]["_event"]
