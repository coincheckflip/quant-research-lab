# -*- coding: utf-8 -*-
"""
research/lib_wf.py — 트랙 F '스스로 발전하는 방법' 공용 도구 (설정 세션 2026-10-05, 수정 금지)
==============================================================================
핵심 원칙 = 워크포워드: 매달 1일, **그 전 데이터만** 보고 규칙(또는 모델)을 고르고/학습하고, 그 달에 매매한다.
판정은 oos(2025-04-01 ~ 2026-09-22) 동안 이렇게 '그때그때 고른' 매매만으로 한다 → 결과 전체가 표본 밖 성적.
(2024-10 ~ 2025-03 은 첫 학습용. 학습 창을 늘리면 그만큼 앞 데이터를 쓴다.)

1) 규칙 고르기 (walk_forward_select)
   후보 = {이름: 전 기간 매매 목록}. 매달 직전 train_months 개월 성적(score)으로 상위 top_k 를 골라 그 달에 쓴다.
   후보 매매는 각 가설 파일의 run(by_day, days) 를 전 기간(2024-10~)으로 한 번 돌려 얻는다 (load_candidates).
2) 학습 모델 (walk_forward_model)
   행 = (date, features, label, payload). 매달 직전 train_months 개월 행으로 학습 → 그 달 행 예측.
   간단한 로지스틱 회귀(LogReg, 표준 라이브러리만)를 준다. 라벨은 반드시 '진입 시점 이후' 결과, 특징은 '진입 시점 이전' 값만.
"""
import importlib.util
import math
import statistics as st
from collections import OrderedDict
from datetime import date
from pathlib import Path

import harness as H

RES = Path(__file__).resolve().parent
OOS_START = H.PERIODS["oos"][0]
ALL_START = date(2024, 10, 1)


# ── 기간 ───────────────────────────────────────────────
def month_key(d):
    return (d.year, d.month)


def months(days):
    """날짜 목록 → OrderedDict{(y,m): [날짜...]}"""
    out = OrderedDict()
    for d in days:
        out.setdefault(month_key(d), []).append(d)
    return out


def add_months(ym, k):
    y, m = ym
    m += k
    while m <= 0:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return (y, m)


def all_period_days():
    by, ds = H.all_days()
    return by, [d for d in ds if ALL_START <= d <= H.PERIODS["oos"][1]]


# ── 후보 규칙 불러오기 ─────────────────────────────────
def load_module(name):
    p = RES / "tests" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CACHE = RES / "_cache"


def load_candidates(names, verbose=True):
    """가설 파일 이름 목록 → {이름: 전 기간(2024-10~2026-09-22) 매매}. run() 이 없거나 오류면 건너뛴다.
    같은 파일(해시 같음)은 research/_cache 에 저장해 다시 계산하지 않는다(git 에 올리지 않음)."""
    import hashlib
    import pickle
    CACHE.mkdir(exist_ok=True)
    gi = CACHE / ".gitignore"
    if not gi.exists():
        gi.write_text("*\n", encoding="utf-8")
    by, days = all_period_days()
    out = {}
    for n in names:
        try:
            src = RES / "tests" / f"{n}.py"
            key = hashlib.sha256(src.read_bytes() + str(days[-1]).encode()).hexdigest()[:16]
            cp = CACHE / f"{n}_{key}.pkl"
            if cp.exists():
                tr = pickle.loads(cp.read_bytes())
            else:
                m = load_module(n)
                tr = [t for t in m.run(by, days) if "R" in t and "date" in t]
                cp.write_bytes(pickle.dumps(tr))
            out[n] = tr
            if verbose:
                print(f"  후보 {n}: {len(tr)}회 (성적은 판정 때만)")
        except Exception as e:  # noqa: BLE001
            if verbose:
                print(f"  후보 {n}: 건너뜀 ({type(e).__name__}: {e})")
    return out


# ── 점수 ───────────────────────────────────────────────
def score_sum(R):
    return sum(R)


def score_t(R):
    if len(R) < 3 or st.stdev(R) == 0:
        return float("-inf")
    return st.mean(R) / (st.stdev(R) / math.sqrt(len(R)))


def score_mean(R):
    return st.mean(R) if R else float("-inf")


