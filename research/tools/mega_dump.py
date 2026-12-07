# -*- coding: utf-8 -*-
"""
mega_lab.py — 세 규칙(② · 아룬 · 칼만) 진입은 그대로, 청산·분할·두 번째 아룬·그날 이슈를 대량으로 시험 (2026-10-08 사용자 요청)
PC 에서 토큰 없이 돌린다:  python research/tools/mega_lab.py        (SOXL_cloud 폴더, 10~30분)
결과: research/reports/mega_lab.md · research/dd/mega_lab_exits.csv · research/dd/mega_lab_second.csv · research/dd/mega_lab_days.csv

[결과 보기 전에 고정한 것]
진입 (바꾸지 않음): ② = PB2(엔진) · 칼만 = KF_X_F(엔진) · 아룬 = 아룬25 교차 + EMA50 기울기(트랙 J). 모두 신호 5분봉 다음 1분 시가에 진입, 정규장.
정책: 하루 첫 신호 하나(셋 중 가장 먼저, 같은 분이면 ② > 칼만 > 아룬).
A. 청산 약 170종 × 진입 방식 3종(전액 · 눌림 분할 · 불타기 분할) — 규칙별 · 정책 전체.
   손절: 봉 끝(1.5~2.5%, 넘으면 매매 안 함) · 고정 1% · 1.5% · 2%
   익절: 1.5 · 2 · 2.5 · 3 · 4 · 5% · 없음 / 보유: 60 · 120 · 240분 · 마감(15:55)
   본전 이동(+1% · +1.5% 도달 뒤) / 추적(최고 종가 대비 0.75 · 1 · 1.5% · 5분 ATR×1.5, +0% 또는 +1% 부터)
   분할 청산(전액 진입만): +1.5%/+2% 에서 절반 → 나머지 4% · 5% · 추적 1% · 마감, 나머지 손절은 본전 / 3분할(+1.5% · +3% · 나머지 추적 1%)
   분할 매수: 눌림 = 절반 진입 + 30분 안에 0.5% 불리하면 나머지 절반 / 불타기 = 절반 + 1% 유리하면 나머지 절반 (손절가는 첫 진입 기준 그대로)
B. 두 번째 아룬: 첫 매매(기본 청산) 청산 뒤의 아룬 신호 — N(14·25) × 필터(없음·ema·vwap) × 대기(0·15·30분) × 방향(아무·같은·반대) × 첫 매매 결과(아무·이김·짐) × 청산 24종.
C. 그날 이슈: 갭 · 전날 등락 · 5일 등락 · VIX 수준·변화 · 10년물·유가·달러·나스닥선물 전날 변화 · 첫 30분 범위 · 요일 · 실적 반응일 · (있으면) data_ext/events.csv 의 이벤트 날.
정직한 숫자 = 워크포워드: 매달 직전 6개월 lcb(평균−표준오차) 1등 설정을 그 달에 씀 → oos 2025-04-01 ~ 2026-09-22. 표의 1등(표본 안)은 착시 — 참고만.
복리: 1회 위험 2% · 계좌 3배 · 5배 / 3개월 구간 분포.
"""
import itertools
import math
import sys
import time
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

RES = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RES), str(RES / "tools")]
from engine import data as ED      # noqa: E402
from engine import parts as P      # noqa: E402
import aroon_lab as AL             # noqa: E402

COST = 0.0008
OOS_A, OOS_B, FRONT_B = date(2025, 4, 1), date(2026, 9, 22), date(2025, 10, 1)
EOD_M = 385
T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)


# ── 청산 설정 목록 ─────────────────────────────────────
def exit_specs():
    S = []
    for stop, tp, hold in itertools.product(("bar", 0.01, 0.015, 0.02), (0.015, 0.02, 0.025, 0.03, 0.04, 0.05, None), (60, 120, 240, 999)):
        if tp is None and hold == 999 and stop == "bar":
            pass
        S.append(dict(stop=stop, tp=tp, hold=hold))
    for be, tp, hold, stop in itertools.product((0.01, 0.015), (0.03, 0.04, 0.05), (120, 999), ("bar", 0.015)):
        S.append(dict(stop=stop, tp=tp, hold=hold, be=be))
    for tr, act, stop in itertools.product((0.0075, 0.01, 0.015, "atr"), (0.0, 0.01), ("bar", 0.015)):
        S.append(dict(stop=stop, tp=None, hold=999, trail=tr, act=act))
    for p1, rest, stop in itertools.product((0.015, 0.02), ("tp4", "tp5", "trail1", "eod"), ("bar", 0.015)):
        S.append(dict(stop=stop, part=(p1, rest)))
    for stop in ("bar", 0.015):
        S.append(dict(stop=stop, part3=True))
    for s in S:
        s.setdefault("tp", None); s.setdefault("hold", 999)
    return S


