# -*- coding: utf-8 -*-
"""
f009_bandit_hedge — Hedge(곱셈 가중치) — 매일 가중치를 고쳐 가며 1등 후보만 따라간다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-BANDIT
  무엇을 '스스로' 배우나: 후보 116개(f_common.load_pool: e* 전부 + d001 + h012)에 가중치 1 로 2024-10 부터 시작. 매일 장 마감 뒤
    각 후보의 그날 R 합(매매 없으면 0) 로 w ← w·exp(0.1·R). 다음 거래일은 가중치 1등(동점이면 이름순) 후보의 매매만 한다. 판정은 oos 날짜만.
  η=0.1 · 가중치는 매일 최대값으로 나눠 정규화(수치 폭발 방지)
  왜 통할 것 같은가: 온라인 학습은 사후에 최고였던 규칙을 따라가는 손실을 이론적으로 제한한다. 매일 고쳐 가므로 국면 변화에 빠르다.
  왜 안 통할 것 같은가: 학습이 '과거 누적'이라 1등이 거의 안 바뀌어 사실상 2024-10~ 전체 기간 1등 고정과 같다. 낙폭 큼.
  사후 착시 위험: η 를 보고 바꾸지 않는다(1번째 값 고정). 후보 풀에 후견 편향.

트랙 F. 실행
  sh research/py.sh research/tests/f009_bandit_hedge.py --smoke
  python3 research/harness.py lock research/tests/f009_bandit_hedge.py "설명"
  sh research/py.sh research/tests/f009_bandit_hedge.py
"""
import math
import statistics as st
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-BANDIT"
OOS_A, OOS_B = H.PERIODS["oos"]
ETA = 0.1


def oos_trades(smoke=False):
    cands = FC.load_pool()
    end = date(2025, 5, 31) if smoke else OOS_B
    by, days = WF.all_period_days()
    names = sorted(cands)
    byday = {n: {} for n in names}
    for n in names:
        for t in cands[n]:
            byday[n].setdefault(t["date"], []).append(t)
    w = {n: 1.0 for n in names}
    out = []
    for d in days:
        if d > end:
            break
        best = max(names, key=lambda n: (w[n], -names.index(n)))   # 동점이면 이름순 앞
        if d >= OOS_A:
            out += byday[best].get(d, [])
        for n in names:                                     # 장 마감 뒤 갱신 (다음 날부터 반영)
            r = sum(t["R"] for t in byday[n].get(d, []))
            w[n] *= math.exp(ETA * r)
        mx = max(w.values())
        for n in names:
            w[n] /= mx
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
