# -*- coding: utf-8 -*-
"""
f023_rl_state_bandit — 상태별 '롱/숏/쉼' 을 온라인으로 배우는 문맥 밴딧(강화학습형): 슬롯마다 지금 상태에서 최근 가장 잘 먹힌 행동을 한다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-RL-STATE
  결정 시각(슬롯): 정규장 m = 30, 60, 90, 120, 150, 180, 210, 240, 270, 300 (10:00~14:30, 30분 간격). 슬롯 s 의 상태는 그 직전 완성된 5분봉(m−5 시작)까지의 값:
    상태 = (VWAP 위/아래(2)) × (직전 6개 5분봉 수익률 c[m−5]/c[m−35]−1 이 < −0.3% / −0.3%~+0.3% / > +0.3% (3)) = 6 상태. (VWAP 은 개장부터의 누적 5분봉 VWAP)
  행동: 롱 / 숏 / 쉼. 가상 보상: 슬롯 시가(m)에 진입해 손절 1.5% · 익절 1.5% · 보유 60분(T.trade) 한 R (롱과 숏을 항상 둘 다 계산 — 쉬어도 배운다).
  학습(온라인, 완전 정보): 슬롯 s 에서 결정할 때, 이미 결과가 확정된(슬롯 시작 + 60분 ≤ 현재 슬롯 시작) 같은 상태의 롱·숏 가상 보상 최근 150개씩의 평균을 쓴다.
      롱 관측이 30개 미만이거나 숏 관측이 30개 미만이면 쉼. 평균 최대가 0.10R 이상이면 그 방향으로 실제 매매, 아니면 쉼.
  2024-10-04 부터 학습을 시작하고 oos(2025-04-01~) 슬롯만 실제 매매로 출력. 하루 매매는 앞 매매 청산 뒤에만(포지션 하나).
  왜 통할 것 같은가: 가격이 VWAP 위·아래, 최근 추세가 어느 쪽이냐에 따라 롱이 먹히는 때와 숏이 먹히는 때가 시기별로 바뀌고, 최근 150번 중 평균이 좋은 쪽을 따라가면 국면을 쫓아간다.
  왜 안 통할 것 같은가: 0.10R 문턱도 비용 0.1R 을 겨우 넘는 수준이고 관측이 겹친다(30분 간격 60분 보유 → 서로 독립이 아님). 평균 회귀(f005~f013)와 같은 문제.
  사후 착시 위험: 낮음 (모든 값 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f023_rl_state_bandit.py --smoke
  python3 research/harness.py lock research/tests/f023_rl_state_bandit.py "설명"
  sh research/py.sh research/tests/f023_rl_state_bandit.py
"""
import sys
from collections import defaultdict, deque
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-RL-STATE"
SLOTS = list(range(30, 301, 30))
MEM, MIN_OBS, MIN_MEAN = 150, 30, 0.10
SD = TP = 0.015
HOLD = 60
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    end = date(2025, 5, 31) if smoke else OOS_B
    mem = defaultdict(lambda: {1: deque(maxlen=MEM), -1: deque(maxlen=MEM)})
    pending = []          # (확정 시각 abs minute key, state, side, R)
    out = []
    for di, d in enumerate(days):
        if d > end:
            break
        b5 = T.bars(by[d], d, 5)
        if len(b5) < 70:
            continue
        vw, _ = T.vwap_bands(b5)
        pos = {b["m"]: i for i, b in enumerate(b5)}
        busy = None
        for m in SLOTS:
            i = pos.get(m - 5)
            if i is None or i < 6 or vw[i] is None:
                continue
            c = b5[i]["c"]
            r6 = c / b5[i - 6]["c"] - 1
            state = (1 if c > vw[i] else 0, 0 if r6 < -0.003 else (2 if r6 > 0.003 else 1))
            # 이미 확정된 가상 보상 반영 (슬롯 시작 + 60분 ≤ 지금)
            now = (di, m)
            keep = []
            for key, stt, sd_, R in pending:
                if key <= now:
                    mem[stt][sd_].append(R)
                else:
                    keep.append((key, stt, sd_, R))
            pending = keep
            # 결정
            Ls, Ss = mem[state][1], mem[state][-1]
            act = 0
            if len(Ls) >= MIN_OBS and len(Ss) >= MIN_OBS:
                ml, ms = sum(Ls) / len(Ls), sum(Ss) / len(Ss)
                best = max((ml, 1), (ms, -1))
                if best[0] >= MIN_MEAN:
                    act = best[1]
            # 가상 보상 계산 (롱·숏 모두) — 확정은 60분 뒤
            real = None
            for side in (1, -1):
                t = T.trade(by[d], d, m, side, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
                if t is None:
                    continue
                done_m = m + HOLD
                key = (di, done_m) if done_m <= 385 else (di + 1, 0)   # 15:55 강제 청산 후엔 다음 날
                pending.append((key, state, side, t["R"]))
                if side == act:
                    real = t
            if real is not None and d >= OOS_A and (busy is None or real["t_in"] >= busy):
                out.append(real)
                busy = real["t_out"]
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
