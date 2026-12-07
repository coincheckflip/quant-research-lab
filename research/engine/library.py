# -*- coding: utf-8 -*-
"""
engine/library.py — 보관함(library.md) 항목을 현재 행렬로 다시 계산해 최근 1·3·6개월·oos·전체로 채점한다 (2026-10-06 사용자 결정).
탈락·검열 기준이 아니라 '이번 기간엔 뭘 써 볼까' 판단용 비교표. 판정(통과)은 ② 기준 그대로.
엔진 행렬로 다시 만들 수 있는 항목만 계산한다(h121 등 tests/ 고정 규칙·AVWAP_PDL_2SD·SEARCH_REP 는 별도 도구라 표에서 제외, 줄 끝에 명시).
"""
import numpy as np

from engine import parts as P

LATE_VERSIONS = ("v9", "v10", "v11", "v12", "v13")


def window_sum(r, ds_arr, end_ord, days):
    m = (ds_arr > end_ord - days) & (ds_arr <= end_ord)
    x = r[m]
    x = x[~np.isnan(x)]
    return len(x), float(x.sum()) if len(x) else 0.0


def library_series(names, Rm, ds, keys, mi, wf, groups_exit, min_n_rep):
    """보관함 항목 → {이름: 날짜별 R 배열}"""
    idx = {n: i for i, n in enumerate(names)}
    out = {}
    out["② (PB2 MKT TP3_120)"] = Rm[idx["PB2|MKT|BAR2|all|both|TP3_120"]]
    neutral = "MKT|BAR2|all|both|TP3_120"
    fam = [Rm[idx[f"{e}|{neutral}"]] for e in ("LIQ_SWEEP", "WEDGE_3PUSH", "TURTLE_SOUP") if f"{e}|{neutral}" in idx]
    if fam:
        out["FADE_FAMILY (LIQ·WEDGE·SOUP 중립 평균)"] = np.nanmean(np.vstack(fam), axis=0)
    r11, _ = wf(Rm, ds, keys, mi, 6, "lcb", 5, min_n=min_n_rep)
    out["SEL_v11 (최소30·청산중복허용)"] = r11
    late = set()
    for v in LATE_VERSIONS:
        late |= set(P.NEW_BY_VERSION.get(v, ()))
    drop = np.array([n.split("|")[0] in late for n in names])
    r8, _ = wf(Rm, ds, keys, mi, 6, "lcb", 5, min_n=8, excl=drop)
    out["SEL_v8 (v8 부품만·최소8)"] = r8
    exg = groups_exit
    r12, _ = wf(Rm, ds, keys, mi, 6, "lcb", 5, min_n=min_n_rep, groups=exg)
    out["SEL_v12 (청산 다른 5개)"] = r12
    for e in P.NEW_BY_VERSION.get("v13", ()) + P.NEW_BY_VERSION.get("v16", ()):
        k = f"{e}|{neutral}"
        if k in idx:
            out[f"★{e} 중립(TP3_120)"] = Rm[idx[k]]
    return out


def table(series, ds_arr):
    end = int(ds_arr.max())
    oos0 = np.datetime64("2025-04-01").astype("datetime64[D]").astype(int) + 719163
    lines = ["| 보관함 항목 | 최근 1개월 | 최근 3개월 | 최근 6개월 | oos(2025-04~) | 전체 |", "|---|---|---|---|---|---|"]
    best3 = (None, -1e9)
    for name, r in series.items():
        cells = []
        for d in (30, 91, 183):
            n, s = window_sum(r, ds_arr, end, d)
            cells.append(f"{n}회 {s:+.1f}R")
            if d == 91 and not name.startswith("★") and s > best3[1]:
                best3 = (name, s)
        mo = ds_arr >= oos0
        x = r[mo]; x = x[~np.isnan(x)]
        y = r[~np.isnan(r)]
        cells.append(f"{len(x)}회 {x.sum():+.1f}R")
        cells.append(f"{len(y)}회 {y.sum():+.1f}R")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return lines, best3
