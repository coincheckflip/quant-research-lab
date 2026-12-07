# -*- coding: utf-8 -*-
"""
engine/run.py — SOXL 탐색 엔진 (설정 세션 2026-10-05, 트랙 I)
==============================================================================
부품 조합 = 진입(13) × 체결(3) × 손절(6) × 날 필터(10) × 방향(3) × 청산(11, 불타기 포함) ≈ 7.7만 개.
모든 조합의 '날짜별 R'(비용 0.08%)을 한 번에 계산해 행렬로 저장하고,
**워크포워드**로 정직하게 평가한다: 매달 1일, 직전 N개월 성적만 보고 조합을 골라 그 달에 쓴다 → 그렇게 쌓인 성적만이 '표본 밖'.
조합 전체 순위(전 기간 1등 등)는 표본 안 숫자라 착시가 크다 — 보고서에 반드시 그렇게 표시한다.

사용
  python3 research/engine/run.py build            # 행렬 계산·저장 (research/_cache/engine_*.npz, 수십 분)
  python3 research/engine/run.py report           # 워크포워드 + 순위 보고서 (research/reports/engine_v1.md)
  python3 research/engine/run.py build --quick    # 3개월만 (코드 점검용)
  python3 research/engine/run.py forward          # 새 날짜 전진 시험 (오늘까지 데이터, reports/engine_v1_forward.md)
"""
import json
import math
import sys
import time
from collections import OrderedDict
from datetime import date
from pathlib import Path

import numpy as np

RES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402
from engine import data as ED  # noqa: E402
from engine import parts as P  # noqa: E402

CACHE = RES / "_cache"
VERSION = "v28"
OOS_START = date(2025, 4, 1)
REP_MIN_N = 30   # v11 사전 등록(queue_i.md): 대표 선택의 학습 창 최소 매매 수 8 → 30
NEW_START = date(2026, 9, 23)


def build(quick=False, live=False):
    t0 = time.time()
    end = date(2025, 1, 31) if quick else (None if live else date(2026, 9, 22))
    days = ED.build(end=end)
    nd = len(days)
    bases = [(e, x, st) for e in P.ENTRIES for x in P.EXECS for st in P.STOPS]
    nE = len(P.EXITS)
    R = np.full((len(bases), 2, nd, nE), np.nan, dtype=np.float32)
    SD = np.full((len(bases), 2, nd), np.nan, dtype=np.float32)
    MS = np.full((len(bases), 2, nd), 9999, dtype=np.int16)
    bidx = {b: k for k, b in enumerate(bases)}
    for di, D in enumerate(days):
        for e in P.ENTRIES:
            sigs = P.ENTRIES[e](D)
            for s, (i5, ref) in sigs.items():
                si = 0 if s > 0 else 1
                for x in P.EXECS:
                    f = P.fill(D, i5, s, x)
                    if f is None:
                        continue
                    j, px = f
                    for st in P.STOPS:
                        sd = P.stop_sd(D, i5, s, px, ref, st)
                        if sd is None:
                            continue
                        res = P.sim(D, j, px, s, sd, i5)
                        if not res:
                            continue
                        k = bidx[(e, x, st)]
                        R[k, si, di, :] = [res[n][0] for n in P.EXITS]
                        SD[k, si, di] = sd
                        MS[k, si, di] = int(D.b5["m"][i5])
        if di % 50 == 0:
            print(f"  {di}/{nd}일 · {time.time() - t0:.0f}s", flush=True)
    filt = np.array([[bool(P.FILTERS[f](D)) for D in days] for f in P.FILTERS])
    sma = np.array([D.ctx["sma50_up"] for D in days])
    dates = np.array([D.d.toordinal() for D in days])
    CACHE.mkdir(exist_ok=True)
    out = CACHE / f"engine_{VERSION}{'_quick' if quick else ''}{'_live' if live else ''}.npz"
    np.savez_compressed(out, R=R, SD=SD, MS=MS, filt=filt, sma=sma, dates=dates,
                        bases=np.array(["|".join(b) for b in bases]), exits=np.array(P.EXITS),
                        filters=np.array(list(P.FILTERS)), dirs=np.array(list(P.DIRS)))
    print(f"저장 {out} · {time.time() - t0:.0f}s")