def spec_name(s):
    st = "봉끝" if s["stop"] == "bar" else f"손{s['stop'] * 100:g}%"
    if "part" in s:
        return f"{st}·절반@{s['part'][0] * 100:g}%→{s['part'][1]}"
    if "part3" in s:
        return f"{st}·3분할(1.5/3/추적1)"
    if "trail" in s:
        t = "ATR1.5" if s["trail"] == "atr" else f"{s['trail'] * 100:g}%"
        return f"{st}·추적{t}(+{s['act'] * 100:g}%부터)·마감"
    h = "마감" if s["hold"] == 999 else f"{s['hold']}분"
    tp = "없음" if s["tp"] is None else f"{s['tp'] * 100:g}%"
    be = f"·본전@{s['be'] * 100:g}%" if s.get("be") else ""
    return f"{st}·익절{tp}·{h}{be}"


ENTRY_MODES = ("전액", "눌림분할", "불타기분할")


# ── 한 매매의 경로 (진입 뒤 그날 마감까지) ─────────────────
class Path_:
    __slots__ = ("d", "m", "s", "e", "ref", "fav", "adv", "cr", "ro", "mm", "atr")

    def __init__(self, D, j, e, s, ref, atr):
        end = int(np.searchsorted(D.m, EOD_M))
        self.d, self.s, self.e, self.ref = D.d, s, e, ref
        o, h, l, c = D.o[j:end], D.h[j:end], D.l[j:end], D.c[j:end]
        self.mm = D.m[j:end].astype(int)
        self.m = int(D.m[j])
        self.fav = s * ((h if s > 0 else l) / e - 1)
        self.adv = s * ((l if s > 0 else h) / e - 1)
        self.cr = s * (c / e - 1)
        self.ro = s * (o / e - 1)
        self.atr = atr


def first_true(mask, start=0):
    w = np.flatnonzero(mask[start:])
    return int(w[0]) + start if len(w) else None


def stop_dist(p, stop):
    if stop == "bar":
        sd = p.s * (p.e - p.ref) / p.e
        if not np.isfinite(sd) or sd <= 0 or sd > 0.025:
            return None
        return max(sd, 0.015)
    return float(stop)


def run_exit(p, sp, sd, k0=0, lvl0=None):
    """k0 부터 청산 규칙 적용. 반환 (상대 이동 x, 청산 위치 k). lvl0 = 시작 손절 수준(상대, 음수 또는 0)."""
    n = len(p.cr)
    if k0 >= n:
        return float(p.cr[-1]), n - 1
    lvl = np.full(n, -sd if lvl0 is None else lvl0)
    if sp.get("be"):
        kb = first_true(p.fav >= sp["be"], k0)
        if kb is not None and kb + 1 < n:
            lvl[kb + 1:] = np.maximum(lvl[kb + 1:], 0.0)
    if sp.get("trail") is not None:
        tr = 1.5 * p.atr / p.e if sp["trail"] == "atr" else sp["trail"]
        if not np.isfinite(tr) or tr <= 0:
            tr = 0.01
        best = np.r_[-1.0, np.maximum.accumulate(p.cr[k0:])[:-1]]
        tl = best - tr
        act = np.maximum.accumulate(p.fav[k0:]) >= sp.get("act", 0.0)
        act = np.r_[False, act[:-1]]
        lvl[k0:] = np.where(act, np.maximum(lvl[k0:], tl), lvl[k0:])
    kS = first_true(p.adv <= lvl, k0)
    kT = first_true(p.fav >= sp["tp"], k0) if sp.get("tp") else None
    if sp.get("hold", 999) < 999:
        kE = int(np.searchsorted(p.mm, p.m + sp["hold"]))
        kE = min(max(kE, k0), n - 1)
        time_px = p.ro[kE] if kE < n - 1 or p.mm[kE] >= p.m + sp["hold"] else p.cr[kE]
    else:
        kE, time_px = n - 1, p.cr[n - 1]
    cands = []
    if kS is not None and kS <= kE:
        px = lvl[kS] if kS == 0 else min(lvl[kS], p.ro[kS])
        cands.append((kS, 0, px))
    if kT is not None and kT <= kE:
        cands.append((kT, 1, sp["tp"]))
    cands.append((kE, 2, time_px))
    k, _, x = min(cands)
    return float(x), int(k)


