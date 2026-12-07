# -*- coding: utf-8 -*-
"""
loss_lab.py — 진 매매·연패의 공통점, 그리고 '미리 배워서' 가짜 신호를 거르는 법 (2026-10-08 사용자 요청)

입력: dd/loss_trades.csv (mega_dump.py 가 만든 매매별 진입 시점 특징) + dd/mega_lab_days.csv (그날 이슈)
정책: 세 규칙(② · 칼만 · 아룬) 중 그날 첫 신호 하나 · 기본 청산.

핵심 원칙 (사후 맞추기 방지)
  1) 모든 특징은 진입 '직전'까지 알 수 있는 값만 쓴다.
  2) 거르는 규칙은 매달 1일, 그 전 매매로만 배운다(워크포워드). 그 달 결과는 배울 때 보지 않은 결과.
  3) '앞 절반에서도 나쁘고 뒤 절반에서도 나쁜' 조건만 믿는다(안정성).
"""
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

RES = Path(__file__).resolve().parents[1]
OOS_A, OOS_B, FRONT_B = date(2025, 4, 1), date(2026, 9, 22), date(2025, 10, 1)

NAMES = {
    "stop_pct": "손절 폭(진입가~손절가 %)", "vwap_dist": "VWAP에서 신호 방향으로 떨어진 정도", "from_open": "시가 대비 이미 간 정도(신호 방향)",
    "range_so_far": "진입 전 그날 변동폭", "pos_in_range": "그날 범위 안 위치(1=신호 방향 끝)", "mom15": "직전 15분 추세(신호 방향)",
    "mom30": "직전 30분 추세(신호 방향)", "mom60": "직전 60분 추세(신호 방향)", "vol_ratio": "직전 15분 거래량 ÷ 그날 평균",
    "atr5_pct": "5분봉 ATR(%)", "m": "진입 시각(정규장 시작 후 분)", "gap_al": "갭(신호 방향)", "prev_al": "전날 등락(신호 방향)",
    "ret5_al": "5일 수익률(신호 방향)", "nq_al": "나스닥선물(신호 방향)", "first30": "첫 30분 범위", "VIX": "VIX",
    "VIX변화": "VIX 변화", "금리변화": "금리 변화", "유가변화": "유가 변화", "달러변화": "달러 변화",
    "prev_R": "직전 매매 결과(R)", "streak": "직전까지 연패 수", "last5": "직전 5매매 합계 R",
}


def load():
    t = pd.read_csv(RES / "dd" / "loss_trades.csv", encoding="utf-8-sig", parse_dates=["d"])
    dd = pd.read_csv(RES / "dd" / "mega_lab_days.csv", encoding="utf-8-sig", parse_dates=["d"])
    t = t.merge(dd, on="d", how="left").sort_values(["d"]).reset_index(drop=True)
    t["d"] = t["d"].dt.date
    s = t["side"]
    t["gap_al"] = s * t["갭"]
    t["prev_al"] = s * t["전날"]
    t["ret5_al"] = s * t["ret5"]
    t["nq_al"] = s * t["나스닥선물"]
    t["first30"] = t["첫30분범위"]
    t["win"] = (t["R"] > 0).astype(int)
    # 직전 매매 상태 (진입 전 이미 아는 것)
    t["prev_R"] = t["R"].shift(1)
    st, run = [], 0
    for r in t["R"]:
        st.append(run)
        run = run + 1 if r <= 0 else 0
    t["streak"] = st
    t["last5"] = t["R"].shift(1).rolling(5, min_periods=1).sum()
    t["month"] = [(d.year, d.month) for d in t["d"]]
    return t


FEATS = ["stop_pct", "vwap_dist", "from_open", "range_so_far", "pos_in_range", "mom15", "mom30", "mom60", "vol_ratio",
         "atr5_pct", "m", "gap_al", "prev_al", "ret5_al", "nq_al", "first30", "VIX", "VIX변화", "금리변화", "유가변화", "달러변화",
         "prev_R", "streak", "last5"]


def acct(R_or_ret, lev, start, use_ret=True):
    eq = pk = float(start)
    mdd = 0.0
    for r in R_or_ret:
        eq *= max(1 + lev * r, 0.0)
        pk = max(pk, eq)
        mdd = min(mdd, eq / pk - 1)
    return eq, mdd


