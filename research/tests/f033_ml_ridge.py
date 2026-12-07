# -*- coding: utf-8 -*-
"""
f033_ml_ridge — 승패(분류) 대신 '다음 60분 수익률' 자체를 릿지 회귀로 예측해, 예측값이 극단(상위·하위 5%)일 때 진입

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-ML-RIDGE
  행·특징 10개: f017_ml_logit.build_rows() 와 같은 행(날짜·특징·진입 분)을 쓰되 라벨 대신 연속 목표 y = (진입 분 시가 e 에서 60분 뒤(또는 15:55) 분봉 종가 / e − 1).
  모델: 릿지 회귀(표준화한 특징, 절편 포함, 고정 λ=50 — 정규방정식 (ZᵀZ+λI)w=Zᵀ(y−ȳ) 를 가우스 소거로 풂).
  학습 창 [m−6개월, m), 200행 미만이면 쉼. 진입: 그 달 봉의 예측 ŷ 가 학습 행 예측의 95 분위수 이상이면 롱, 5 분위수 이하면 숏(먼저 오는 봉; 둘 다면 학습 분포에서 더 극단인 쪽).
  진입·청산·하루 횟수는 f017 과 같다(다음 봉 시가, 손절 1.5%·익절 1.5%·60분, 하루 2회, 포지션 하나).
  왜 통할 것 같은가: 방향과 크기를 한 번에 학습하므로 승패 라벨보다 정보 손실이 적다(가장 단순한 선형 알파 모형).
  왜 안 통할 것 같은가: f017·f029·f032 가 모두 무신호면 특징 자체에 정보가 없다. 선형 회귀의 R² 는 5분봉에서 0.1% 수준.
  사후 착시 위험: 낮음 (같은 특징·다른 목적함수 — 독립 증거 아님).

트랙 F. 실행
  sh research/py.sh research/tests/f033_ml_ridge.py --smoke
  python3 research/harness.py lock research/tests/f033_ml_ridge.py "설명"
  sh research/py.sh research/tests/f033_ml_ridge.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-ML-RIDGE"
LAMBDA, Q = 50.0, 0.95
TRAIN_MONTHS, MIN_ROWS, MAX_DAY = 6, 200, 2
SD = TP = 0.015
HOLD = 60
OOS_A, OOS_B = H.PERIODS["oos"]


class Ridge:
    def fit(self, X, y):
        n, k = len(X), len(X[0])
        self.mu = [sum(r[j] for r in X) / n for j in range(k)]
        self.sd = [(sum((r[j] - self.mu[j]) ** 2 for r in X) / n) ** 0.5 or 1.0 for j in range(k)]
        Z = [[(r[j] - self.mu[j]) / self.sd[j] for j in range(k)] for r in X]
        self.ybar = sum(y) / n
        A = [[sum(z[a] * z[b] for z in Z) + (LAMBDA if a == b else 0.0) for b in range(k)] for a in range(k)]
        bvec = [sum(z[a] * (yy - self.ybar) for z, yy in zip(Z, y)) for a in range(k)]
        M = [A[i] + [bvec[i]] for i in range(k)]
        for i in range(k):
            p = max(range(i, k), key=lambda r: abs(M[r][i]))
            M[i], M[p] = M[p], M[i]
            for r in range(k):
                if r != i:
                    f = M[r][i] / M[i][i]
                    for c in range(i, k + 1):
                        M[r][c] -= f * M[i][c]
        self.w = [M[i][k] / M[i][i] for i in range(k)]
        return self

    def predict(self, x):
        return self.ybar + sum(self.w[j] * (x[j] - self.mu[j]) / self.sd[j] for j in range(len(x)))


def forward_rows():
    by, days = WF.all_period_days()
    base = WF.load_module("f017_ml_logit").build_rows()
    one = {}
    rows = []
    for d, f, _a, _b, m_in in base:
        if d not in one:
            one[d] = T.bars(by[d], d, 1)
        b = one[d]
        j = min(m_in + HOLD - 1, 384, len(b) - 1)
        if m_in >= len(b) or j < m_in:
            continue
        rows.append((d, f, b[j]["c"] / b[m_in]["o"] - 1, m_in))
    return rows


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    rows = forward_rows()
    end = date(2025, 4, 30) if smoke else OOS_B
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        tr0 = date(*WF.add_months(ym, -TRAIN_MONTHS), 1)
        train = [r for r in rows if tr0 <= r[0] < m0]
        if len(train) < MIN_ROWS:
            continue
        mdl = Ridge().fit([r[1] for r in train], [r[2] for r in train])
        ps = sorted(mdl.predict(r[1]) for r in train)
        hi, lo = ps[int(Q * len(ps))], ps[int((1 - Q) * len(ps))]
        if smoke:
            print("  ", ym, len(train), round(lo, 5), round(hi, 5))
        by_d = {}
        for r in rows:
            if WF.month_key(r[0]) == ym and OOS_A <= r[0] <= end:
                by_d.setdefault(r[0], []).append(r)
        for d, rs in by_d.items():
            n_today, busy = 0, None
            for r in sorted(rs, key=lambda r: r[3]):
                if n_today >= MAX_DAY:
                    break
                if busy is not None and T.t_utc(d, r[3]) < busy:
                    continue
                p = mdl.predict(r[1])
                side = 1 if p >= hi else (-1 if p <= lo else 0)
                if not side:
                    continue
                t = T.trade(by[d], d, r[3], side, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
                if t:
                    out.append(t)
                    n_today += 1
                    busy = t["t_out"]
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
