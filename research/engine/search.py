# -*- coding: utf-8 -*-
"""
engine/search.py — 무작위 탐색 모드 (토큰 0, 사용자 PC 에서 매일 14:00~22:30 돈다)
==============================================================================
엔진 부품(parts.ENTRIES 의 진입 신호)은 그대로 쓰고, 숫자를 무작위로 바꾼 조합을 계속 만들어 채점한다.
  · 체결: 시장가 / 신호 봉 종가 −x% 지정가(유효 n분) / VWAP 지정가
  · 손절: 신호 봉 끝(최소·최대 폭 무작위) / 고정 % / 일봉 ATR 배수
  · 청산: 익절 %·보유 시간 / ATR 추적 / 본전 이동 + 익절 / 불타기(추가 지점 무작위)
  · 날 필터 0~2개(갭·거래량·변동성·요일·전날 방향·VIX·실적 반응일 등, 문턱 무작위) · 방향
  · 신호 봉 길이 1·3·5·15분 · 신호 시간대(시작 10:00/10:30/11:30, 마감 무작위)
  · 크기 조절: 고정 / 변동성 반비례 / 2연패 뒤 절반 / 이긴 뒤 1.5배 (R 에 크기를 곱해 채점)

정직한 평가 (엔진 report 와 같은 대표 규칙)
  매달 1일, 직전 6개월 성적(lcb = 평균 − 표준오차, 매매 ≥ 8)으로 지금까지 시험한 모든 조합 중 상위 5개를 골라 그 달에 쓴다.
  달마다 상위 10개만 기억하면 되므로(그 달 선택은 그 조합 자신의 과거 성적으로만 정해짐) 수백만 개를 시험해도 저장은 작다.
  → 시험한 조합이 늘수록 '운 좋은 조합' 도 늘지만, 그 달 성적은 고를 때 보지 않은 성적이라 착시가 아니다.

미래 정보: 날 필터는 10:00 까지 정보(+ 전날까지 일봉·VIX·실적 일정). 신호는 10:00 이후 5분봉. 진입은 신호 봉이 끝난 다음 분.

사용
  python research/engine/search.py --until 22:30          # 그 시각까지 탐색, 10분마다 저장, 끝에 보고서
  python research/engine/search.py --minutes 5            # 시험용
  python research/engine/search.py --report               # 저장된 결과로 보고서만
결과: research/search/pool_<부품해시>.json (달별 상위 조합) · research/search/search_report.md
"""
import argparse
import csv
import hashlib
import json
import math
import random
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

RES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RES))
from engine import data as ED  # noqa: E402
from engine import parts as P  # noqa: E402
from engine.data import EOD_M, LAST_ENTRY_M  # noqa: E402

OUT = RES / "search"
OOS_START = date(2025, 4, 1)
JUDGE_END = date(2026, 9, 22)
NEW_START = date(2026, 9, 23)
TRAIN, TOPK, KEEP, MIN_N = 6, 5, 10, 20   # 2026-10-05 밤: 8→20 (첫날 탐색이 매매 몇 번짜리 '복권' 조합을 고름)
COST = P.COST
TFS = (1, 3, 5, 15)
STARTS = (30, 60, 120)
SIZES = ("FLAT",)   # 2026-10-06 사용자: 실전은 복리(계좌 비율 고정) — 크기 조절은 R 비교를 부풀리므로 뺀다. 복리는 보고서 계좌 시뮬레이션에서
BASE2 = {"entry": "PB2", "tf": 5, "start": 30, "end": 150, "exec": ["MKT"], "stop": ["bar", 0.0, 0.015, 0.025],
         "exit": ["tp", 0.03, 120], "filters": [], "dir": "both", "size": "FLAT"}


def parts_hash():
    h = hashlib.sha256()
    for f in ("parts.py", "data.py", "search.py"):
        h.update((RES / "engine" / f).read_bytes())
    return h.hexdigest()[:8]


# ── 외부 데이터 (없으면 그 필터는 안 씀) ─────────────────────
def load_vix():
    p = RES / "data_ext" / "daily" / "VIX.csv"
    if not p.exists():
        return {}
    rows = [(date.fromisoformat(r["date"][:10]), float(r["Close"])) for r in csv.DictReader(open(p, encoding="utf-8"))
            if r.get("Close")]
    rows.sort()
    out = {}
    for k in range(20, len(rows)):
        prev = rows[k - 1][1]
        ma = sum(x[1] for x in rows[k - 20:k]) / 20
        out[rows[k][0]] = (prev, prev / ma)   # 그날 '전날 종가' 와 '전날 종가 / 직전 20일 평균'
    return out