def sim(p, sp, mode="전액"):
    """반환 (순수익률 ret[전체 계획 크기 기준], R, 청산 분) 또는 None"""
    sd = stop_dist(p, sp["stop"])
    if sd is None:
        return None
    if "part" in sp or "part3" in sp:
        if mode != "전액":
            return None
        levels = (sp["part"][0],) if "part" in sp else (0.015, 0.03)
        w = 0.5 if "part" in sp else 1 / 3
        legs, k0, lvl0 = [], 0, None
        for lv in levels:
            kP = first_true(p.fav >= lv, k0)
            kS = first_true(p.adv <= (-sd if lvl0 is None else lvl0), k0)
            if kP is None or (kS is not None and kS <= kP):
                x, k = run_exit(p, dict(tp=None, hold=999), sd, k0, lvl0)
                rem = 1 - w * len(legs)
                ret = sum(legs) + rem * x - COST
                return ret, ret / sd, int(p.mm[k])
            legs.append(w * lv)
            k0, lvl0 = kP + 1, 0.0
        rem = 1 - w * len(legs)
        rest = sp["part"][1] if "part" in sp else "trail1"
        rs = {"tp4": dict(tp=0.04, hold=999), "tp5": dict(tp=0.05, hold=999), "trail1": dict(trail=0.01, act=0.0, hold=999),
              "eod": dict(hold=999)}[rest]
        x, k = run_exit(p, rs, sd, k0, 0.0)
        ret = sum(legs) + rem * x - COST
        return ret, ret / sd, int(p.mm[min(k, len(p.mm) - 1)])
    x, k = run_exit(p, sp, sd)
    if mode == "전액":
        ret = x - COST
        return ret, ret / sd, int(p.mm[k])
    # 분할 매수: 둘째 절반
    if mode == "눌림분할":
        lim = min(30, int(p.mm[-1] - p.m))
        kl = int(np.searchsorted(p.mm, p.m + lim))
        k2 = first_true(p.adv[:max(1, min(kl, k + 1))] <= -0.005)
        e2 = -0.005
    else:
        k2 = first_true(p.fav[:k + 1] >= 0.01)
        e2 = 0.01
    if k2 is None or k2 > k:
        ret = 0.5 * x - 0.5 * COST
    else:
        x2 = (1 + x) / (1 + e2) - 1
        ret = 0.5 * x + 0.5 * x2 - COST
    return ret, ret / sd, int(p.mm[k])


# ── 통계 ──────────────────────────────────────────────
def stats(R):
    R = np.asarray([r for r in R if np.isfinite(r)], float)
    if len(R) == 0:
        return dict(n=0, sum=0.0, mean=0.0, wr=0.0, dd=0.0)
    cum = np.cumsum(R)
    dd = float((cum - np.maximum.accumulate(np.r_[0, cum])[1:]).min())
    return dict(n=len(R), sum=float(R.sum()), mean=float(R.mean()), wr=float((R > 0).mean()), dd=dd)


def account(rets, L):
    eq = pk = 15_000_000.0
    mdd = 0.0
    for r in rets:
        eq *= max(1 + (0.02 * r[1] if L == "2%" else L * r[0]), 0.0)
        pk = max(pk, eq)
        mdd = min(mdd, eq / pk - 1 if pk else -1)
    return eq, mdd


def lcb(x):
    x = np.asarray(x, float)
    if len(x) < 2:
        return -1e9
    return float(x.mean() - x.std(ddof=1) / math.sqrt(len(x)))


def fmt_row(name, trades):
    o = [t for t in trades if OOS_A <= t[3] <= OOS_B]
    s = stats([t[1] for t in o])
    f = stats([t[1] for t in o if t[3] < FRONT_B])["sum"]
    b = stats([t[1] for t in o if t[3] >= FRONT_B])["sum"]
    e2, m2 = account(o, "2%")
    e3, m3 = account(o, 3)
    e5, m5 = account(o, 5)
    return (f"| {name} | {s['n']} | {s['wr']:.0%} | {s['sum']:+.1f}R | {s['mean']:+.3f} | {s['dd']:+.1f}R | {f:+.1f} / {b:+.1f} | "
            f"{e2 / 1e4:,.0f}만({m2:+.0%}) | {e3 / 1e4:,.0f}만({m3:+.0%}) | {e5 / 1e4:,.0f}만({m5:+.0%}) |")


HEAD = ["| 설정 | 매매 | 승률 | 합계 | 평균 | 낙폭 | 앞 / 뒤 | 2% 위험 | 3배 | 5배 |", "|---|---|---|---|---|---|---|---|---|---|"]


def windows3(trades, L):
    o = sorted([t for t in trades if OOS_A <= t[3] <= OOS_B], key=lambda t: (t[3], t[2]))
    mons = sorted({(t[3].year, t[3].month) for t in o})
    out = []
    for k in range(len(mons) - 2):
        w = set(mons[k:k + 3])
        out.append(account([t for t in o if (t[3].year, t[3].month) in w], L)[0] / 1e4)
    return out


