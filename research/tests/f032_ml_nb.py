# -*- coding: utf-8 -*-
"""
f032_ml_nb — f017 과 같은 행·특징·라벨을 나이브 베이즈(특징별 5분위 구간)로 학습, 로그 오즈 상위 5% 봉에서 진입

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-ML-NB
  행·특징 10개·라벨: f017_ml_logit.build_rows() 와 같다(그 파일을 그대로 불러 씀).
  학습기: 특징마다 학습 행에서 5분위 경계(4개)로 5개 구간으로 나누고, 구간별 P(라벨=1)·P(라벨=0) 를 라플라스 평활(+1)로 구해
    점수 = log(P(1)/P(0)) + Σ_j [log P(구간_j | 1) − log P(구간_j | 0)]. 롱·숏 모델 따로.
  학습 창 [m−6개월, m), 200행 미만이면 쉼. 진입 문턱 = 학습 행 점수의 95 분위수. 진입·청산·하루 횟수는 f017 과 같다(손절 1.5%·익절 1.5%·60분·하루 2회·포지션 하나).
  왜 통할 것 같은가: 비모수적이고 과적합이 작아(파라미터 수 적음) 표본 5천 행에서 안정적이다.
  왜 안 통할 것 같은가: 특징들이 서로 상관(시가 대비·전일 대비·VWAP 거리)이라 독립 가정이 틀리고, f017·f029 가 무신호였다.
  사후 착시 위험: 낮음 (f017 의 학습기만 바꾼 같은 아이디어 — 독립 증거 아님).

트랙 F. 실행
  sh research/py.sh research/tests/f032_ml_nb.py --smoke
  python3 research/harness.py lock research/tests/f032_ml_nb.py "설명"
  sh research/py.sh research/tests/f032_ml_nb.py
"""
import math
import sys
from bisect import bisect_right
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-ML-NB"
NB_BINS, Q = 5, 0.95
TRAIN_MONTHS, MIN_ROWS, MAX_DAY = 6, 200, 2
SD = TP = 0.015
HOLD = 60
OOS_A, OOS_B = H.PERIODS["oos"]


class NB:
    def fit(self, X, y01):
        n, k = len(X), len(X[0])
        self.cuts = []
        for j in range(k):
            col = sorted(r[j] for r in X)
            self.cuts.append([col[q * n // NB_BINS] for q in range(1, NB_BINS)])
        n1 = sum(y01)
        n0 = n - n1
        self.prior = math.log((n1 + 1) / (n0 + 1))
        c1 = [[1.0] * NB_BINS for _ in range(k)]
        c0 = [[1.0] * NB_BINS for _ in range(k)]
        for r, y in zip(X, y01):
            for j in range(k):
                (c1 if y else c0)[j][bisect_right(self.cuts[j], r[j])] += 1
        self.llr = [[math.log(c1[j][b] / (n1 + NB_BINS)) - math.log(c0[j][b] / (n0 + NB_BINS)) for b in range(NB_BINS)] for j in range(k)]
        return self

    def score(self, x):
        return self.prior + sum(self.llr[j][bisect_right(self.cuts[j], x[j])] for j in range(len(x)))


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    rows = WF.load_module("f017_ml_logit").build_rows()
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
        X = [r[1] for r in train]
        mods, thr = {}, {}
        for side, idx in ((1, 2), (-1, 3)):
            y = [r[idx] for r in train]
            if len(set(y)) < 2:
                continue
            mdl = NB().fit(X, y)
            ps = sorted(mdl.score(x) for x in X)
            mods[side], thr[side] = mdl, ps[int(Q * len(ps))]
        if smoke:
            print("  ", ym, len(train), {s: round(v, 3) for s, v in thr.items()})
        by_d = {}
        for r in rows:
            if WF.month_key(r[0]) == ym and OOS_A <= r[0] <= end:
                by_d.setdefault(r[0], []).append(r)
        for d, rs in by_d.items():
            n_today, busy = 0, None
            for r in sorted(rs, key=lambda r: r[4]):
                if n_today >= MAX_DAY:
                    break
                if busy is not None and T.t_utc(d, r[4]) < busy:
                    continue
                best = None
                for side, mdl in mods.items():
                    ex = mdl.score(r[1]) - thr[side]
                    if ex > 0 and (best is None or ex > best[0]):
                        best = (ex, side)
                if best is None:
                    continue
                t = T.trade(by[d], d, r[4], best[1], sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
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
