# -*- coding: utf-8 -*-
"""
f013_regime_select — 국면별 규칙 고르기 — 직전 3개월 SOXL 수익률 부호가 같았던 과거 달들에서 가장 잘한 규칙

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-REGIME-SELECT
  무엇을 '스스로' 읽나: 달 m 의 국면 = m 1일 전 거래일 종가 / 63 거래일 전 종가 − 1 의 부호(상승 +1/하락 −1; 63일 전 데이터가 없으면 국면 없음).
    달 m 마다: 완결된 과거 달 중 국면이 m 과 같은 달들의 모든 매매 합계 R 이 가장 큰 후보 1개(그 달들 매매 ≥ 10회)를 그 달에 쓴다.
    같은 국면의 과거 달이 없거나 조건 불충족이면 f005 와 같은 방식(직전 6개월 합계 1등)으로 대체.
  후보: f_common.load_pool() 116개
  왜 통할 것 같은가: 시장 국면에 따라 통하는 규칙이 다르다면(추세장에 돌파, 하락장에 반등 등) 국면별 선택이 평균 선택보다 낫다.
  왜 안 통할 것 같은가: 국면별로 갈라 표본이 더 작아져 1등이 더 운에 좌우된다. 비교 횟수가 늘수록 거짓 1등이 늘어난다.
  사후 착시 위험: 63일·부호 2분류 고정. 후보 풀 후견 편향 있음.

트랙 F. 실행
  sh research/py.sh research/tests/f013_regime_select.py --smoke
  python3 research/harness.py lock research/tests/f013_regime_select.py "설명"
  sh research/py.sh research/tests/f013_regime_select.py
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

FAMILY = "F-REGIME-SELECT"
OOS_A, OOS_B = H.PERIODS["oos"]
def regime(ym):
    d0 = date(ym[0], ym[1], 1)
    dl, ds = T.daily()
    prev = [x for x in ds if x < d0]
    if len(prev) < 64:
        return None
    return 1 if dl[prev[-1]]["c"] / dl[prev[-64]]["c"] - 1 > 0 else -1


def oos_trades(smoke=False):
    cands = FC.load_pool()
    end = date(2025, 5, 31) if smoke else OOS_B
    by, days = WF.all_period_days()
    ms = WF.months(days)
    out = []
    for ym in ms:
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        reg = regime(ym)
        same = [k for k in ms if date(k[0], k[1], 1) < m0 and regime(k) == reg and reg is not None]
        best = None
        if same:
            rank = []
            for n, tr in cands.items():
                R = [t["R"] for t in tr if WF.month_key(t["date"]) in same]
                if len(R) >= 10:
                    rank.append((sum(R), n))
            if rank:
                best = max(rank)[1]
        if best is None:
            tr0 = date(*WF.add_months(ym, -6), 1)
            rank = []
            for n, tr in cands.items():
                R = [t["R"] for t in tr if tr0 <= t["date"] < m0]
                if len(R) >= 10:
                    rank.append((sum(R), n))
            best = max(rank)[1]
        if smoke:
            print("  ", ym, reg, len(same), best)
        out += [t for t in cands[best] if WF.month_key(t["date"]) == ym and OOS_A <= t["date"] <= end]
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