def load_earn_react(days):
    p = RES / "data_ext" / "earnings.csv"
    if not p.exists():
        return set()
    rep = sorted({date.fromisoformat(r["reported_date"]) for r in csv.DictReader(open(p, encoding="utf-8"))})
    ds = [D.d for D in days]
    out = set()
    for r in rep:
        nxt = [d for d in ds if d > r]
        if nxt and (nxt[0] - r).days <= 4:
            out.add(nxt[0])
    return out


# ── 하루 특징 (10:00 까지 / 전날까지) ────────────────────────
def day_features(days):
    vix = load_vix()
    er = load_earn_react(days)
    F = {}
    pcs = {}
    atrs = [D.ctx["atr10p"] for D in days]
    for k, D in enumerate(days):
        past = atrs[max(0, k - 60):k]
        inv = min(1.5, max(0.5, float(np.median(past)) / D.ctx["atr10p"])) if len(past) >= 10 else 1.0
        x = D.m < 30
        v30 = float(D.v[x].sum()) / max(D.ctx["vol30_avg"], 1.0)
        ib = (float(D.h[x].max()) - float(D.l[x].min())) / max(D.ctx["ib30_avg"], 1e-9) if x.any() else 1.0
        xi = np.where(x)[0]
        mv = float(D.c[xi[-1]]) / D.ctx["open"] - 1 if len(xi) else 0.0
        prev_up = (D.ctx["pc"] > days[k - 1].ctx["pc"]) if k > 0 else None
        vv = vix.get(D.d)
        F[k] = dict(gap=D.ctx["gap"], rvol=v30, ib=ib, mv30=mv, atr_hi=D.ctx["atr_hi"], nr7=D.ctx["nr7"],
                    wd=D.ctx["weekday"], prev_up=prev_up, sma=D.ctx["sma50_up"], atrp=D.ctx["atr10p"],
                    vix=vv[0] if vv else None, vixr=vv[1] if vv else None, earn=D.d in er, inv=inv)
        pcs[k] = D.ctx["pc"]
    return F


FILTER_SPACE = [   # 필터도 부품마다 대표 문턱 하나 (2026-10-05 밤)
    ("absgap>=", [0.01]), ("absgap<", [0.01]), ("rvol>=", [1.3]), ("rvol<", [1.0]), ("ib>=", [1.2]), ("ib<", [0.8]),
    ("absmv30>=", [0.015]), ("absmv30<", [0.005]), ("atr_hi", [1]), ("atr_lo", [1]), ("nr7", [1]), ("not_nr7", [1]),
    ("wd_not", [0]), ("wd_not", [4]), ("wd_mid", [1]), ("prev_up", [1]), ("prev_dn", [1]),
    ("vix>=", [20]), ("vix<", [20]), ("vixr>=", [1.1]), ("vixr<", [1.0]), ("earn", [1]), ("not_earn", [1]),
    ("atrp>=", [0.06]), ("atrp<", [0.05]),
]


def filt_ok(f, name, v):
    g = f
    if name == "absgap>=":
        return abs(g["gap"]) >= v
    if name == "absgap<":
        return abs(g["gap"]) < v
    if name == "rvol>=":
        return g["rvol"] >= v
    if name == "rvol<":
        return g["rvol"] < v
    if name == "ib>=":
        return g["ib"] >= v
    if name == "ib<":
        return g["ib"] < v
    if name == "absmv30>=":
        return abs(g["mv30"]) >= v
    if name == "absmv30<":
        return abs(g["mv30"]) < v
    if name == "atr_hi":
        return bool(g["atr_hi"])
    if name == "atr_lo":
        return not g["atr_hi"]
    if name == "nr7":
        return bool(g["nr7"])
    if name == "not_nr7":
        return not g["nr7"]
    if name == "wd_not":
        return g["wd"] != v
    if name == "wd_mid":
        return g["wd"] in (1, 2, 3)
    if name == "prev_up":
        return g["prev_up"] is True
    if name == "prev_dn":
        return g["prev_up"] is False
    if name in ("vix>=", "vix<", "vixr>=", "vixr<"):
        key = "vix" if name.startswith("vix>") or name.startswith("vix<") else "vixr"
        x = g[key]
        if x is None:
            return False
        return x >= v if ">=" in name else x < v
    if name == "earn":
        return g["earn"]
    if name == "not_earn":
        return not g["earn"]
    if name == "atrp>=":
        return g["atrp"] >= v
    if name == "atrp<":
        return g["atrp"] < v
    return True