def line(name, df):
    o = df[(df.d >= OOS_A) & (df.d <= OOS_B)]
    if len(o) == 0:
        return f"| {name} | 0 | | | | | | |"
    cum = o.R.cumsum().values
    dd = float((cum - np.maximum.accumulate(np.r_[0, cum])[1:]).min())
    f = o[o.d < FRONT_B].R.sum()
    b = o[o.d >= FRONT_B].R.sum()
    e3, m3 = acct(o.ret.values, 3, 15e6)
    e4, m4 = acct(o.ret.values, 4, 22e6)
    return (f"| {name} | {len(o)} | {(o.R > 0).mean():.0%} | {o.R.sum():+.1f}R | {o.R.mean():+.3f} | {dd:+.1f}R | {f:+.1f} / {b:+.1f} | "
            f"{e3 / 1e4:,.0f}만({m3:+.0%}) | {e4 / 1e4:,.0f}만({m4:+.0%}) |")


HEAD = ["| 방식 | 매매 | 승률 | 합계 | 평균 | 낙폭 | 앞 / 뒤 | 1,500만·3배 | 2,200만·4배 |", "|---|---|---|---|---|---|---|---|---|"]


def lcb(x):
    x = np.asarray(x, float)
    if len(x) < 2:
        return -1e9
    return float(x.mean() - x.std(ddof=1) / math.sqrt(len(x)))


