# -*- coding: utf-8 -*-
"""engine/extras.py — 보고서 부록: 부품별 성적표(새 부품) · 복리 계좌 시뮬레이션 · 보관함 성적표 (2026-10-06 사용자 결정)"""
from datetime import date

import numpy as np

import lib_h
from engine import library as LIB
from engine import parts as P

OOS = date(2025, 4, 1)


def _trades(r, sd, ds):
    out = []
    for i, d in enumerate(ds):
        if d >= OOS and not np.isnan(r[i]):
            s = sd[i] if not np.isnan(sd[i]) else 0.02
            out.append(dict(date=d, R=float(r[i]), sd=float(s), t_in=""))
    return out


def pick_sd(SDm, picks, mi, keys, n):
    sd = np.full(n, np.nan)
    for ym, best in picks:
        sel = mi == keys.index(ym)
        with np.errstate(all="ignore"):
            sd[sel] = np.nanmean(SDm[best][:, sel], axis=0)
    return sd


def accounts(rows):
    """rows: [(이름, trades)]"""
    lines = ["| 규칙 | 1회 위험 2% 최종 | 낙폭 | 1억 도달 | 계좌 3배 최종 | 낙폭 | 1억 도달 |", "|---|---|---|---|---|---|---|"]
    for name, tr in rows:
        a, b = lib_h.sim_account(tr, risk=0.02), lib_h.sim_fixed_lev(tr, 3.0)
        lines.append(f"| {name} | {a['final'] / 1e4:,.0f}만 | {a['max_dd']:.0%} | {a['reached_goal_on'] or '-'} | "
                     f"{b['final'] / 1e4:,.0f}만 | {b['max_dd']:.0%} | {b['reached_goal_on'] or '-'} |")
    return lines


def part_card(names, Rm, ds, keys, mi, oos_mask, rep_oos, rep_picks, wf, groups_exit, min_n, version):
    """새 부품별: (그 부품을 쓴 모든 조합의 매매당 평균 R, 대표 선택에 뽑힌 달 수, 그 부품만 뺐을 때 대표 oos 합계)"""
    new = P.NEW_BY_VERSION.get(version, ())
    ent = np.array([n.split("|")[0] for n in names])
    cnt = np.concatenate([(~np.isnan(Rm[a0:a0 + 100000])).sum(1) for a0 in range(0, Rm.shape[0], 100000)])   # 2026-10-07: 청크(메모리)
    base = np.nansum(rep_oos[oos_mask])
    lines = [f"| 새 부품 | 조합 수 | 매매당 평균 R | 대표에 뽑힌 달 수 | 그 부품만 뺀 대표 oos 합계 (기준 {base:+.1f}R) |", "|---|---|---|---|---|"]
    for e in new:
        m = ent == e
        tot, nn = np.nansum(Rm[m], dtype=np.float64), cnt[m].sum()
        months = sum(1 for _, best in rep_picks if any(ent[b] == e for b in best))
        r, _ = wf(Rm, ds, keys, mi, 6, "lcb", 5, min_n=min_n, groups=groups_exit, excl=m)
        lines.append(f"| {e} | {int(m.sum()):,} | {tot / max(nn, 1):+.3f}R | {months}/{len(rep_picks)} | {np.nansum(r[oos_mask]):+.1f}R |")
    return lines


def build_extras(names, Rm, SDm, ds, ds_arr, keys, mi, oos_mask, rep_oos, rep_picks, v11_oos, v11_picks, wf, groups_exit, min_n, version):
    L = ["## 부품별 성적표 (이번 버전 새 부품 — 평균 R · 대표 선택 · 빼기 실험)", ""]
    L += part_card(names, Rm, ds, keys, mi, oos_mask, rep_oos, rep_picks, wf, groups_exit, min_n, version)
    idx = {n: i for i, n in enumerate(names)}
    bi = idx["PB2|MKT|BAR2|all|both|TP3_120"]
    L += ["", "## 복리 계좌 시뮬레이션 (1,500만 시작 · oos 2025-04-01~ · 같은 크기 R · 비용 포함)", ""]
    n = len(ds)
    rows = [("② (엔진 기준선)", _trades(Rm[bi], SDm[bi], ds)),
            (f"{version} 대표(청산 다른 5개)", _trades(rep_oos, pick_sd(SDm, rep_picks, mi, keys, n), ds)),
            ("v11 규칙(최소 30)", _trades(v11_oos, pick_sd(SDm, v11_picks, mi, keys, n), ds))]
    L += accounts(rows)
    L += ["", "## 보관함 성적표 (library.md — 재계산 가능한 항목만)", ""]
    ser = LIB.library_series(names, Rm, ds, keys, mi, wf, groups_exit, min_n)
    tl, best3 = LIB.table(ser, ds_arr)
    L += tl
    L += ["", f"**최근 3개월 1등(★ 제외): {best3[0]} ({best3[1]:+.1f}R)** — 고지용, 사용자가 '이번 기간엔 이걸 써 볼까' 판단. "
          "h121·h113·h118·h101(tests/ 고정 규칙)·AVWAP_PDL_2SD·SEARCH_REP(search.py)는 별도 도구라 이 표에서 제외, 해당 보고서 참조."]
    return L
