# -*- coding: utf-8 -*-
"""
f028_exit_learn — d001 의 진입은 그대로 두고 '청산 방식' 을 매달 직전 6개월 성적으로 고른다 (익절 폭·보유 시간 학습)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-EXIT-LEARN
  진입 신호: d001_pc_union_tp3 의 매매(방향, 진입 분 = 매매 m+5, 손절폭 sd) 전부 — 진입은 d001 그대로.
  청산 후보 5개(손절은 항상 진입가 ∓ sd): A 익절 2%/보유 120분 · B 익절 3%/120분(d001 원본) · C 익절 3%/240분 · D 익절 5%/240분 · E 익절 없음/360분(15:55 까지).
    각 후보로 d001 신호를 T.trade 로 다시 계산(전 기간 2024-10~; 같은 후보의 앞 매매가 안 끝났으면 건너뜀).
  선택: 달 m 은 [m−6개월, m) 합계 R 이 가장 큰 후보(매매 ≥ 10회). 합계가 0 이하여도 매매(쉬지 않음). oos 날짜만 출력.
  왜 통할 것 같은가: 시장 국면에 따라 짧게 먹는 게 나은 때와 길게 가져가는 게 나은 때가 있다. 진입은 검증된(?) d001 이라 청산만 적응시킨다.
  왜 안 통할 것 같은가: 청산을 바꿔도 앞 6개월 d001 의 진입 자체가 약하다(−2.5R). 월별 선택이 우연이면 평균 후보와 같다.
  사후 착시 위험: 높음 — 진입 d001 선택 자체가 사후다.

트랙 F. 실행
  sh research/py.sh research/tests/f028_exit_learn.py --smoke
  python3 research/harness.py lock research/tests/f028_exit_learn.py "설명"
  sh research/py.sh research/tests/f028_exit_learn.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-EXIT-LEARN"
EXITS = {"A": (0.02, 120), "B": (0.03, 120), "C": (0.03, 240), "D": (0.05, 240), "E": (None, 360)}
TRAIN_MONTHS, MIN_TRADES = 6, 10
OOS_A, OOS_B = H.PERIODS["oos"]


def simulate(by, sigs, tp, hold):
    out, busy = [], None
    for t in sorted(sigs, key=lambda x: x["t_in"]):
        if busy is not None and t["t_in"] < busy:
            continue
        r = T.trade(by[t["date"]], t["date"], t["m"] + 5, t["side"], sd=t["sd"], tp=tp, hold=hold, tag=FAMILY)
        if r:
            out.append(r)
            busy = r["t_out"]
    return out


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    sigs = FC.load_pool()["d001_pc_union_tp3"]
    per = {k: simulate(by, sigs, tp, hold) for k, (tp, hold) in EXITS.items()}
    end = date(2025, 5, 31) if smoke else OOS_B
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        tr0 = date(*WF.add_months(ym, -TRAIN_MONTHS), 1)
        rank = []
        for k, trs in per.items():
            R = [t["R"] for t in trs if tr0 <= t["date"] < m0]
            if len(R) >= MIN_TRADES:
                rank.append((sum(R), k))
        if not rank:
            continue
        best = max(rank)
        if smoke:
            print("  ", ym, best)
        out += [t for t in per[best[1]] if WF.month_key(t["date"]) == ym and OOS_A <= t["date"] <= end]
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