DIRS = ("both", "long", "short", "regime50", "gapdir", "mv30dir")


def dir_ok(f, d, s):
    if d == "both":
        return True
    if d == "long":
        return s > 0
    if d == "short":
        return s < 0
    if d == "regime50":
        return (s > 0) == bool(f["sma"])
    if d == "gapdir":
        return s * f["gap"] > 0
    return s * f["mv30"] > 0


# ── 무작위 조합 ─────────────────────────────────────────
def rand_cfg(rng, entries):
    e = rng.choice(entries)
    tf = rng.choice(TFS)
    start = rng.choice(STARTS)
    end = rng.choice([x for x in (90, 150, 330) if x > start])
    # 2026-10-05 밤 사용자 결정: '숫자 바꾸기' 가 아니라 '부품 조합' 탐색. 숫자는 부품마다 대표값 하나로 고정.
    ex = rng.choice([["MKT"], ["LIM", 0.001, 15], ["VWAP", 0.0005, 30]])
    st = rng.choice([["bar", 0.0, 0.015, 0.025], ["bar", 0.0, 0.01, 0.03], ["fix", 0.02], ["atr", 0.5]])
    xt = rng.choice([["tp", 0.02, 120], ["tp", 0.03, 120], ["tp", None, None], ["tp", None, 60], ["trail", 1.5],
                     ["be", 0.015, 0.03], ["pyr", 0.015, 1]])
    nf = rng.choice([0, 1, 1, 2])
    fl = []
    for _ in range(nf):
        name, vals = rng.choice(FILTER_SPACE)
        fl.append([name, rng.choice(vals)])
    return {"entry": e, "tf": tf, "start": start, "end": end, "exec": ex, "stop": st, "exit": xt, "filters": fl,
            "dir": rng.choice(DIRS), "size": rng.choice(SIZES)}


def cfg_key(c):
    return json.dumps(c, sort_keys=True, separators=(",", ":"))


def cfg_name(c):
    ex = c["exec"]
    exs = "MKT" if ex[0] == "MKT" else f"{ex[0]}{ex[1] * 100:+.2f}%/{ex[2]}m"
    st = c["stop"]
    sts = {"bar": lambda: f"봉끝{st[2] * 100:.1f}~{st[3] * 100:.1f}%", "fix": lambda: f"고정{st[1] * 100:.1f}%",
           "atr": lambda: f"ATR×{st[1]}"}[st[0]]()
    xt = c["exit"]
    if xt[0] == "tp":
        xs = f"익절{'-' if xt[1] is None else f'{xt[1] * 100:.1f}%'}/{'마감' if xt[2] is None else f'{xt[2]}분'}"
    elif xt[0] == "trail":
        xs = f"추적ATR×{xt[1]}"
    elif xt[0] == "be":
        xs = f"+{xt[1] * 100:.1f}%본전→익절{'-' if xt[2] is None else f'{xt[2] * 100:.0f}%'}"
    else:
        xs = f"불타기+{xt[1] * 100:.1f}%{'추적' if xt[2] else ''}"
    fs = ",".join(f"{a}{b}" for a, b in c["filters"]) or "필터없음"
    hm = lambda m: f"{(570 + m) // 60}:{(570 + m) % 60:02d}"
    return f"{c['entry']}@{c['tf']}분 {hm(c['start'])}~{hm(c['end'])}|{exs}|{sts}|{xs}|{fs}|{c['dir']}|{c['size']}"


# ── 시뮬레이션 ──────────────────────────────────────────
def fill(D, sg, s, ex):
    """sg = (신호 봉 끝 분, 기준가, 신호 봉 종가, 신호 봉 VWAP, 신호 봉 ATR)"""
    m0 = sg[0]
    if m0 > LAST_ENTRY_M:
        return None
    j = int(np.searchsorted(D.m, m0))
    if j >= len(D.m):
        return None
    if ex[0] == "MKT":
        return j, float(D.o[j])
    if ex[0] == "LIM":
        lim = sg[2] * (1 - s * ex[1])
    else:
        lim = sg[3] * (1 + s * ex[1])
    valid = ex[2]
    k = j
    lastm = min(m0 + valid, LAST_ENTRY_M)
    while k < len(D.m) and D.m[k] < lastm:
        if (s > 0 and D.l[k] <= lim) or (s < 0 and D.h[k] >= lim):
            return k, (min(float(D.o[k]), lim) if s > 0 else max(float(D.o[k]), lim))
        k += 1
    return None


