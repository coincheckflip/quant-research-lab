# -*- coding: utf-8 -*-
"""
f021_momrev_switch — 추세추종/역추세를 직전 20일 성적으로 매일 갈아탄다 (오전 방향을 따를까 거스를까)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-MOMREV-SWITCH
  신호: 10:00(m=30) 직전까지 첫 30분 수익률 r30 = (m=29 분봉 종가 / 시가 − 1). |r30| < 0.4% 인 날은 쉼.
  방향 선택: 직전 20 거래일 각각의 x = sign(r30) × (m=150 분봉 종가 / m=30 분봉 시가 − 1) 의 평균 s(그 날들은 모두 장 마감된 과거). s > 0 이면 r30 방향 추종,
      s ≤ 0 이면 r30 반대(역추세).
  매매: m=30 에 진입, 손절 2.0%(sd), 익절 없음, 보유 120분(12:00 까지) — T.trade. 하루 1회. oos 날짜만.
  왜 통할 것 같은가: 시장이 추세장이면 오전 방향이 이어지고 박스장이면 되돌린다 — 이 국면을 최근 20일이 알려 준다.
  왜 안 통할 것 같은가: 20일 성과는 잡음이 커서 갈아타기가 늦고 매번 틀릴 수 있다(휘핑). 2% 손절·비용 0.15% 대비 12시까지 기대 이동폭이 작다.
  사후 착시 위험: 낮음 (모든 값 사전 고정).

트랙 F. 실행
  sh research/py.sh research/tests/f021_momrev_switch.py --smoke
  python3 research/harness.py lock research/tests/f021_momrev_switch.py "설명"
  sh research/py.sh research/tests/f021_momrev_switch.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-MOMREV-SWITCH"
M_SIG, M_END, THR_R30, LOOK, SD, HOLD = 30, 150, 0.004, 20, 0.02, 120
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    one = {d: T.bars(by[d], d, 1) for d in days}

    def stats(d):
        b = one[d]
        if len(b) < 160:
            return None
        r30 = b[29]["c"] / b[0]["o"] - 1
        fwd = b[min(M_END, len(b) - 1)]["c"] / b[M_SIG]["o"] - 1
        return r30, fwd
    st_ = {d: stats(d) for d in days}
    end = date(2025, 5, 31) if smoke else OOS_B
    out = []
    for k, d in enumerate(days):
        if not (OOS_A <= d <= end) or st_[d] is None:
            continue
        r30 = st_[d][0]
        if abs(r30) < THR_R30:
            continue
        past = [st_[x] for x in days[k - LOOK:k] if st_[x] is not None]
        if len(past) < LOOK // 2:
            continue
        xs = [(1 if r > 0 else -1) * f for r, f in past if r != 0]
        s = sum(xs) / len(xs)
        side = (1 if r30 > 0 else -1) * (1 if s > 0 else -1)
        t = T.trade(by[d], d, M_SIG, side, sd=SD, hold=HOLD, tag=FAMILY)
        if t:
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
