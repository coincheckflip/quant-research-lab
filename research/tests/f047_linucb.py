# -*- coding: utf-8 -*-
"""
f047_linucb — 문맥(10개 특징)을 보고 '롱/숏/쉼'을 온라인으로 배우는 선형 문맥 밴딧(LinUCB, 완전 정보 갱신)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-LINUCB
  슬롯: 정규장 m = 35, 65, 95, …, 305 (f017 의 행 중 진입 분 m_in 이 30분 간격인 것 10개/일). 문맥 x = 그 행의 10개 특징(f017_ml_logit.build_rows 와 같은 정의) + 절편 1.
  행동 보상: 슬롯 진입 분 시가에서 롱/숏을 각각 손절 1.5% · 익절 1.5% · 보유 60분(T.trade) 한 R (둘 다 항상 계산, 쉼 = 0).
  학습: 행동 a∈{롱,숏} 마다 릿지 선형 회귀 θ_a = A_a⁻¹ b_a (A=λI+Σxxᵀ, b=Σ r x, λ=10; Sherman-Morrison 온라인 갱신). 특징은 표준화하지 않고 사전 고정 배율로만 스케일:
      [수익률류 5개(시가대비·전일대비·VWAP거리·1·3·6봉)와 직전 20일 수익률·ATR% 는 ×30, 상대거래량 ×1, 시각 ×1] (10개 순서 = f017 과 같음).
  결정: 슬롯 s 에서 결과가 확정된(슬롯 시작 + 60분 ≤ s 시작) 이전 슬롯들만 학습에 반영한 θ 로 점수_a = θ_aᵀx + 0.3·√(xᵀA_a⁻¹x). 두 점수 중 큰 쪽이 0.10(R) 이상이면 그 방향으로 실제 매매, 아니면 쉼. 포지션 하나(앞 매매 청산 뒤에만).
  첫 60 슬롯 이후(2024-11 중반~)부터 결정하고 oos(2025-04-01~) 슬롯만 매매로 출력.
  왜 통할 것 같은가: 상태가 연속값일 때 표(f023)보다 일반화가 좋고, 불확실한 곳엔 UCB 보너스가 탐색한다. 온라인이라 국면 변화에 적응.
  왜 안 통할 것 같은가: f017·f029·f032·f033 이 같은 특징에서 모두 무신호였다. 보상이 노이즈가 크고(±1R) 선형 모형은 약하다.
  사후 착시 위험: 낮음 (f023 의 연속 문맥 버전).

트랙 F. 실행
  sh research/py.sh research/tests/f047_linucb.py --smoke
  python3 research/harness.py lock research/tests/f047_linucb.py "설명"
  sh research/py.sh research/tests/f047_linucb.py
"""
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-LINUCB"
SCALE = [30, 30, 30, 30, 30, 30, 1, 1, 30, 30]
LAM, ALPHA, MIN_SCORE, WARM = 10.0, 0.3, 0.10, 60
SD = TP = 0.015
HOLD = 60
OOS_A, OOS_B = H.PERIODS["oos"]


class Lin:
    def __init__(self, k):
        self.k = k
        self.Ainv = [[(1.0 / LAM if i == j else 0.0) for j in range(k)] for i in range(k)]
        self.b = [0.0] * k

    def update(self, x, r):
        Ax = [sum(self.Ainv[i][j] * x[j] for j in range(self.k)) for i in range(self.k)]
        den = 1.0 + sum(x[i] * Ax[i] for i in range(self.k))
        for i in range(self.k):
            for j in range(self.k):
                self.Ainv[i][j] -= Ax[i] * Ax[j] / den
        for i in range(self.k):
            self.b[i] += r * x[i]

    def score(self, x):
        theta = [sum(self.Ainv[i][j] * self.b[j] for j in range(self.k)) for i in range(self.k)]
        Ax = [sum(self.Ainv[i][j] * x[j] for j in range(self.k)) for i in range(self.k)]
        return sum(theta[i] * x[i] for i in range(self.k)) + ALPHA * math.sqrt(max(0.0, sum(x[i] * Ax[i] for i in range(self.k))))


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    rows = WF.load_module("f017_ml_logit").build_rows()
    end = date(2025, 5, 31) if smoke else OOS_B
    slot = {}
    for d, f, _a, _b, m_in in rows:
        if m_in % 30 == 5:
            slot[(d, m_in)] = [v * s for v, s in zip(f, SCALE)] + [1.0]
    models = {1: Lin(11), -1: Lin(11)}
    pending, out, n_seen = [], [], 0
    busy_by_day = {}
    for di, d in enumerate(days):
        if d > end:
            break
        for m_in in range(35, 306, 30):
            x = slot.get((d, m_in))
            if x is None:
                continue
            now = (di, m_in)
            keep = []
            for key, side, xx, R in pending:
                if key <= now:
                    models[side].update(xx, R)
                else:
                    keep.append((key, side, xx, R))
            pending = keep
            act = 0
            if n_seen >= WARM:
                sc = {s: models[s].score(x) for s in (1, -1)}
                best = max(sc, key=lambda s: sc[s])
                if sc[best] >= MIN_SCORE:
                    act = best
            real = None
            for side in (1, -1):
                t = T.trade(by[d], d, m_in, side, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
                if t is None:
                    continue
                done = m_in + HOLD
                key = (di, done) if done <= 385 else (di + 1, 0)
                pending.append((key, side, x, t["R"]))
                if side == act:
                    real = t
            n_seen += 1
            if real is not None and d >= OOS_A:
                b = busy_by_day.get(d)
                if b is None or real["t_in"] >= b:
                    out.append(real)
                    busy_by_day[d] = real["t_out"]
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
