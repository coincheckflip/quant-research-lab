# -*- coding: utf-8 -*-
"""
f019_d001_killswitch — d001 을 '자기 성적'으로 끄고 켠다: 직전 20 가상 매매 합계 R > 0 일 때만 실제 매매

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-D001-KILL
  무엇을 '스스로' 고르나: d001_pc_union_tp3 의 전 기간(2024-10~) 가상 매매를 항상 계산해 두고, 어떤 매매의 진입 시각 t_in 에서
    '그 전에 청산이 끝난 직전 20매매'의 R 합계 > 0 이면 그 매매를 실제로 한다(20매매 미만이면 안 함). oos 날짜만 출력.
  (f010 은 풀 116개 전체에 같은 필터를 걸어 음수였다. 여기는 oos 에서 양(+)이던 단일 규칙만 대상 — 켜고 끄기가 d001 의 약한 구간(앞 6개월)을 피하는지 본다.)
  왜 통할 것 같은가: 규칙이 시장과 안 맞는 구간(2025-04~09 −2.5R)에는 직전 성적이 나빠 꺼지고, 맞는 구간에서만 켜진다.
  왜 안 통할 것 같은가: 성적 나쁜 직후에 오히려 반등이 오면 켜는 시점이 늦고, 매매 수가 110 아래로 줄 수 있다.
  사후 착시 위험: 높음 — d001 은 2025-10~ 을 보고 만든 규칙이라 뒤 구간은 후견 편향이 있다. (대상 선택 자체가 사후다.)

트랙 F. 실행
  sh research/py.sh research/tests/f019_d001_killswitch.py --smoke
  python3 research/harness.py lock research/tests/f019_d001_killswitch.py "설명"
  sh research/py.sh research/tests/f019_d001_killswitch.py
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
        prev = [x for x in tr[:k] if x["t_out"] <= t["t_in"]][-N_LOOK:]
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
