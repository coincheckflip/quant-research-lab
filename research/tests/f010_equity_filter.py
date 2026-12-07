# -*- coding: utf-8 -*-
"""
f010_equity_filter — 자기 성적으로 켜고 끄기 — 후보마다 직전 20매매 합계 > 0 일 때만 그 후보의 매매를 실제로 한다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-EQUITY-FILTER
  무엇을 '스스로' 고르나: 후보마다 '가상 매매'(전 기간)의 직전 20매매 합계 R(그 매매 진입 전에 청산이 끝난 것만) > 0 이면 켜짐(20매매 미만이면 꺼짐).
    켜진 후보들의 매매 중 그날 가장 먼저 진입하는 것 하루 최대 1회(같은 시각이면 직전 20매매 합계 큰 후보 우선). oos 날짜만 출력.
  후보: f_common.load_pool() 116개 (결과 보고 안 뺌)
  왜 통할 것 같은가: 자기 성적(equity curve)이 좋을 때만 켜면 망가진 규칙을 자동으로 끈다는 오래된 아이디어.
  왜 안 통할 것 같은가: 매매가 적은 규칙은 20매매가 수개월 걸려 반응이 늦고, 켜진 순간이 하필 평균 회귀 직전일 수 있다(f005 에서 보듯 이긴 규칙은 다음에 진다).
  사후 착시 위험: N=20 은 고정. 값을 바꾸지 않는다.

트랙 F. 실행
  sh research/py.sh research/tests/f010_equity_filter.py --smoke
  python3 research/harness.py lock research/tests/f010_equity_filter.py "설명"
  sh research/py.sh research/tests/f010_equity_filter.py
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

FAMILY = "F-EQUITY-FILTER"
OOS_A, OOS_B = H.PERIODS["oos"]
N_LOOK = 20


def oos_trades(smoke=False):
    cands = FC.load_pool()
    end = date(2025, 5, 31) if smoke else OOS_B
    cand = []                                  # (t_in, -sum20, name, trade)
    for n, tr in cands.items():
        tr = sorted(tr, key=lambda t: t["t_in"])
        for k, t in enumerate(tr):
            if not (OOS_A <= t["date"] <= end):
                continue
            prev = [x for x in tr[:k] if x["t_out"] <= t["t_in"]][-N_LOOK:]
            if len(prev) < N_LOOK:
                continue
            s = sum(x["R"] for x in prev)
            if s > 0:
                cand.append((t["t_in"], -s, n, t))
    cand.sort(key=lambda c: (c[0], c[1], c[2]))
    out, day_done = [], set()
    for t_in, _, n, t in cand:
        if t["date"] in day_done:
            continue
        day_done.add(t["date"])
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