def stop_sd(D, s, e, ref, st):
    if st[0] == "bar":
        r = ref * (1 - s * st[1])
        sd = s * (e - r) / e
        if not np.isfinite(sd) or sd <= 0 or sd > st[3]:
            return None
        return max(sd, st[2])
    sd = st[1] if st[0] == "fix" else st[1] * D.ctx["atr10p"]
    if not np.isfinite(sd) or sd < 0.01 or sd > 0.05:
        return None
    return sd


def _fi(mask, start=0):
    w = np.flatnonzero(mask[start:])
    return int(w[0]) + start if len(w) else None


def sim(D, j, e, s, sd, atr, xt):
    end = int(np.searchsorted(D.m, EOD_M))
    if end <= j:
        return None
    o, h, l, c, mm = D.o[j:end], D.h[j:end], D.l[j:end], D.c[j:end], D.m[j:end]
    fav = s * ((h if s > 0 else l) / e - 1)
    adv = s * ((l if s > 0 else h) / e - 1)
    ro = s * (o / e - 1)
    cr = s * (c / e - 1)
    last = len(c) - 1

    def sx(k, lvl):
        return min(lvl, ro[k]) if k > 0 else lvl

    kS = _fi(adv <= -sd)
    legs = 1
    if xt[0] == "tp":
        tp, tmin = xt[1], xt[2]
        kE = last if tmin is None else min(last, max(0, int(np.searchsorted(mm, mm[0] + tmin)) - 1))
        kT = _fi(fav >= tp) if tp is not None else None
        if kS is not None and kS <= kE and (kT is None or kS <= kT):
            r = sx(kS, -sd)
        elif kT is not None and kT <= kE:
            r = tp
        else:
            r = cr[kE]
    elif xt[0] in ("trail", "pyr"):
        mult = xt[1] if xt[0] == "trail" else 1.5
        ktr = mult * atr / e if np.isfinite(atr) else 2 * sd
        best = np.maximum.accumulate(cr)
        trail = np.concatenate([[-sd], np.maximum(-sd, best[:-1] - ktr)])
        if xt[0] == "trail":
            kT = _fi(adv <= trail)
            r = sx(kT, trail[kT]) if kT is not None else cr[last]
        else:
            add = xt[1]
            kA = _fi(fav >= add)
            if kS is not None and (kA is None or kS <= kA):
                r = sx(kS, -sd)
            elif kA is None:
                r = cr[last]
            else:
                lvl = np.maximum(0.0, trail) if xt[2] else np.zeros(len(c))
                kX = _fi(adv <= lvl, kA + 1)
                r1 = sx(kX, lvl[kX]) if kX is not None else cr[last]
                r = r1 + (r1 - add)
                legs = 2
    else:  # be
        trig, tp = xt[1], xt[2]
        kA = _fi(fav >= trig)
        kT = _fi(fav >= tp) if tp is not None else None
        if kS is not None and (kA is None or kS <= kA) and (kT is None or kS <= kT):
            r = sx(kS, -sd)
        elif kA is None:
            r = cr[last]
        else:
            kB = _fi(adv <= 0, kA + 1)
            if kT is not None and (kB is None or kT <= kB):
                r = tp
            else:
                r = sx(kB, 0.0) if kB is not None else cr[last]
    return (r - legs * COST) / sd


