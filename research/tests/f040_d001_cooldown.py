# -*- coding: utf-8 -*-
"""
f040_d001_cooldown — d001 이 연속 2번 졌으면 그다음 매매는 쉰다 (자기 성적 '쿨다운')

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-D001-COOLDOWN
  규칙: d001_pc_union_tp3 가상 매매 전 기간(2024-10~)을 시간순으로 본다. 어떤 매매의 진입 시각 t_in 에서, 그 전에 청산이 끝난 직전 2 가상 매매가 둘 다 손실(R<0)이면 이 매매는 건너뛴다(가상 매매는 계속 쌓임).
    그 외에는 실제 매매. oos 날짜만 출력. (20매매 합계 기준인 f019 와 달리 '연패 직후'라는 더 짧고 단순한 자기 성적 조건.)
  왜 통할 것 같은가: 규칙과 시장이 안 맞는 구간에는 연패가 먼저 나타나므로 연패 뒤를 쉬면 큰 손실 구간을 짧게 끊는다.
  왜 안 통할 것 같은가: 연패 뒤에 오히려 평균 회귀(승)가 오는 경우가 많고, 쉬면 그 승리까지 놓친다. 앞 6개월 손실은 연패가 아니라 '조금씩 지는' 형태일 수 있다.
  사후 착시 위험: 높음 — 대상 d001 선택이 사후다(f019 와 동일).

트랙 F. 실행
  sh research/py.sh research/tests/f040_d001_cooldown.py --smoke
  python3 research/harness.py lock research/tests/f040_d001_cooldown.py "설명"
  sh research/py.sh research/tests/f040_d001_cooldown.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-D001-COOLDOWN"
N_LOOK = 2
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    tr = sorted(FC.load_pool()["d001_pc_union_tp3"], key=lambda t: t["t_in"])
    end = date(2025, 5, 31) if smoke else OOS_B
    out = []
    for k, t in enumerate(tr):
        if not (OOS_A <= t["date"] <= end):
            continue
        prev = [x for x in tr[:k] if x["t_out"] <= t["t_in"]][-N_LOOK:]
        if len(prev) == N_LOOK and all(x["R"] < 0 for x in prev):
            continue
        if len(prev) == N_LOOK:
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
