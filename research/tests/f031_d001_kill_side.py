# -*- coding: utf-8 -*-
"""
f031_d001_kill_side — (F-D001-KILL 2번째) 킬스위치를 롱·숏 따로: 같은 방향의 직전 20 가상 매매 합계 > 0 일 때만 그 방향 매매

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-D001-KILL  (2번째 — 1번째 f019 평균 +0.20R > 0 이었음)
  무엇을 바꾸나·왜: f019 와 같은 규칙(d001 가상 매매 전 기간, 켜짐 조건 '직전 20매매 합계 > 0', 청산이 끝난 것만)인데 **직전 20매매를 '같은 방향 매매'만으로 센다**(롱은 롱 20개, 숏은 숏 20개).
    이유: f019 에서 롱 +0.12R / 숏 +0.30R 로 방향별 성적이 달랐다 — 롱과 숏은 서로 다른 국면에 맞으므로 자기 성적도 따로 봐야 한다는 가설.
  나머지(대상 규칙·20·oos 출력)는 f019 와 같다.
  왜 통할 것 같은가: 약한 방향만 꺼서 앞 6개월(2025-04~09) 손실을 줄인다.
  왜 안 통할 것 같은가: 방향별 20매매는 더 오래(수 개월) 걸려 반응이 늦고 매매가 더 줄어든다(110회 미달 위험).
  사후 착시 위험: 높음 — f019 결과의 롱/숏 차이를 보고 만든 변형.

트랙 F. 실행
  sh research/py.sh research/tests/f031_d001_kill_side.py --smoke
  python3 research/harness.py lock research/tests/f031_d001_kill_side.py "설명"
  sh research/py.sh research/tests/f031_d001_kill_side.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-D001-KILL"
N_LOOK = 20
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    tr = sorted(FC.load_pool()["d001_pc_union_tp3"], key=lambda t: t["t_in"])
    end = date(2025, 5, 31) if smoke else OOS_B
    out = []
    for k, t in enumerate(tr):
        if not (OOS_A <= t["date"] <= end):
            continue
        prev = [x for x in tr[:k] if x["t_out"] <= t["t_in"] and x["side"] == t["side"]][-N_LOOK:]
        if len(prev) == N_LOOK and sum(x["R"] for x in prev) > 0:
            out.append(t)
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