class World:
    def __init__(self):
        t0 = time.time()
        self.days = ED.build(end=None, verbose=False, tfs=TFS)
        self.nd = len(self.days)
        self.F = day_features(self.days)
        self.ds = [D.d for D in self.days]
        keys = sorted({(d.year, d.month) for d in self.ds})
        self.keys = keys
        self.mi = np.array([keys.index((d.year, d.month)) for d in self.ds])
        self.k0 = next(k for k, ym in enumerate(keys) if date(*ym, 1) >= OOS_START)
        self.sig = {}
        for tf in TFS:
            P.TF = tf
            for D in self.days:
                D.b5, D.b5list = D.bars[tf]
            for st in STARTS:
                P.SIG_A = st
                for name, fn in P.ENTRIES.items():
                    lst = []
                    for D in self.days:
                        b = D.b5
                        out = {}
                        for s_, (i, ref) in fn(D).items():
                            out[s_] = (int(b["m"][i]) + tf, float(ref), float(b["c"][i]), float(b["vw"][i]),
                                       float(b["atr"][i]), int(b["m"][i]))
                        lst.append(out)
                    self.sig[(name, tf, st)] = lst
        P.TF, P.SIG_A = 5, 30
        for D in self.days:
            D.b5, D.b5list = D.bars[5]
        print(f"  준비: {self.nd}일 ({self.ds[0]} ~ {self.ds[-1]}) · 진입 {len(self.sig)}종 · {time.time() - t0:.0f}s", flush=True)

    def run(self, c, want_sd=False):
        R = np.full(self.nd, np.nan, np.float32)
        SDa = np.full(self.nd, np.nan, np.float32)
        sigs = self.sig.get((c["entry"], c.get("tf", 5), c.get("start", 30)))
        if sigs is None:
            return None
        size = c.get("size", "FLAT")
        w, streak = 1.0, 0
        for k in range(self.nd):
            sg = sigs[k]
            if not sg:
                continue
            f = self.F[k]
            if any(not filt_ok(f, a, b) for a, b in c["filters"]):
                continue
            D = self.days[k]
            cand = sorted((v[0], s, v) for s, v in sg.items() if dir_ok(f, c["dir"], s) and v[5] <= c["end"])
            for _, s, v in cand:
                fl = fill(D, v, s, c["exec"])
                if fl is None:
                    continue
                j, e = fl
                sd = stop_sd(D, s, e, v[1], c["stop"])
                if sd is None:
                    continue
                r = sim(D, j, e, s, sd, v[4], c["exit"])
                if r is not None:
                    if size == "INV_ATR":
                        w = f["inv"]
                    elif size == "CUT2L":
                        w = 0.5 if streak >= 2 else 1.0
                    elif size == "PRESS":
                        w = 1.5 if streak < 0 else 1.0
                    R[k] = r * w
                    SDa[k] = sd
                    # streak: 양수 = 연패 수, 음수 = 직전 승
                    streak = (max(streak, 0) + 1) if r < 0 else -1
                    break
        return (R, SDa) if want_sd else R

    def monthly(self, R):
        nm = len(self.keys)
        X = np.nan_to_num(R, nan=0.0)
        ok = ~np.isnan(R)
        S = np.bincount(self.mi, X, nm)
        N = np.bincount(self.mi, ok.astype(float), nm)
        Q = np.bincount(self.mi, X * X, nm)
        return S, N, Q

    def scores(self, R):
        """각 OOS 달 k 에 대해 직전 TRAIN 개월 lcb 점수 (매매 < MIN_N 이면 −inf)"""
        S, N, Q = self.monthly(R)
        out = {}
        for k in range(self.k0, len(self.keys)):
            a = max(0, k - TRAIN)
            s, n, q = S[a:k].sum(), N[a:k].sum(), Q[a:k].sum()
            if n < MIN_N:
                continue
            mu = s / n
            var = (q - n * mu * mu) / (n - 1) if n > 1 else 1e9
            out[k] = mu - math.sqrt(max(var, 0) / n)
        return out


class Pool:
    """달별 상위 KEEP 개 (점수, 조합) + 그 조합들의 날짜별 R"""

    def __init__(self, path):
        self.path = path
        self.best = {}    # k(str) -> [[score, key], ...]
        self.cfg = {}     # key -> cfg
        self.tried = 0
        self.seen = set()
        if path.exists():
            d = json.loads(path.read_text(encoding="utf-8"))
            self.best, self.cfg, self.tried = d["best"], d["cfg"], d["tried"]

    def offer(self, key, c, sc):
        hit = False
        for k, v in sc.items():
            lst = self.best.setdefault(str(k), [])
            if any(x[1] == key for x in lst):
                continue
            if len(lst) < KEEP or v > lst[-1][0]:
                lst.append([float(v), key])
                lst.sort(key=lambda x: -x[0])
                del lst[KEEP:]
                hit = True
        if hit:
            self.cfg[key] = c
        return hit

    def prune(self):
        live = {x[1] for lst in self.best.values() for x in lst}
        self.cfg = {k: v for k, v in self.cfg.items() if k in live}

    def save(self, meta):
        self.prune()
        self.path.write_text(json.dumps(dict(meta, tried=self.tried, best=self.best, cfg=self.cfg),
                                        ensure_ascii=False), encoding="utf-8")


