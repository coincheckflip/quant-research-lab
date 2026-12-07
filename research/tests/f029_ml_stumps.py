# -*- coding: utf-8 -*-
"""
f029_ml_stumps — f017 과 같은 행·특징·라벨을 비선형 학습기(AdaBoost 결정 그루터기 40개)로 학습, 점수 상위 5% 봉에서 진입

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-ML-STUMPS
  행·특징 10개·라벨(롱: 60분 안에 +1.5% 가 −1.5% 보다 먼저, 숏은 거울): f017_ml_logit.build_rows() 와 완전히 같다(그 파일을 그대로 불러 씀).
  학습기: 이산 AdaBoost, 약학습기 = 특징 하나·분위수 문턱(10분위 경계 9개)·방향(±) 의 그루터기, 40라운드, 롱·숏 모델 따로.
    점수 = Σ α_t · h_t(x) (h = ±1).  가중 오차가 0.5 이상이면 중단.
  학습 창: 달 m 은 [m−6개월, m) 행(200행 미만이면 쉼). 진입 문턱 = 학습 행 점수의 95 분위수(롱·숏 각각).
  진입·청산·하루 횟수: f017 과 같다 — 점수−문턱이 양수인 첫 봉(롱·숏 둘 다면 큰 쪽), 다음 봉 시가, 손절 1.5% · 익절 1.5% · 보유 60분, 하루 최대 2회, 포지션 하나.
  왜 통할 것 같은가: 시각·변동성 같은 특징은 구간별로 효과가 다른 비선형 관계일 수 있다(예: 장 초반에만 거래량이 의미). 그루터기 앙상블은 그걸 잡는다.
  왜 안 통할 것 같은가: f017 선형이 완전 무신호였으니 같은 특징의 비선형 버전도 비용(0.1R) 아래일 가능성이 높다. 표본 5천~1만 행에서 과적합 위험.
  사후 착시 위험: 낮음 (f017 의 학습기만 바꾼 같은 아이디어 — 독립 증거로 치지 않음).

트랙 F. 실행
  sh research/py.sh research/tests/f029_ml_stumps.py --smoke
  python3 research/harness.py lock research/tests/f029_ml_stumps.py "설명"
  sh research/py.sh research/tests/f029_ml_stumps.py
"""
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-ML-STUMPS"
ROUNDS, QS, Q = 40, 9, 0.95
TRAIN_MONTHS, MIN_ROWS, MAX_DAY = 6, 200, 2
SD = TP = 0.015
HOLD = 60
OOS_A, OOS_B = H.PERIODS["oos"]


class Boost:
    def fit(self, X, y01):
        n, k = len(X), len(X[0])
        y = [1 if v else -1 for v in y01]
        cuts = []
        for j in range(k):
            col = sorted(r[j] for r in X)
            for q in range(1, QS + 1):
                cuts.append((j, col[min(n - 1, q * n // (QS + 1))]))
        preds = [[1 if r[j] > c else -1 for r in X] for j, c in cuts]
        w = [1.0 / n] * n
        self.h = []
        for _ in range(ROUNDS):
            best = None
            for si, p in enumerate(preds):
                err = sum(wi for wi, pi, yi in zip(w, p, y) if pi != yi)
                for pol, e in ((1, err), (-1, 1 - err)):
                    if best is None or e < best[0]:
                        best = (e, si, pol)
            e, si, pol = best
            if e >= 0.5 or e <= 1e-9:
                break
            a = 0.5 * math.log((1 - e) / e)
            self.h.append((cuts[si][0], cuts[si][1], pol, a))
            p = preds[si]
            w = [wi * math.exp(-a * pol * pi * yi) for wi, pi, yi in zip(w, p, y)]
            s = sum(w)
            w = [wi / s for wi in w]
        return self

    def score(self, x):
        return sum(a * pol * (1 if x[j] > c else -1) for j, c, pol, a in self.h)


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
            mdl = Boost().fit(X, y)
            if not mdl.h:
                continue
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