def main():
    t = load()
    L = ["# loss_lab — 진 매매·연패의 공통점과 '미리 배워서' 거르기", "",
         "정책: 세 규칙(② · 칼만 · 아룬) 중 그날 첫 신호 하나 · 기본 청산. 특징은 모두 **진입 직전까지 알 수 있는 값**.",
         f"전체 매매 {len(t)}건(2024-12 ~ 2026-09, 판정 oos 2025-04-01 ~ 2026-09-22).", ""]

    # ── 1. 연패 해부 ──
    t["loss"] = t.R <= 0
    grp, gid, prev = [], 0, False
    for x in t.loss:
        if x and not prev:
            gid += 1
        grp.append(gid if x else 0)
        prev = x
    t["lgrp"] = grp
    sizes = t[t.lgrp > 0].groupby("lgrp").size()
    big = sizes[sizes >= 3].index
    L += ["## 1. 연패 해부", "",
          f"연패 길이 분포: " + " · ".join(f"{k}연패 {v}번" for k, v in sizes.value_counts().sort_index().items()), ""]
    L += ["3연패 이상 구간:", "", "| 시작 | 끝 | 길이 | 합계 | 규칙 | 방향(롱/숏) |", "|---|---|---|---|---|---|"]
    for g in big:
        x = t[t.lgrp == g]
        L.append(f"| {x.d.iloc[0]} | {x.d.iloc[-1]} | {len(x)} | {x.R.sum():+.1f}R | {'·'.join(x.rule)} | "
                 f"{(x.side > 0).sum()}/{(x.side < 0).sum()} |")
    inb = t.lgrp.isin(big)
    L += ["", "3연패 이상 구간 안의 매매 vs 나머지 — 특징 중앙값 (차이가 큰 순)", "",
          "| 특징 | 연패 구간 | 나머지 | 차이(표준화) |", "|---|---|---|---|"]
    rows = []
    for f in FEATS:
        a, b = t.loc[inb, f].dropna(), t.loc[~inb, f].dropna()
        if len(a) < 5:
            continue
        sd = t[f].std()
        rows.append((abs(a.median() - b.median()) / sd if sd else 0, f, a.median(), b.median(), (a.median() - b.median()) / sd if sd else 0))
    for _, f, am, bm, z in sorted(rows, reverse=True)[:10]:
        L.append(f"| {NAMES.get(f, f)} | {am:.4g} | {bm:.4g} | {z:+.2f} |")
    L.append("")
    # 연패 뒤 다음 매매
    L += ["직전 연패 수에 따른 다음 매매 성적", "", "| 직전 연패 | 매매 | 승률 | 평균 R |", "|---|---|---|---|"]
    for k, x in t.groupby(t.streak.clip(upper=4)):
        L.append(f"| {k}{'+' if k == 4 else ''} | {len(x)} | {(x.R > 0).mean():.0%} | {x.R.mean():+.3f} |")
    L.append("")

    # ── 2. 특징별 3등분 — 앞 절반 · 뒤 절반에서 같은 쪽이 나쁜가 ──
    L += ["## 2. 어떤 상황에서 지는가 — 특징별 3등분 (앞 2024-12~2025-09 · 뒤 2025-10~)", "",
          "3등분 경계는 전체 기준. **앞에서도 뒤에서도 같은 칸이 마이너스**면 '안정' 표시 — 이것만 믿을 만하다.", "",
          "| 특징 | 칸 | 매매 | 승률 | 평균 R | 앞 평균 | 뒤 평균 | 안정 |", "|---|---|---|---|---|---|---|---|"]
    stable = []
    for f in FEATS:
        x = t[[f, "R", "d"]].dropna()
        if x[f].nunique() < 3:
            continue
        try:
            q = pd.qcut(x[f], 3, labels=["하", "중", "상"], duplicates="drop")
        except ValueError:
            continue
        for lab in q.cat.categories:
            y = x[q == lab]
            fa, ba = y[y.d < FRONT_B].R.mean(), y[y.d >= FRONT_B].R.mean()
            ok = (fa < 0) and (ba < 0)
            if ok:
                stable.append((f, lab, len(y), y.R.mean()))
            if ok or y.R.mean() < -0.05:
                lo, hi = y[f].min(), y[f].max()
                L.append(f"| {NAMES.get(f, f)} | {lab} ({lo:.3g}~{hi:.3g}) | {len(y)} | {(y.R > 0).mean():.0%} | {y.R.mean():+.3f} | "
                         f"{fa:+.3f} | {ba:+.3f} | {'**안정**' if ok else ''} |")
    L.append("")

    # 규칙별로도
    L += ["규칙별 '안정' 나쁜 칸 (규칙마다 약점이 다름)", ""]
    for rule in ("②", "칼만", "아룬"):
        tr = t[t.rule == rule]
        hits = []
        for f in FEATS:
            x = tr[[f, "R", "d"]].dropna()
            if len(x) < 30 or x[f].nunique() < 3:
                continue
            try:
                q = pd.qcut(x[f], 3, labels=["하", "중", "상"], duplicates="drop")
            except ValueError:
                continue
            for lab in q.cat.categories:
                y = x[q == lab]
                fa, ba = y[y.d < FRONT_B].R.mean(), y[y.d >= FRONT_B].R.mean()
                if fa < 0 and ba < 0 and len(y) >= 10:
                    hits.append(f"{NAMES.get(f, f)} {lab}({len(y)}회 {y.R.mean():+.2f})")
        L.append(f"- **{rule}** ({len(tr)}회): " + (" · ".join(hits) if hits else "없음"))
    L.append("")

    # ── 3. 워크포워드로 '미리 배워서' 거르기 ──
    months = sorted({m for m in t.month if date(m[0], m[1], 1) >= OOS_A and date(m[0], m[1], 1) <= OOS_B})
    MIN_TRAIN = 60

    def skip_rules_from(train, need_stable, max_rules):
        """train 매매로만: 3등분 칸 중 '그 칸을 빼면 lcb 가 오르는' 칸들(욕심내지 않게 max_rules 개)"""
        cands = []
        base = lcb(train.R)
        for f in FEATS:
            x = train[[f, "R", "d"]].dropna()
            if x[f].nunique() < 3:
                continue
            try:
                _, edges = pd.qcut(x[f], 3, retbins=True, duplicates="drop")
            except ValueError:
                continue
            for k in range(len(edges) - 1):
                lo, hi = edges[k], edges[k + 1]
                inn = (train[f] >= lo) & (train[f] <= hi) if k == 0 else (train[f] > lo) & (train[f] <= hi)
                y = train[inn]
                if len(y) < 20 or y.R.mean() >= 0:
                    continue
                if need_stable:
                    half = sorted(train.d)[len(train) // 2]
                    if not (y[y.d < half].R.mean() < 0 and y[y.d >= half].R.mean() < 0):
                        continue
                gain = lcb(train[~inn].R) - base
                if gain > 0:
                    cands.append((gain, f, k, lo, hi, len(edges) - 1))
        cands.sort(reverse=True)
        return cands[:max_rules]

    def apply(rules, df):
        keep = pd.Series(True, index=df.index)
        for _, f, k, lo, hi, nb in rules:
            v = df[f]
            # 바깥 칸은 끝까지 열어 둔다 (학습 범위 밖 값도 같은 칸으로)
            lo_ok = (v >= -np.inf) if k == 0 else (v > lo)
            hi_ok = (v <= np.inf) if k == nb - 1 else (v <= hi)
            keep &= ~(lo_ok & hi_ok & v.notna())
        return keep

    variants = [("최근 12개월로 배움 · 1개 · 안정 조건", 12, True, 1), ("최근 12개월 · 2개 · 안정", 12, True, 2),
                ("전체 과거(누적) · 1개 · 안정", 99, True, 1), ("전체 과거 · 2개 · 안정", 99, True, 2),
                ("전체 과거 · 2개 · 안정 조건 없음", 99, False, 2), ("최근 6개월 · 1개 · 안정", 6, True, 1)]
    res, chosen = {}, {}
    for nm, win, need, mx in variants:
        kept_idx, ch = [], []
        for (y, m) in months:
            m0 = date(y, m, 1)
            lo_d = date(y - (1 if win == 12 else 0), m if win == 12 else m, 1) if win in (12,) else None
            tr = t[t.d < m0]
            if win == 12:
                tr = tr[tr.d >= date(y - 1, m, 1)]
            elif win == 6:
                mm = m - 6
                yy = y + (mm - 1) // 12
                mm = (mm - 1) % 12 + 1
                tr = tr[tr.d >= date(yy, mm, 1)]
            cur = t[[(d.year, d.month) == (y, m) for d in t.d]]
            if len(tr) < MIN_TRAIN:
                kept_idx += list(cur.index)
                continue
            rules = skip_rules_from(tr, need, mx)
            ch += [f"{NAMES.get(r[1], r[1])} {['하', '중', '상'][r[2]] if r[5] == 3 else r[2]}" for r in rules]
            kept_idx += list(cur[apply(rules, cur)].index)
        res[nm] = t.loc[kept_idx]
        chosen[nm] = pd.Series(ch).value_counts().head(6) if ch else pd.Series(dtype=int)

    # 로지스틱 회귀(워크포워드, 누적 과거로 학습, 예측 승률 하위 25% 건너뜀)
    def logit_wf(q_skip=0.25):
        kept = []
        X_cols = [f for f in FEATS if f not in ("streak",)]
        for (y, m) in months:
            m0 = date(y, m, 1)
            tr = t[t.d < m0].dropna(subset=X_cols)
            cur = t[[(d.year, d.month) == (y, m) for d in t.d]]
            if len(tr) < MIN_TRAIN:
                kept += list(cur.index)
                continue
            mu, sd = tr[X_cols].mean(), tr[X_cols].std().replace(0, 1)
            X = ((tr[X_cols] - mu) / sd).values
            yv = tr.win.values
            w = np.zeros(X.shape[1])
            b = 0.0
            lam = 1.0   # 강한 규제(과적합 방지)
            for _ in range(400):
                p = 1 / (1 + np.exp(-(X @ w + b)))
                g = X.T @ (p - yv) / len(yv) + lam * w / len(yv)
                w -= 0.5 * g
                b -= 0.5 * float((p - yv).mean())
            ptr = 1 / (1 + np.exp(-(X @ w + b)))
            thr = np.quantile(ptr, q_skip)
            Xc = ((cur[X_cols].fillna(mu) - mu) / sd).values
            pc = 1 / (1 + np.exp(-(Xc @ w + b)))
            kept += list(cur.index[pc > thr])
        return t.loc[kept]

    res["로지스틱(누적 과거 학습, 예측 승률 하위 25% 건너뜀)"] = logit_wf(0.25)
    res["로지스틱(하위 15%)"] = logit_wf(0.15)

    # 고정 규칙(사전 상식) — 학습 없음, 비교용
    res["(상식 규칙, 학습 없음) 직전 2연패면 그날 쉬기"] = t[t.streak < 2]

    L += ["## 3. '미리 배워서' 거르기 — 워크포워드 (정직한 숫자)", "",
          "매달 1일, **그 전 매매만** 보고 '빼면 성적이 좋아지는 상황'을 고른 뒤 그 달에 적용. 그 달 결과는 배울 때 보지 않음.", "",
          *HEAD, line("거르기 없음", t)]
    for nm in res:
        L.append(line(nm, res[nm]))
    L += ["", "자주 골린 '피할 상황' (규칙 기반 방식들)", ""]
    for nm in chosen:
        if len(chosen[nm]):
            L.append(f"- {nm}: " + " · ".join(f"{k} {v}달" for k, v in chosen[nm].items()))
    L.append("")
    out = RES / "reports" / "loss_lab.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print("완료 →", out)


if __name__ == "__main__":
    main()
