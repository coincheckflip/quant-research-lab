# -*- coding: utf-8 -*-
"""
f027_regime_all — 모든 E 규칙 매매에 '일봉 50일선 방향' 만 허용하는 국면 필터를 걸고 한 계좌로 합친다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-REGIME-ALL
  규칙: E 규칙 114개(이름이 'e' 로 시작하는 후보)의 모든 매매 중, 전일 종가 > 직전 50 거래일 종가 평균(T.daily_sma)이면 롱 매매만, 아니면 숏 매매만 남긴다.
    남은 매매를 H.combine 으로 한 계좌(먼저 진입 우선, 같은 시각이면 이름순)로 합친다. 선택·학습 없음. oos 날짜만.
  왜 통할 것 같은가: f011 에서 국면 필터가 d001 의 평균 R 을 올렸다 — 역추세 매매가 문제였다면 모든 규칙에서 개선돼 풀 전체가 플러스가 될 수 있다.
  왜 안 통할 것 같은가: E 규칙 평균이 비용 후 −0.13R 이라(f018 진단) 필터로 +0.13R 이상 올리지 못한다. 합친 계좌는 서로 겹치는 신호가 많다.
  사후 착시 위험: 중간 (f011 결과를 본 뒤 만든 일반화).

트랙 F. 실행
  sh research/py.sh research/tests/f027_regime_all.py --smoke
  python3 research/harness.py lock research/tests/f027_regime_all.py "설명"
  sh research/py.sh research/tests/f027_regime_all.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import f_common as FC  # noqa: E402

FAMILY = "F-REGIME-ALL"
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    pool = FC.load_pool()
    end = date(2025, 5, 31) if smoke else OOS_B
    up = {}
    lst = []
    for n in sorted(pool):
        if not n.startswith("e"):
            continue
        for t in pool[n]:
            d = t["date"]
            if not (OOS_A <= d <= end):
                continue
            if d not in up:
                sma, pc = T.daily_sma(d, 50), T.prev_ohlc(d)
                up[d] = None if sma is None or pc is None else pc["c"] > sma
            if up[d] is not None and (t["side"] > 0) == up[d]:
                lst.append(t)
    return H.combine(lst)


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