# ── 1) 규칙 고르기 ─────────────────────────────────────
def walk_forward_select(cands, train_months=6, top_k=1, score=score_sum, min_trades=10, min_score=None,
                        start=OOS_START, end=None, log=None):
    """매달 직전 train_months 개월 성적으로 후보를 골라 그 달 매매만 모은다.
    min_score: 점수가 이보다 낮으면 그 달은 쉼(예: 합계 0 이하면 쉼 → min_score=0).
    반환: (oos 매매 목록, 달별 선택 기록)."""
    end = end or H.PERIODS["oos"][1]
    by, days = all_period_days()
    test_months = [k for k in months(days) if (date(k[0], k[1], 1) >= date(start.year, start.month, 1))
                   and date(k[0], k[1], 1) <= end]
    picks, out = [], []
    for ym in test_months:
        m0 = date(ym[0], ym[1], 1)
        tr0 = date(*add_months(ym, -train_months), 1)
        ranked = []
        for name, tr in cands.items():
            R = [t["R"] for t in tr if tr0 <= t["date"] < m0]
            if len(R) < min_trades:
                continue
            ranked.append((score(R), name, len(R), sum(R)))
        ranked.sort(reverse=True)
        chosen = [r for r in ranked[:top_k] if min_score is None or r[0] > min_score]
        picks.append(dict(month=f"{ym[0]}-{ym[1]:02d}", chosen=[(c[1], round(c[0], 3), c[2], round(c[3], 2)) for c in chosen]))
        lists = []
        for c in chosen:
            lists.append([t for t in cands[c[1]] if month_key(t["date"]) == ym and start <= t["date"] <= end])
        if lists:
            out += H.combine(*lists) if len(lists) > 1 else lists[0]
        if log:
            log(picks[-1])
    return out, picks


# ── 2) 학습 모델 ───────────────────────────────────────
class LogReg:
    """표준 라이브러리 로지스틱 회귀 (특징 표준화 + L2 + 경사하강). 작은 표 전용."""

    def __init__(self, l2=1.0, lr=0.1, epochs=200):
        self.l2, self.lr, self.epochs = l2, lr, epochs

    def fit(self, X, y):
        n, k = len(X), len(X[0])
        self.mu = [sum(r[j] for r in X) / n for j in range(k)]
        self.sd = [math.sqrt(sum((r[j] - self.mu[j]) ** 2 for r in X) / n) or 1.0 for j in range(k)]
        Z = [[(r[j] - self.mu[j]) / self.sd[j] for j in range(k)] for r in X]
        w, b = [0.0] * k, 0.0
        for _ in range(self.epochs):
            gw, gb = [0.0] * k, 0.0
            for z, t in zip(Z, y):
                p = 1 / (1 + math.exp(-max(-30, min(30, b + sum(a * c for a, c in zip(w, z))))))
                e = p - t
                gb += e
                for j in range(k):
                    gw[j] += e * z[j]
            b -= self.lr * gb / n
            for j in range(k):
                w[j] -= self.lr * (gw[j] / n + self.l2 * w[j] / n)
        self.w, self.b = w, b
        return self

    def predict(self, x):
        z = [(x[j] - self.mu[j]) / self.sd[j] for j in range(len(x))]
        s = self.b + sum(a * c for a, c in zip(self.w, z))
        return 1 / (1 + math.exp(-max(-30, min(30, s))))


def walk_forward_model(rows, make_model, train_months=6, start=OOS_START, end=None, min_rows=200):
    """rows: [(date, features(list), label(0/1), payload)]. 매달 직전 train_months 개월 행으로 학습해 그 달 행에 확률을 붙인다.
    반환: [(date, prob, payload)] (oos 기간만)."""
    end = end or H.PERIODS["oos"][1]
    by_m = OrderedDict()
    for r in rows:
        by_m.setdefault(month_key(r[0]), []).append(r)
    out = []
    for ym, rs in by_m.items():
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(start.year, start.month, 1) or m0 > end:
            continue
        tr0 = date(*add_months(ym, -train_months), 1)
        train = [r for r in rows if tr0 <= r[0] < m0]
        if len(train) < min_rows or len({r[2] for r in train}) < 2:
            continue
        model = make_model().fit([r[1] for r in train], [r[2] for r in train])
        for r in rs:
            if start <= r[0] <= end:
                out.append((r[0], model.predict(r[1]), r[3]))
    return out
