# -*- coding: utf-8 -*-
"""
f057_volscaled_pb_atr20 — (F-VOLSCALED-PB 2번째) f052 의 변동성 추정 기간만 10일 → 20일 ATR 로 바꾼다

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-VOLSCALED-PB   (2번째 — 1번째 f052 평균 +0.36R > 0 이었음)
  무엇을 바꾸나·왜: f052 와 모든 것(틀·move=0.5×A·tp=0.75×A·손절폭 1.5~2.5%·보유 120분·하루 1회)이 같고 **A 를 직전 10일 ATR% → 직전 20일 ATR%(T.daily_atr(d, 20)/전일 종가)** 로만 바꾼다.
    이유: 10일 ATR 은 급락·급등 직후 몇 주 동안 A 가 비정상적으로 커져 문턱이 과도하게 높아지고(2025-04 관세 급락 구간 매매 부족) 반응이 너무 빠르다. 20일은 더 안정적인 변동성 추정이다.
  왜 통할 것 같은가: 앞 구간(2025-04~09)에서 급변 직후의 A 왜곡이 줄어 매매가 균형 있게 나온다.
  왜 안 통할 것 같은가: 20일 ATR 이 느려 변동성 레짐 변화를 늦게 따라간다. f052 의 개선이 10일 ATR 에 특이했다면 사라진다.
  사후 착시 위험: **높음** — f052 의 앞 6개월 부족(32회)을 보고 정한 변경이다.

트랙 F. 실행
  sh research/py.sh research/tests/f057_volscaled_pb_atr20.py --smoke
  python3 research/harness.py lock research/tests/f057_volscaled_pb_atr20.py "설명"
  sh research/py.sh research/tests/f057_volscaled_pb_atr20.py
"""
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

M = H.M
FAMILY = "F-VOLSCALED-PB"
K_MOVE, K_TP = 0.5, 0.75
SMIN, SMAX, HOLD = 0.015, 0.025, 120
OOS_A, OOS_B = H.PERIODS["oos"]


def day_trades(by, d):
    pcl = T.prev_ohlc(d)
    atr = T.daily_atr(d, 20)
    if pcl is None or atr is None:
        return []
    A = atr / pcl["c"]
    move, tp = K_MOVE * A, K_TP * A
    b1 = by[d]
    b5 = M.rth_5m(b1, d)
    vw = M.vwap_series(b5)
    rule = dict(M.RULE, move=move)
    rule_pc = dict(rule, anchor="pc", pc=pcl["c"])
    out, used = [], set()
    for i in range(len(b5) - 1):
        if out:
            break
        t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
        for side in (1, -1):
            if side in used:
                continue
            ref = M.pull_at(b5, vw, i, side, rule)
            if ref is None:
                ref = M.pull_at(b5, vw, i, side, rule_pc)
            if ref is None:
                continue
            used.add(side)
            first = [b for b in b1 if b[0] >= t_entry]
            if not first:
                continue
            e0 = first[0][1]
            sd = (e0 - ref) / e0 if side > 0 else (ref - e0) / e0
            if sd <= 0 or sd > SMAX:
                continue
            sd = max(sd, SMIN)
            st_, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=tp, hold=HOLD)
            if st_ != "closed":
                continue
            out.append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
            break
    return out


def oos_trades(smoke=False):
    by, days = H.data("oos")
    if smoke:
        days = [d for d in days if d <= date(2025, 4, 30)]
    tr = []
    for d in days:
        tr += day_trades(by, d)
    return tr


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
