# -*- coding: utf-8 -*-
"""
f018_ml_rulevote — 트랙 E 규칙들이 '그 시각까지 몇 개, 어느 방향으로 신호를 냈나' 로 이 매매의 승패를 학습, 확률 상위 20% 매매만 실행

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-ML-RULEVOTE
  행: 트랙 E 규칙 114개(tests/e*.py, f_common.load_pool 에서 d001·h012 제외)의 매매 하나하나.
  특징: 규칙 r 마다 하나(114개) — 이 매매의 진입 시각(t_in)까지 '그날' 규칙 r 이 낸 가장 최근 매매의 방향 × 이 매매의 방향
        (같은 방향 +1 · 반대 −1 · 아직 신호 없음 0). 이 매매 자신도 포함(자기 규칙 = +1).
  라벨: 이 매매의 R(비용 뒤) > 0 이면 1. (결과는 라벨에만, 특징에는 진입 시각 이후 정보 없음.)
  모델: 이 파일 안의 희소 로지스틱 회귀(표준 라이브러리, 경사하강, L2=1, lr=0.5, 100 에폭, 특징 114 + 절편).
  학습: 달 m 의 oos 판단은 [m−6개월, m) 의 모든 E 매매 행으로 학습(행 < 300 이면 그 달 쉼). 임계값 = 학습 행 예측 확률의 80 분위수.
  실행: 그 달 E 매매 중 확률 ≥ 임계값인 것만 모아 H.combine 으로 한 계좌(먼저 진입 우선, 같은 시각이면 확률 큰 쪽 — 확률 내림차순으로 목록을 이어붙인 것이 아니라 t_in 순서가 우선).
  왜 통할 것 같은가: 여러 독립 규칙이 같은 방향·같은 시각에 모이면(합의) 확률이 높다는 앙상블 직관을 모델이 가중해 준다.
  왜 안 통할 것 같은가: 규칙들이 같은 지표(가격·거래량)를 비슷하게 읽어 서로 독립이 아니고, 승률 라벨은 R 크기를 무시한다. 학습 표본이 월 수천 행이라도 114차원이면 과적합.
  사후 착시 위험: 낮음 (특징·라벨·임계값 고정). 단 후보 E 규칙들은 2025-10~ 을 보고 만든 것이라 그 구간 신호가 낙관적일 수 있음.

트랙 F. 실행
  sh research/py.sh research/tests/f018_ml_rulevote.py --smoke
  python3 research/harness.py lock research/tests/f018_ml_rulevote.py "설명"
  sh research/py.sh research/tests/f018_ml_rulevote.py
"""
import math
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-ML-RULEVOTE"
TRAIN_MONTHS, MIN_ROWS, QUANT = 6, 300, 0.80
L2, LR, EPOCHS = 1.0, 0.5, 100
OOS_A, OOS_B = H.PERIODS["oos"]


class SparseLogReg:
    def __init__(self, k):
        self.k, self.w, self.b = k, [0.0] * k, 0.0

    def p(self, x):
        s = self.b + sum(self.w[j] * v for j, v in x.items())
        return 1 / (1 + math.exp(-max(-30, min(30, s))))

    def fit(self, X, y):
        n = len(X)
        for _ in range(EPOCHS):
            gw, gb = [0.0] * self.k, 0.0
            for x, t in zip(X, y):
                e = self.p(x) - t
                gb += e
                for j, v in x.items():
                    gw[j] += e * v
            self.b -= LR * gb / n
            for j in range(self.k):
                self.w[j] -= LR * (gw[j] / n + L2 * self.w[j] / n)
        return self


def build_rows(pool):
    names = sorted(n for n in pool if n.startswith("e"))
    idx = {n: j for j, n in enumerate(names)}
    per_day = defaultdict(list)            # date -> [(t_in, rule_idx, side, trade)]
    for n in names:
        for t in pool[n]:
            per_day[t["date"]].append((t["t_in"], idx[n], t["side"], t))
    rows = []                              # (date, {j: v}, label, trade, t_in)
    for d, lst in per_day.items():
        lst.sort(key=lambda x: (x[0], x[1]))
        for t_in, j0, side, t in lst:
            last = {}
            for t2, j, s2, _ in lst:
                if t2 <= t_in:
                    last[j] = s2
            x = {j: float(s2 * side) for j, s2 in last.items()}
            rows.append((d, x, 1 if t["R"] > 0 else 0, t, t_in))
    return rows, len(names)


def oos_trades(smoke=False):
    pool = FC.load_pool()
    rows, k = build_rows(pool)
    by, days = WF.all_period_days()
    end = date(2025, 4, 30) if smoke else OOS_B
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        tr0 = date(*WF.add_months(ym, -TRAIN_MONTHS), 1)
        train = [r for r in rows if tr0 <= r[0] < m0]
        if len(train) < MIN_ROWS or len({r[2] for r in train}) < 2:
            continue
        mdl = SparseLogReg(k).fit([r[1] for r in train], [r[2] for r in train])
        ps = sorted(mdl.p(r[1]) for r in train)
        thr = ps[int(QUANT * len(ps))]
        sel = [r[3] for r in rows if WF.month_key(r[0]) == ym and OOS_A <= r[0] <= end and mdl.p(r[1]) >= thr]
        if smoke:
            print("  ", ym, len(train), round(thr, 3), len(sel))
        out += H.combine(sel) if sel else []
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