def stats(r):
    r = r[~np.isnan(r)]
    if len(r) == 0:
        return "0회"
    cum = np.cumsum(r)
    dd = float((cum - np.maximum.accumulate(np.concatenate([[0], cum]))[1:]).min())
    t = r.mean() / (r.std(ddof=1) / math.sqrt(len(r))) if len(r) > 2 and r.std() > 0 else float("nan")
    return f"{len(r)}회 · 합계 {r.sum():+.1f}R · 평균 {r.mean():+.3f}R · 승률 {(r > 0).mean():.0%} · 낙폭 {dd:+.1f}R · t {t:.2f}"


def report(W, pool, Rcache):
    ds = np.array([d.toordinal() for d in W.ds])
    oosm = (ds >= OOS_START.toordinal()) & (ds <= JUDGE_END.toordinal())
    front = oosm & (ds < date(2025, 10, 1).toordinal())
    back = (ds >= date(2025, 10, 1).toordinal()) & (ds <= JUDGE_END.toordinal())
    new = ds >= NEW_START.toordinal()
    oos = np.full(W.nd, np.nan)
    picks = []
    for k in range(W.k0, len(W.keys)):
        lst = pool.best.get(str(k), [])[:TOPK]
        sel = W.mi == k
        if not lst:
            continue
        M_ = np.array([Rcache[x[1]][sel] for x in lst])
        with np.errstate(all="ignore"):
            import warnings
            warnings.simplefilter("ignore")
            oos[sel] = np.nanmean(M_, axis=0)
        picks.append((W.keys[k], lst))
    b2, b2sd = W.run(BASE2, want_sd=True)
    # 같은 크기(FLAT)로 다시 계산 + 손절폭 → 복리 계좌 시뮬레이션
    flat = np.full(W.nd, np.nan)
    ret3 = np.full(W.nd, np.nan)
    for k in range(W.k0, len(W.keys)):
        lst = pool.best.get(str(k), [])[:TOPK]
        sel = W.mi == k
        if not lst:
            continue
        rs, ss = [], []
        for x in lst:
            c = dict(pool.cfg[x[1]], size="FLAT")
            r_, s_ = W.run(c, want_sd=True)
            rs.append(r_[sel]); ss.append(s_[sel])
        rs, ss = np.array(rs), np.array(ss)
        with np.errstate(all="ignore"):
            import warnings
            warnings.simplefilter("ignore")
            flat[sel] = np.nanmean(rs, axis=0)
            ret3[sel] = np.nanmean(rs * ss, axis=0) * 3   # 계좌를 5등분해 각자 3배 = 하루 수익률
    b2ret3 = b2 * b2sd * 3

    def acct(dayret, mask, start=15_000_000, goal=100_000_000):
        eq, peak, mdd, hit = float(start), float(start), 0.0, None
        for i in np.where(mask)[0]:
            r = dayret[i]
            if np.isnan(r):
                continue
            eq *= max(0.0, 1 + float(r))
            peak = max(peak, eq); mdd = min(mdd, eq / peak - 1)
            if hit is None and eq >= goal:
                hit = W.ds[i]
        return f"1,500만 → **{eq / 1e4:,.0f}만** · 최대 낙폭 {mdd:.0%}" + (f" · 1억 도달 {hit}" if hit else "")
    L = [f"# 무작위 탐색 보고서 ({datetime.now():%Y-%m-%d %H:%M})", "",
         f"시험한 조합 누적 **{pool.tried:,}개** · 부품 해시 {pool.path.stem.split('_')[-1]} · 날짜 {W.ds[0]} ~ {W.ds[-1]} · 비용 0.08%",
         "평가: 매달 직전 6개월 lcb 상위 5개를 그 달에 사용(그 달 성적은 고를 때 안 본 성적).", "",
         "## 판정 구간 oos 2025-04-01 ~ 2026-09-22", "",
         f"- **탐색 대표 (같은 크기)**: {stats(flat[oosm])}",
         f"- (참고) 탐색 대표 (조합에 적힌 크기 조절 그대로): {stats(oos[oosm])}",
         f"- **②** (같은 비용): {stats(b2[oosm])}",
         f"- 고지(판정 아님) — 앞 2025-04~09: 탐색 {stats(flat[front])} / ② {stats(b2[front])}",
         f"- 고지 — 뒤 2025-10~: 탐색 {stats(flat[back])} / ② {stats(b2[back])}", "",
         "## 복리 계좌 시뮬레이션 (oos 2025-04-01 ~, 같은 크기 R, 비용 포함)", "",
         f"- 1회 위험 2% — 탐색 대표: {acct(flat * 0.02, oosm)} / ②: {acct(b2 * 0.02, oosm)}",
         f"- 계좌 전체 3배 — 탐색 대표: {acct(ret3, oosm)} / ②: {acct(b2ret3, oosm)}", "",
         f"## 새 날짜 {NEW_START}~ (전진 시험)", "", f"- 탐색: {stats(flat[new])}", f"- ②: {stats(b2[new])}", "",
         "## 달마다 고른 조합 (상위 5)", ""]
    for ym, lst in picks:
        L.append(f"- **{ym[0]}-{ym[1]:02d}**: " + " / ".join(f"{cfg_name(pool.cfg[x[1]])} ({x[0]:+.2f})" for x in lst[:TOPK]))
    (OUT / "search_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:14]), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", help="HH:MM 까지")
    ap.add_argument("--minutes", type=float)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    ph = parts_hash()
    pp = OUT / f"pool_{ph}.json"
    if a.report and not pp.exists():   # 탐색 도중 부품이 바뀌어 해시가 달라졌으면 가장 최근 결과 파일로 보고서
        olds = sorted(OUT.glob("pool_*.json"), key=lambda x: x.stat().st_mtime)
        if olds:
            pp = olds[-1]
            print(f"  (부품이 바뀌어 최근 결과 {pp.name} 로 보고서)", flush=True)
    pool = Pool(pp)
    W = World()
    # ② 재현 검사 (엔진 v1 과 같은 숫자여야 한다)
    b2 = W.run(BASE2)
    ds = np.array([d.toordinal() for d in W.ds])
    m = (ds >= OOS_START.toordinal()) & (ds <= JUDGE_END.toordinal())
    x = b2[m][~np.isnan(b2[m])]
    print(f"  ② 재현: oos {len(x)}회 {x.sum():+.1f}R (엔진 v1: 124회 +29.8R)", flush=True)
    # 저장된 조합을 오늘 데이터로 다시 계산 (새 날짜 반영)
    Rcache = {}
    old = dict(pool.cfg)
    pool.best = {}
    for key, c in old.items():
        R = W.run(c)
        if R is None:
            continue
        Rcache[key] = R
        pool.offer(key, c, W.scores(R))
    if a.report:
        report(W, pool, Rcache)
        return
    if a.until:
        hh, mm_ = map(int, a.until.split(":"))
        stop_at = datetime.now().replace(hour=hh, minute=mm_, second=0)
        if stop_at <= datetime.now():
            stop_at += timedelta(days=1)
    else:
        stop_at = datetime.now() + timedelta(minutes=a.minutes or 5)
    rng = random.Random(a.seed if a.seed is not None else time.time_ns())
    entries = list(P.ENTRIES)
    t0, n0, last_save = time.time(), pool.tried, time.time()
    meta = dict(parts_hash=ph, train=TRAIN, topk=TOPK)
    while datetime.now() < stop_at:
        c = rand_cfg(rng, entries)
        key = cfg_key(c)
        if key in pool.seen:
            continue
        pool.seen.add(key)
        R = W.run(c)
        pool.tried += 1
        if R is None or np.count_nonzero(~np.isnan(R)) < MIN_N:
            continue
        if pool.offer(key, c, W.scores(R)):
            Rcache[key] = R
        if time.time() - last_save > 600:
            pool.save(meta)
            Rcache = {k: v for k, v in Rcache.items() if k in pool.cfg}
            last_save = time.time()
            rate = (pool.tried - n0) / (time.time() - t0)
            print(f"  [{datetime.now():%H:%M}] 누적 {pool.tried:,}개 · 초당 {rate:.1f}개", flush=True)
    pool.save(meta)
    Rcache = {k: v for k, v in Rcache.items() if k in pool.cfg}
    print(f"  이번 실행 {pool.tried - n0:,}개 · {(time.time() - t0) / 60:.0f}분", flush=True)
    report(W, pool, Rcache)


if __name__ == "__main__":
    main()