def month_of(d):
    return (d.year, d.month)


# ── 메인 ──────────────────────────────────────────────
def main():
    log("데이터 준비(엔진)")
    days = ED.build(end=OOS_B, verbose=False)
    Dmap = {D.d: D for D in days}
    log("아룬 신호 준비")
    ad = {x["d"]: x for x in AL.prep(AL.load(str(RES.parent / "toss_data" / "soxl_lab" / "SOXL_1m.csv"))) if x["d"] <= OOS_B}
    sigs_ar = {(n, f): {d: AL.signals(x, n, f) for d, x in ad.items()} for n in (25, 14) for f in ("ema", "none", "vwap")}

    def atr_at(D, m_sig):
        i5 = int(np.searchsorted(D.b5["m"], m_sig))
        i5 = min(max(i5, 0), len(D.b5["m"]) - 1)
        a = D.b5["atr"][i5]
        return float(a) if np.isfinite(a) else float("nan")

    def eng_path(D, ent):
        sig = P.ENTRIES[ent](D)
        if not sig:
            return None
        s, (i5, ref) = min(sig.items(), key=lambda kv: kv[1][0])
        f = P.fill(D, i5, s, "MKT")
        if f is None:
            return None
        j, px = f
        return Path_(D, j, px, s, float(ref), atr_at(D, int(D.b5["m"][i5])))

    def ar_path(D, t_in, s, ref):
        if t_in > 360:
            return None
        j = int(np.searchsorted(D.m, t_in))
        if j >= len(D.m):
            return None
        return Path_(D, j, float(D.o[j]), s, float(ref), atr_at(D, t_in - 5))

    log("규칙별 첫 신호 경로")
    paths = {"②": {}, "칼만": {}, "아룬": {}}
    for D in days:
        p = eng_path(D, "PB2")
        if p: paths["②"][D.d] = p
        p = eng_path(D, "KF_X_F")
        if p: paths["칼만"][D.d] = p
        sl = sigs_ar[(25, "ema")].get(D.d) or []
        if sl:
            p = ar_path(D, *sl[0])
            if p: paths["아룬"][D.d] = p
    SPECS = exit_specs()
    configs = [(i, m) for i, sp in enumerate(SPECS) for m in ENTRY_MODES if m == "전액" or ("part" not in sp and "part3" not in sp)]
    log(f"청산 {len(SPECS)}종 · 설정 {len(configs)}개 × 규칙 3")
    RESU = {}   # (rule, cfg) -> {d: (ret, R, m_out)}
    for rule, pm in paths.items():
        for ci, (si, mode) in enumerate(configs):
            out = {}
            for d, p in pm.items():
                r = sim(p, SPECS[si], mode)
                if r:
                    out[d] = r
            RESU[(rule, ci)] = out
        log(f"  {rule} 끝")
    cname = [f"{spec_name(SPECS[si])}·{mode}" for si, mode in configs]
    alld = sorted(Dmap)
    months = sorted({month_of(d) for d in alld})

    def trades_of(rule, ci):
        return [(r[0], r[1], paths[rule][d].m, d) for d, r in sorted(RESU[(rule, ci)].items())]

    def wf_rule(rule):
        """규칙별 워크포워드: 매달 직전 6개월 lcb 1등 설정"""
        by = {ci: defaultdict(list) for ci in range(len(configs))}
        for ci in range(len(configs)):
            for d, r in RESU[(rule, ci)].items():
                by[ci][month_of(d)].append(r[1])
        pick = {}
        for k, mk in enumerate(months):
            if date(*mk, 1) < OOS_A:
                continue
            prev = months[max(0, k - 6):k]
            best, bs = None, -1e9
            for ci in range(len(configs)):
                x = [v for pm in prev for v in by[ci].get(pm, [])]
                if len(x) < 20:
                    continue
                sc = lcb(x)
                if sc > bs:
                    best, bs = ci, sc
            pick[mk] = best
        return pick

    L = ["# mega_lab — 세 규칙 진입 고정 · 청산/분할/두 번째 아룬/그날 이슈 대량 시험", "",
         f"oos {OOS_A} ~ {OOS_B} · 비용 0.08% · 청산 {len(SPECS)}종 × 진입 방식 → 설정 {len(configs)}개. "
         "**워크포워드(매달 직전 6개월 lcb 1등) 줄이 정직한 숫자.** '표본 안 상위' 표는 수백 개 중 1등이라 착시.", ""]
    # ── A1 규칙별
    L += ["## A. 청산·분할 — 규칙별", ""]
    base_ci = {}
    for rule, default in (("②", "봉끝·익절3%·120분·전액"), ("칼만", "봉끝·추적ATR1.5(+0%부터)·마감·전액"), ("아룬", "손1%·익절3%·120분·전액")):
        base_ci[rule] = cname.index(default)
        rows = []
        for ci in range(len(configs)):
            o = [r for d, r in RESU[(rule, ci)].items() if OOS_A <= d <= OOS_B]
            s = stats([r[1] for r in o])
            e3 = account([(r[0], r[1]) for r in sorted(((r[0], r[1], d) for d, r in RESU[(rule, ci)].items() if OOS_A <= d <= OOS_B), key=lambda z: z[2])], 3)[0]
            rows.append((ci, s, e3))
        pick = wf_rule(rule)
        wf = [(RESU[(rule, pick[month_of(d)])][d][0], RESU[(rule, pick[month_of(d)])][d][1], paths[rule][d].m, d)
              for d in alld if OOS_A <= d <= OOS_B and pick.get(month_of(d)) is not None and d in RESU[(rule, pick[month_of(d)])]]
        L += [f"### {rule}", "", *HEAD, fmt_row(f"기본 ({default})", trades_of(rule, base_ci[rule])), fmt_row("**워크포워드 선택**", wf)]
        rows.sort(key=lambda z: -z[2])
        for ci, s, e3 in rows[:12]:
            L.append(fmt_row(f"표본 안 상위: {cname[ci]}", trades_of(rule, ci)))
        cnt = defaultdict(int)
        for v in pick.values():
            if v is not None:
                cnt[cname[v]] += 1
        L += ["", "워크포워드가 자주 고른 설정: " + " · ".join(f"{k} {v}달" for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])[:6]), ""]
        for mode in ENTRY_MODES:
            ms = [stats([r[1] for d, r in RESU[(rule, ci)].items() if OOS_A <= d <= OOS_B])["mean"] for ci, (si, m) in enumerate(configs) if m == mode]
            L.append(f"- 진입 방식 '{mode}' 설정 평균 매매당 R: {np.mean(ms):+.3f} (설정 {len(ms)}개)")
        L.append("")
    # ── A2 정책 (하루 첫 신호) — 규칙별 워크포워드 선택 설정으로
    log("정책 합치기")
    picks = {r: wf_rule(r) for r in paths}

    def policy(cfg_of):
        out = []
        for d in alld:
            cands = []
            for pr, rule in enumerate(("②", "칼만", "아룬")):
                ci = cfg_of(rule, d)
                if ci is None or d not in RESU[(rule, ci)]:
                    continue
                cands.append((paths[rule][d].m, pr, rule, RESU[(rule, ci)][d]))
            if cands:
                m, _, rule, r = min(cands, key=lambda z: (z[0], z[1]))
                out.append((r[0], r[1], m, d, rule, r[2]))
        return out

    base_pol = policy(lambda rule, d: base_ci[rule])
    # ---- loss_lab 용: 매매별 진입 시점 특징 덤프 ----
    alt_ci = cname.index("봉끝·익절없음·60분·전액") if "봉끝·익절없음·60분·전액" in cname else None
    alt_pol = {t[3]: t for t in policy(lambda rule, d: alt_ci)} if alt_ci is not None else {}
    rows = []
    for t in base_pol:
        d, rule = t[3], t[4]
        D, p = Dmap[d], paths[rule][d]
        s, e = p.s, p.e
        j = int(np.searchsorted(D.m, p.m))
        k = max(j - 1, 0)
        o0 = float(D.o[0])
        hi, lo = float(D.h[:j].max()) if j > 0 else e, float(D.l[:j].min()) if j > 0 else e
        rng = hi - lo
        pos = (e - lo) / rng if rng > 0 else 0.5
        def mom(n):
            i = max(j - n, 0)
            return s * (e / float(D.c[i]) - 1)
        vol_now = float(D.v[max(j - 15, 0):j].mean()) if j > 0 else np.nan
        vol_day = float(D.v[:j].mean()) if j > 0 else np.nan
        rows.append(dict(d=d, rule=rule, side=s, m=p.m, ret=t[0], R=t[1],
                         R_alt=(alt_pol[d][1] if d in alt_pol and alt_pol[d][4] == rule else np.nan),
                         stop_pct=abs(e / p.ref - 1), vwap_dist=s * (e / float(D.vw1[k]) - 1),
                         from_open=s * (e / o0 - 1), range_so_far=rng / o0,
                         pos_in_range=(pos if s > 0 else 1 - pos), mom15=mom(15), mom30=mom(30), mom60=mom(60),
                         vol_ratio=(vol_now / vol_day if vol_day and vol_day > 0 else np.nan),
                         atr5_pct=(p.atr / e if p.atr == p.atr else np.nan)))
    pd.DataFrame(rows).to_csv(RES / "dd" / "loss_trades.csv", index=False, encoding="utf-8-sig")
    log(f"덤프 {len(rows)}건 → dd/loss_trades.csv")
    wf_pol = policy(lambda rule, d: picks[rule].get(month_of(d)))
    L += ["## A2. 정책: 셋 중 그날 첫 신호 하나", "", *HEAD, fmt_row("기본 청산(② 3%·칼만 ATR추적·아룬 1%/3%)", base_pol),
          fmt_row("**규칙별 워크포워드 청산**", wf_pol)]
    same = []
    for ci in range(len(configs)):
        tr = policy(lambda rule, d, ci=ci: ci)
        o = [t for t in tr if OOS_A <= t[3] <= OOS_B]
        same.append((account(o, 3)[0], ci, tr))
    same.sort(key=lambda z: -z[0])
    for e3, ci, tr in same[:10]:
        L.append(fmt_row(f"표본 안 상위(세 규칙 같은 청산): {cname[ci]}", tr))
    for L_ in (3, 5):
        for nm, tr in (("기본", base_pol), ("워크포워드", wf_pol)):
            v = windows3(tr, L_)
            if v:
                L.append(f"- 3개월 구간 {L_}배 · {nm}: 중앙값 {np.median(v):,.0f}만 · 최소 {min(v):,.0f}만 · 최대 {max(v):,.0f}만 · 원금 손실 {sum(x < 1500 for x in v)}/{len(v)}")
    L.append("")
    pd.DataFrame([dict(규칙=rule, 설정=cname[ci], **stats([r[1] for d, r in RESU[(rule, ci)].items() if OOS_A <= d <= OOS_B]))
                  for rule in paths for ci in range(len(configs))]).to_csv(RES / "dd" / "mega_lab_exits.csv", index=False, encoding="utf-8-sig")
    # ── B 두 번째 아룬
    log("두 번째 아룬")
    SEC_SPECS = [dict(stop=st, tp=tp, hold=h) for st, tp, h in itertools.product((0.007, 0.01, 0.015, "bar"), (0.015, 0.02, 0.03), (60, 120))]
    SEC_SPECS += [dict(stop=0.01, tp=None, hold=999, trail=0.01, act=0.0), dict(stop=0.01, tp=0.03, hold=120, be=0.01),
                  dict(stop=0.007, tp=0.021, hold=90), dict(stop="bar", tp=None, hold=999, trail="atr", act=0.0)]
    first = {t[3]: t for t in base_pol}
    rows, sec_trades = [], {}
    for (n, f), sg in sigs_ar.items():
        for gap, dirc, cond in itertools.product((0, 15, 30), ("아무", "같은", "반대"), ("아무", "이김", "짐")):
            cand = {}
            for d, t in first.items():
                if cond == "이김" and t[0] <= 0 or cond == "짐" and t[0] > 0:
                    continue
                side1 = paths[t[4]][d].s
                for t_in, s, ref in sg.get(d, []):
                    if t_in <= t[5] + gap:
                        continue
                    if dirc == "같은" and s != side1 or dirc == "반대" and s == side1:
                        continue
                    p = ar_path(Dmap[d], t_in, s, ref) if d in Dmap else None
                    if p:
                        cand[d] = p
                    break
            for si, sp in enumerate(SEC_SPECS):
                tr = []
                for d, p in cand.items():
                    r = sim(p, sp)
                    if r:
                        tr.append((r[0], r[1], p.m, d))
                key = (n, f, gap, dirc, cond, si)
                sec_trades[key] = tr
                o = [t for t in tr if OOS_A <= t[3] <= OOS_B]
                s = stats([t[1] for t in o])
                rows.append(dict(N=n, 필터=f, 대기=gap, 방향=dirc, 첫매매=cond, 청산=spec_name(sp), **s))
    df = pd.DataFrame(rows)
    df.to_csv(RES / "dd" / "mega_lab_second.csv", index=False, encoding="utf-8-sig")
    # 워크포워드로 두 번째 아룬 설정 고르기 (매달 직전 6개월 lcb, 매매 ≥ 15)
    keys = list(sec_trades)
    bym = {k: defaultdict(list) for k in keys}
    for k in keys:
        for t in sec_trades[k]:
            bym[k][month_of(t[3])].append(t[1])
    wf_sec = []
    pick_cnt = defaultdict(int)
    for kk, mk in enumerate(months):
        if date(*mk, 1) < OOS_A:
            continue
        prev = months[max(0, kk - 6):kk]
        best, bs = None, -1e9
        for k in keys:
            x = [v for pm in prev for v in bym[k].get(pm, [])]
            if len(x) < 15:
                continue
            sc = lcb(x)
            if sc > bs:
                best, bs = k, sc
        if best is not None and bs > 0:      # 직전 성적이 플러스일 때만 두 번째 매매
            pick_cnt[best] += 1
            wf_sec += [t for t in sec_trades[best] if month_of(t[3]) == mk]
    combined = sorted(base_pol + [(t[0], t[1], t[2], t[3], "아룬2", 0) for t in wf_sec], key=lambda t: (t[3], t[2]))
    L += ["## B. 두 번째 아룬 (첫 매매 청산 뒤)", "",
          f"설정 {len(keys)}개(N·필터·대기·방향·첫 매매 결과·청산 {len(SEC_SPECS)}종). 워크포워드는 직전 6개월 lcb 가 플러스인 달에만 두 번째 매매를 한다.", "",
          *HEAD, fmt_row("두 번째 아룬만 (워크포워드)", wf_sec), fmt_row("첫 매매(기본) + 두 번째 아룬(워크포워드)", combined), fmt_row("첫 매매만 (비교)", base_pol), "",
          "표본 안 상위 15 (oos 합계 순, 매매 ≥ 40 — 착시 주의):", "",
          "| N | 필터 | 대기 | 방향 | 첫 매매 | 청산 | 매매 | 승률 | 합계 | 평균 | 낙폭 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in df[df.n >= 40].sort_values("sum", ascending=False).head(15).iterrows():
        L.append(f"| {r.N} | {r['필터']} | {r['대기']} | {r['방향']} | {r['첫매매']} | {r['청산']} | {r.n} | {r.wr:.0%} | {r['sum']:+.1f}R | {r['mean']:+.3f} | {r.dd:+.1f}R |")
    L += ["", "워크포워드가 고른 설정: " + (" · ".join(f"N{k[0]}·{k[1]}·대기{k[2]}·{k[3]}·{k[4]}·{spec_name(SEC_SPECS[k[5]])} {v}달" for k, v in sorted(pick_cnt.items(), key=lambda kv: -kv[1])[:6]) or "없음(어느 달도 직전 성적이 플러스가 아님)"), ""]
    # ── C 그날 이슈
    log("그날 이슈")

    def daily(name):
        f = RES / "data_ext" / "daily" / f"{name}.csv"
        if not f.exists():
            return None
        x = pd.read_csv(f, parse_dates=["date"])
        return pd.Series(x["Close"].values, index=x["date"].dt.date).sort_index()

    ext = {k: daily(k) for k in ("VIX", "TNX", "OIL", "DXY", "NQ", "SOX")}
    ev = {}
    evf = RES / "data_ext" / "events.csv"
    if evf.exists():
        e_ = pd.read_csv(evf)
        ev = {pd.to_datetime(r["date"]).date(): str(r["event"]) for _, r in e_.iterrows()}

    def prev_chg(ser, d, lag=1):
        if ser is None:
            return np.nan
        idx = ser.index[ser.index < d]
        if len(idx) < lag + 1:
            return np.nan
        return float(ser[idx[-1]] / ser[idx[-1 - lag]] - 1)

    def prev_lvl(ser, d):
        if ser is None:
            return np.nan
        idx = ser.index[ser.index < d]
        return float(ser[idx[-1]]) if len(idx) else np.nan

    feats = []
    prev_pc = None
    for D in days:
        c = D.ctx
        chg_prev = float(c["pc"] / prev_pc - 1) if prev_pc else np.nan
        prev_pc = c["pc"]
        ib = D.h[D.m < 30].max() / D.l[D.m < 30].min() - 1 if (D.m < 30).any() else np.nan
        feats.append(dict(d=D.d, 갭=c["gap"], 전날=chg_prev,
                          ret5=c.get("ret5", np.nan), 첫30분범위=ib, 요일="월화수목금"[D.d.weekday()], 실적반응=bool(c.get("earn_react")),
                          VIX=prev_lvl(ext["VIX"], D.d), VIX변화=prev_chg(ext["VIX"], D.d), 금리변화=prev_chg(ext["TNX"], D.d),
                          유가변화=prev_chg(ext["OIL"], D.d), 달러변화=prev_chg(ext["DXY"], D.d), 나스닥선물=prev_chg(ext["NQ"], D.d),
                          이벤트=ev.get(D.d, "")))
    F = pd.DataFrame(feats).set_index("d")
    F.to_csv(RES / "dd" / "mega_lab_days.csv", encoding="utf-8-sig")
    T = pd.DataFrame([dict(d=t[3], R=t[1], 규칙=t[4]) for t in base_pol if OOS_A <= t[3] <= OOS_B]).set_index("d").join(F)
    L += ["## C. 그날 이슈별 성적 (정책: 첫 신호 하나 · 기본 청산, oos)", "",
          "구간은 결과 보기 전에 고정(분위 3등분 또는 부호). 표본이 작은 칸은 우연일 수 있다.", ""]

    def bucket_table(col, cuts=None, labels=None):
        x = T.dropna(subset=[col])
        if len(x) < 30:
            return []
        if cuts is None and pd.api.types.is_numeric_dtype(x[col]) and not pd.api.types.is_bool_dtype(x[col]):
            q = x[col].quantile([1 / 3, 2 / 3]).values
            cuts, labels = [-np.inf, q[0], q[1], np.inf], [f"하 (≤{q[0]:+.3g})", "중", f"상 (>{q[1]:+.3g})"]
        g = pd.cut(x[col], cuts, labels=labels) if cuts is not None else x[col]
        out = [f"**{col}**", "", "| 구간 | 매매 | 승률 | 합계 | 평균 | ② 평균 | 칼만 평균 | 아룬 평균 |", "|---|---|---|---|---|---|---|---|"]
        for k, y in x.groupby(g, observed=True):
            rm = lambda r: f"{y[y['규칙'] == r]['R'].mean():+.2f}" if (y['규칙'] == r).sum() >= 5 else "-"
            out.append(f"| {k} | {len(y)} | {(y.R > 0).mean():.0%} | {y.R.sum():+.1f}R | {y.R.mean():+.3f} | {rm('②')} | {rm('칼만')} | {rm('아룬')} |")
        return out + [""]

    for col in ("갭", "전날", "ret5", "첫30분범위", "VIX", "VIX변화", "금리변화", "유가변화", "달러변화", "나스닥선물"):
        L += bucket_table(col)
    L += bucket_table("요일")
    L += bucket_table("실적반응")
    if ev:
        T["이벤트있음"] = T["이벤트"].astype(str).str.len() > 0
        L += bucket_table("이벤트있음")
    else:
        L += ["(이벤트 날짜 파일 research/data_ext/events.csv 가 없어 CPI·FOMC 등은 못 봄 — date,event 두 열로 만들어 두면 다음 실행부터 포함)", ""]
    # 쉬는 날 필터 워크포워드: 매달 직전 6개월에서 '이 구간 날을 쉬면 lcb 가 가장 좋아지는' 필터 하나
    log("쉬는 날 필터 워크포워드")
    filt_defs = []
    for col in ("갭", "전날", "ret5", "첫30분범위", "VIX", "VIX변화", "금리변화", "유가변화", "달러변화", "나스닥선물"):
        x = F[col].dropna()
        if len(x) < 50:
            continue
        lo, hi = x.quantile([0.2, 0.8]).values
        filt_defs.append((f"{col} 하위20%", lambda d, c=col, v=lo: F.at[d, c] <= v if d in F.index and np.isfinite(F.at[d, c]) else False))
        filt_defs.append((f"{col} 상위20%", lambda d, c=col, v=hi: F.at[d, c] >= v if d in F.index and np.isfinite(F.at[d, c]) else False))
    filt_defs.append(("실적반응일", lambda d: bool(F.at[d, "실적반응"]) if d in F.index else False))
    for wd in "월화수목금":
        filt_defs.append((f"{wd}요일", lambda d, w=wd: F.at[d, "요일"] == w if d in F.index else False))
    allpol = [t for t in base_pol]
    bym2 = defaultdict(list)
    for t in allpol:
        bym2[month_of(t[3])].append(t)
    kept, pc = [], defaultdict(int)
    for kk, mk in enumerate(months):
        if date(*mk, 1) < OOS_A:
            continue
        prev = [t for pm in months[max(0, kk - 6):kk] for t in bym2.get(pm, [])]
        best, bs = None, lcb([t[1] for t in prev])
        for nm, fn in filt_defs:
            sc = lcb([t[1] for t in prev if not fn(t[3])])
            if sc > bs + 0.02:
                best, bs = (nm, fn), sc
        if best:
            pc[best[0]] += 1
        kept += [t for t in bym2.get(mk, []) if not (best and best[1](t[3]))]
    L += ["### 쉬는 날 필터 (워크포워드: 매달 직전 6개월에서 쉬면 가장 좋아지는 조건 하나를 그 달에 적용)", "", *HEAD,
          fmt_row("필터 없음", base_pol), fmt_row("**쉬는 날 필터 워크포워드**", kept), "",
          "고른 필터: " + (" · ".join(f"{k} {v}달" for k, v in sorted(pc.items(), key=lambda kv: -kv[1])) or "없음"), ""]
    out = RES / "reports" / "mega_lab.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    log(f"완료 → {out}")


if __name__ == "__main__":
    main()