class _SDView:
    """SDm[i] / SDm[idx 배열] 을 청산 수로 나눈 행에서 읽는 가벼운 뷰."""
    def __init__(self, small, nEx):
        self.small, self.nEx = small, nEx

    def __getitem__(self, i):
        return self.small[np.asarray(i) // self.nEx] if not isinstance(i, (int, np.integer)) else self.small[i // self.nEx]


def combos(npz):
    """(조합 이름 목록, 날짜별 R 행렬 [조합, 날], sd 행렬)"""
    R, SD, MS = npz["R"], npz["SD"], npz["MS"]
    filt, sma = npz["filt"], npz["sma"]
    # v15: NpzFile 은 키를 부를 때마다 압축을 다시 읽는다 → 이름 배열을 한 번만 꺼냄(report 병목이던 곳)
    bases_l, filters_l, exits_l = [str(x) for x in npz["bases"]], [str(x) for x in npz["filters"]], [str(x) for x in npz["exits"]]
    nb, _, nd, nE = R.shape
    dirs = [str(x) for x in npz["dirs"]]
    allow = {"both": np.ones((2, nd), bool), "long": np.vstack([np.ones(nd, bool), np.zeros(nd, bool)]),
             "regime50": np.vstack([sma, ~sma])}
    nF, nDir, nEx = len(filters_l), len(dirs), len(exits_l)
    total = nb * nF * nDir * nEx
    names = []
    Rm = np.empty((total, nd), np.float32)     # v15: 미리 할당(리스트→np.array 복사로 메모리가 2배 되던 곳)
    SDs = np.empty((total // nEx, nd), np.float32)   # v22: 청산마다 같은 sd 라 조합 ÷ 청산 수 행만 보관(메모리 절약)
    row = 0
    for b in range(nb):
        valid0 = ~np.isnan(R[b, :, :, 0])
        for fi, fname in enumerate(filters_l):
            for dname in dirs:
                ok = valid0 & allow[dname] & filt[fi][None, :]
                m = np.where(ok, MS[b].astype(np.int32), 99999)
                side = np.argmin(m, axis=0)
                has = m.min(axis=0) < 99999
                pick = R[b, side, np.arange(nd), :]           # [nd, nE]
                pick[~has] = np.nan
                sdp = SD[b, side, np.arange(nd)]
                sdp[~has] = np.nan
                Rm[row:row + nEx] = pick.T
                SDs[row // nEx] = sdp
                for ei, ename in enumerate(exits_l):
                    names.append(f"{bases_l[b]}|{fname}|{dname}|{ename}")
                row += nEx
    return names, Rm, _SDView(SDs, nEx)


def month_keys(dates):
    ds = [date.fromordinal(int(x)) for x in dates]
    keys = sorted({(d.year, d.month) for d in ds})
    mi = np.array([keys.index((d.year, d.month)) for d in ds])
    return ds, keys, mi


_SNQ = {}


def _monthly_snq(Rm, mi, nm):
    """조합 × 달 합계·매매 수·제곱합. 행렬당 한 번만 계산(청크, 메모리 절약) — v15: 매 호출마다 전체를 float64 로 복사하던 병목 제거."""
    key = (id(Rm), Rm.shape)
    if key in _SNQ:
        return _SNQ[key]
    C = Rm.shape[0]
    S = np.zeros((C, nm), np.float64)
    N = np.zeros((C, nm), np.int32)
    Q = np.zeros((C, nm), np.float64)
    step = 100000
    for a in range(0, C, step):
        X = np.nan_to_num(Rm[a:a + step].astype(np.float64), nan=0.0)
        V = Rm[a:a + step]
        for k in range(nm):
            sel = mi == k
            S[a:a + step, k] = X[:, sel].sum(1)
            N[a:a + step, k] = (~np.isnan(V[:, sel])).sum(1)
            Q[a:a + step, k] = (X[:, sel] ** 2).sum(1)
    _SNQ.clear()
    _SNQ[key] = (S, N, Q)
    return S, N, Q


def walk_forward(Rm, ds, keys, mi, train=6, score="sum", top=1, min_n=8, groups=None, excl=None):
    """매달: 직전 train 개월 점수 1등(또는 상위 top 개 평균) 조합을 그 달에 사용. 반환 (OOS 날짜별 R, 선택 기록)"""
    nm = len(keys)
    S, N, Q = _monthly_snq(Rm, mi, nm)
    oos = np.full(len(ds), np.nan)
    picks = []
    start_k = next(k for k, ym in enumerate(keys) if date(*ym, 1) >= OOS_START)
    for k in range(start_k, nm):
        a = max(0, k - train)
        s, n, q = S[:, a:k].sum(1), N[:, a:k].sum(1), Q[:, a:k].sum(1)
        if score == "sum":
            sc = s.copy()
        else:  # lcb: 평균 − 표준오차
            mu = np.where(n > 0, s / np.maximum(n, 1), 0)
            var = np.where(n > 1, (q - n * mu ** 2) / np.maximum(n - 1, 1), 1e9)
            sc = mu - np.sqrt(np.clip(var, 0, None) / np.maximum(n, 1))
        sc[n < min_n] = -np.inf
        if excl is not None:
            sc[excl] = -np.inf
        best = np.argsort(-sc)[:top]
        if groups is not None:   # 다양성: 같은 진입은 하나만(점수 순)
            best, seen = [], set()
            for b in np.argsort(-sc)[:5000]:
                if not np.isfinite(sc[b]):
                    break
                if groups[b] not in seen:
                    seen.add(groups[b])
                    best.append(b)
                if len(best) == top:
                    break
            if not best:
                best = np.argsort(-sc)[:1]
        sel = mi == k
        with np.errstate(all='ignore'):
            import warnings
            warnings.simplefilter('ignore')
            oos[sel] = np.nanmean(Rm[best][:, sel], axis=0) if top > 1 else Rm[best[0], sel]
        picks.append((keys[k], [int(b) for b in best]))
    return oos, picks


def stats(r):
    r = r[~np.isnan(r)]
    if len(r) == 0:
        return dict(n=0)
    cum = np.cumsum(r)
    dd = float((cum - np.maximum.accumulate(np.concatenate([[0], cum]))[1:]).min())
    t = float(r.mean() / (r.std(ddof=1) / math.sqrt(len(r)))) if len(r) > 2 and r.std() > 0 else float("nan")
    return dict(n=int(len(r)), sum=float(r.sum()), mean=float(r.mean()), win=float((r > 0).mean()), dd=dd, t=t)


def fmt(s):
    return (f"{s['n']}회 · 합계 {s['sum']:+.1f}R · 평균 {s['mean']:+.3f}R · 승률 {s['win']:.0%} · 낙폭 {s['dd']:+.1f}R · t {s['t']:.2f}"
            if s.get("n") else "0회")


def scorecard(names, Rm, ds_arr, oos_mask, front, back):
    """부품(진입)별 성적표 — 모든 진입을 같은 중립 조합(필터 없음·양방향·손절 BAR2)에 끼워 비교. 이 표에서 골라 쓰지 않는다(고지용).
    열: 시장가+익절3%/120분 · 시장가+마감청산(EOD) · 지정가−0.1%+불타기(PYR_EOD). 새 진입은 ★."""
    pre = ds_arr < OOS_START.toordinal()
    new = set(P.NEW_BY_VERSION.get(VERSION, ()))
    cols = ("MKT|BAR2|all|both|TP3_120", "MKT|BAR2|all|both|EOD", "LIM-0.1%|BAR2|all|both|PYR_EOD")
    idx = {n: i for i, n in enumerate(names)}
    lines = ["## 부품별 성적표 (진입 부품 × 같은 중립 조합, 0.08%)", "",
             "oos = 2025-04~2026-09 · 앞/뒤/전 = 구간별 합계 · ★ = 이번 버전 새 부품. 표에서 좋은 줄을 골라 후보로 쓰지 않는다.", "",
             "| 진입 | 조합 | 전체 매매 | 전체 합계 | 평균 | oos 합계 | 앞 | 뒤 | 2024-10~25-03 |", "|---|---|---|---|---|---|---|---|---|"]
    for e in P.ENTRIES:
        for c in cols:
            nm = f"{e}|{c}"
            if nm not in idx:
                continue
            r = Rm[idx[nm]]
            a = stats(r)
            if not a.get("n"):
                lines.append(f"| {'★' if e in new else ''}{e} | {c.split('|', 1)[1]} | 0 | | | | | | |")
                continue
            lines.append(f"| {'★' if e in new else ''}{e} | {c.split('|', 1)[1]} | {a['n']} | {a['sum']:+.1f}R | {a['mean']:+.3f}R | "
                         f"{stats(r[oos_mask]).get('sum', 0):+.1f}R | {stats(r[front]).get('sum', 0):+.1f}R | "
                         f"{stats(r[back]).get('sum', 0):+.1f}R | {stats(r[pre]).get('sum', 0):+.1f}R |")
    return lines + [""]


_IDX = {}


def idx_by_name(names):
    if _IDX.get("n") is not names:
        _IDX["n"], _IDX["m"] = names, {n: i for i, n in enumerate(names)}
    return _IDX["m"]


def admission(names, Rm, ds_arr):
    """v18 부품 입장 심사: (탈락 진입 집합, 보고서 표 줄). 학습 전용 구간만 쓴다."""
    learn = ds_arr < date(2025, 4, 1).toordinal()
    rej, adm_lines = set(), ["", "### 부품 입장 심사 (중립 MKT|BAR2|all|both|TP3_120, 2024-12~2025-03 학습 구간, 평균 R>0 · 매매 ≥15)", "",
                             "| 부품 | 버전 | 매매 | 평균 R | 합계 | 입장 |", "|---|---|---|---|---|---|"]
    for ver in sorted(P.NEW_BY_VERSION, key=lambda v: int(v[1:])):
        if int(ver[1:]) < 13:
            continue
        for e in P.NEW_BY_VERSION[ver]:
            nm = f"{e}|MKT|BAR2|all|both|TP3_120"
            if nm not in idx_by_name(names):
                continue
            a = stats(Rm[idx_by_name(names)[nm]][learn])
            ok = bool(a.get("n", 0) >= 15 and a["mean"] > 0)
            if not ok:
                rej.add(e)
            adm_lines.append(f"| {e} | {ver} | {a.get('n', 0)} | {a.get('mean', float('nan')):+.3f} | {a.get('sum', 0):+.1f}R | {'입장' if ok else '탈락(풀 제외)'} |")
    return rej, adm_lines


def report(quick=False):
    npz = np.load(CACHE / f"engine_{VERSION}{'_quick' if quick else ''}.npz", allow_pickle=False)
    names, Rm, SDm = combos(npz)
    ds, keys, mi = month_keys(npz["dates"])
    ds_arr = np.array([d.toordinal() for d in ds])
    oos_mask = ds_arr >= OOS_START.toordinal()
    front = oos_mask & (ds_arr < date(2025, 10, 1).toordinal())
    back = ds_arr >= date(2025, 10, 1).toordinal()
    lines = [f"# 탐색 엔진 {VERSION} 보고서", "",
             f"조합 {len(names):,}개 · 날짜 {ds[0]} ~ {ds[-1]} ({len(ds)}일) · 비용 왕복 0.08% · 지정가는 닿아야 체결 · 하루 1회 · 15:55 청산", ""]
    # ② 기준 (엔진 정의: PB2·시장가·봉 손절·필터 없음·양방향·익절3%/120분)
    base_name = "PB2|MKT|BAR2|all|both|TP3_120"
    bi = names.index(base_name)
    lines += ["## 기준선 (엔진 안의 ② 근사)", f"- {base_name}: 전체 {fmt(stats(Rm[bi]))}",
              f"  - oos {fmt(stats(Rm[bi][oos_mask]))} · 앞 {fmt(stats(Rm[bi][front]))} · 뒤 {fmt(stats(Rm[bi][back]))}", ""]
    lines += scorecard(names, Rm, ds_arr, oos_mask, front, back)
    # 워크포워드 (정직한 숫자)
    lines += ["## 워크포워드 — 매달 직전 성적만 보고 고른 조합의 다음 달 성적 (표본 밖)", "",
              "| 학습 창 | 점수 | 고르는 수 | oos 전체 | 앞 2025-04~09 | 뒤 2025-10~ |", "|---|---|---|---|---|---|"]
    wf_best = None
    import os
    fast = bool(os.environ.get("ENGINE_FAST"))   # 18가지 표(고지용, 느림)를 건너뜀 — 대표·보관함·복리는 그대로
    if fast:
        lines.append("| (ENGINE_FAST: 18가지 선택 규칙 표 생략 — 대표 줄만 계산) | | | | | |")
    for train in (3, 12, 6) if fast else (3, 6, 12):
        for score in ("sum", "lcb"):
            for top in (1, 5, 20):
                if fast and not (train == 6 and score == "lcb" and top == 5):
                    continue
                oos, picks = walk_forward(Rm, ds, keys, mi, train, score, top)
                so = stats(oos[oos_mask])
                lines.append(f"| {train}개월 | {score} | {top} | {fmt(so)} | {fmt(stats(oos[front]))} | {fmt(stats(oos[back]))} |")
                if train == 6 and score == "lcb" and top == 5:
                    wf_best = (oos, picks)
    ent = [n.split("|")[0] for n in names]
    od, pd_ = walk_forward(Rm, ds, keys, mi, 6, "lcb", 5, groups=ent)
    lines += ["", f"별도 줄 — 다양성 선택(6개월·lcb·진입 다른 5개): oos {fmt(stats(od[oos_mask]))} · 앞 {fmt(stats(od[front]))} · 뒤 {fmt(stats(od[back]))}"]
    exg = [n.split("|")[-1] for n in names]
    rej, adm_lines = admission(names, Rm, ds_arr)
    lines += adm_lines + [""]
    rej_rows = np.array([n.split("|")[0] in rej for n in names])
    # 2026-10-07: Rm 통째 복사(Rpool) 대신 제외 마스크 — 메모리 부족(OOM) 원인 제거, 결과 동일
    lines += [f"풀에서 빠진 부품 {len(rej)}개: {', '.join(sorted(rej)) or '없음'}", ""]
    rep_all_oos, rep_all_picks = walk_forward(Rm, ds, keys, mi, 6, "lcb", 5, min_n=REP_MIN_N, groups=exg)
    lines += [f"참고(입장 심사 없이 전체 풀, v17 까지 방식): oos {fmt(stats(rep_all_oos[oos_mask]))}"]
    rep_oos, rep_picks = walk_forward(Rm, ds, keys, mi, 6, "lcb", 5, min_n=REP_MIN_N, groups=exg, excl=rej_rows)
    v11_oos, v11_picks = walk_forward(Rm, ds, keys, mi, 6, "lcb", 5, min_n=REP_MIN_N, excl=rej_rows)
    v11_all_oos, _ = walk_forward(Rm, ds, keys, mi, 6, "lcb", 5, min_n=REP_MIN_N)
    lines += [f"참고(입장 심사 없이 v11 규칙): oos {fmt(stats(v11_all_oos[oos_mask]))}"]
    lines += ["", f"**대표(v12 사전 등록: 6개월 · lcb · 최소 매매 {REP_MIN_N} · 서로 다른 청산 5개)**: oos {fmt(stats(rep_oos[oos_mask]))} · 앞 {fmt(stats(rep_oos[front]))} · 뒤 {fmt(stats(rep_oos[back]))}",
              f"참고(v11 대표, 청산 중복 허용): oos {fmt(stats(v11_oos[oos_mask]))}",
              f"참고(v10 까지 대표, 최소 매매 8): oos {fmt(stats(wf_best[0][oos_mask]))}"]
    lines += ["", "선택 규칙 18가지를 다 보여 준다(이것도 고르면 착시). 미리 정한 대표값 = **6개월 · lcb · 최소 매매 30 · 서로 다른 청산 5개** (queue_i.md 사전 등록).", ""]
    if wf_best:
        oos, picks = rep_oos, rep_picks
        lines += [f"### 대표 워크포워드(6개월·lcb·최소 매매 {REP_MIN_N}·청산 다른 5개)가 달마다 고른 조합", ""]
        for ym, best in picks:
            lines.append(f"- {ym[0]}-{ym[1]:02d}: " + " / ".join(names[b] for b in best[:5]))
        lines.append("")
    # 표본 안 순위 (착시 주의)
    # 2026-10-07: 행 묶음(청크)으로 계산 — Rm 전체 임시 복사(메모리 부족 원인) 방지, 결과 동일
    full = np.empty(Rm.shape[0], np.float64)
    cnt = np.empty(Rm.shape[0], np.int64)
    for a0 in range(0, Rm.shape[0], 100000):
        blk = Rm[a0:a0 + 100000]
        full[a0:a0 + 100000] = np.nansum(blk, 1, dtype=np.float64)
        cnt[a0:a0 + 100000] = (~np.isnan(blk)).sum(1)
    ok = cnt >= 100
    order = [i for i in np.argsort(-np.where(ok, full, -1e9))[:30]]
    lines += ["## 표본 안 상위 30 (전 기간 합계, 매매 ≥ 100) — 5만 개 중 1등이라 대부분 운. 참고만", "",
              "| 조합 (진입|체결|손절|필터|방향|청산) | 전체 | 2024-10~25-03 | 앞 | 뒤 |", "|---|---|---|---|---|"]
    pre = ds_arr < OOS_START.toordinal()
    for i in order:
        lines.append(f"| {names[i]} | {fmt(stats(Rm[i]))} | {stats(Rm[i][pre]).get('sum', 0):+.1f}R | "
                     f"{stats(Rm[i][front]).get('sum', 0):+.1f}R | {stats(Rm[i][back]).get('sum', 0):+.1f}R |")
    # 부품별 평균 (어떤 부품이 일관되게 좋은가)
    lines += ["", "## 부품별 평균 기여 (그 부품을 가진 모든 조합의 매매당 평균 R, 전 기간)", ""]
    acc = [OrderedDict() for _ in range(6)]   # 2026-10-07: 이름 쪼갠 목록·색인 목록을 만들지 않고 한 번 훑으며 합산(메모리)
    for i, n in enumerate(names):
        for pos, g in enumerate(n.split("|")):
            a = acc[pos].get(g)
            if a is None:
                a = acc[pos][g] = [0.0, 0]
            a[0] += full[i]
            a[1] += int(cnt[i])
    for pos, title in enumerate(("진입", "체결", "손절", "날 필터", "방향", "청산")):
        row = []
        for g, (tot, nn) in acc[pos].items():
            row.append((tot / max(nn, 1), g))
        row.sort(reverse=True)
        lines.append(f"- **{title}**: " + " · ".join(f"{g} {v:+.3f}" for v, g in row))
    from engine import extras as EX
    lines += [""] + EX.build_extras(names, Rm, SDm, ds, ds_arr, keys, mi, oos_mask, rep_oos, rep_picks, v11_oos, v11_picks,
                                    walk_forward, exg, REP_MIN_N, VERSION)
    out = RES / "reports" / f"engine_{VERSION}{'_quick' if quick else ''}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:40]))
    print(f"... 저장 {out}")


def forward():
    """새 날짜(2026-09-23~) 전진 시험: 오늘까지 데이터로 다시 계산하고, 미리 정한 대표 선택 규칙
    (6개월 · lcb · 5개)이 매달 고른 조합의 새 날짜 성적을 ② 와 나란히 적는다. 이 숫자로 엔진을 고치지 않는다."""
    build(live=True)
    npz = np.load(CACHE / f"engine_{VERSION}_live.npz", allow_pickle=False)
    names, Rm, _ = combos(npz)
    ds, keys, mi = month_keys(npz["dates"])
    ds_arr = np.array([d.toordinal() for d in ds])
    new = ds_arr >= NEW_START.toordinal()
    rej, _ = admission(names, Rm, ds_arr)
    rej_rows = np.array([n.split("|")[0] in rej for n in names])   # v18: 입장 심사 통과 풀만 (2026-10-07: 복사 대신 제외 마스크)
    oos, picks = walk_forward(Rm, ds, keys, mi, 6, "lcb", 5, min_n=REP_MIN_N, groups=[n.split("|")[-1] for n in names], excl=rej_rows)
    bi = names.index("PB2|MKT|BAR2|all|both|TP3_120")
    lines = [f"# 탐색 엔진 {VERSION} 전진 시험 (새 날짜 {NEW_START}~, {int(new.sum())}거래일)", "",
             f"- 엔진 대표(6개월·lcb·5개): {fmt(stats(oos[new]))}",
             f"- ② (엔진 기준선, 0.08%): {fmt(stats(Rm[bi][new]))}", "", "## 날짜별", "",
             "| 날짜 | 엔진 R | ② R |", "|---|---|---|"]
    for i in np.where(new)[0]:
        lines.append(f"| {ds[i]} | {'' if np.isnan(oos[i]) else f'{oos[i]:+.2f}'} | "
                     f"{'' if np.isnan(Rm[bi][i]) else f'{Rm[bi][i]:+.2f}'} |")
    lines += ["", "## 이번 달·지난달 엔진이 쓰는 조합", ""]
    for ym, best in picks[-2:]:
        lines.append(f"- {ym[0]}-{ym[1]:02d}: " + " / ".join(names[b] for b in best))
    out = RES / "reports" / f"engine_{VERSION}_forward.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    quick = "--quick" in sys.argv
    if cmd == "build":
        build(quick)
    elif cmd == "forward":
        forward()
    else:
        report(quick)
