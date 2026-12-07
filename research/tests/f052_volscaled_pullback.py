# -*- coding: utf-8 -*-
"""
f052_volscaled_pullback — ②(VWAP 눌림 반등)의 '2% 이동' 문턱을 직전 변동성에 비례해 스스로 조정한다 (학습 없는 적응형 규칙)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-VOLSCALED-PB   (학습·선택 없음 — oos 그대로 판정)
  d001 과 같은 틀(눌림 봉 신호 soxl_monitor.pull_at: 시가(먼저)·전일 종가 기준 move 이상 + VWAP 위 n_above=3 봉 + VWAP±0.3% 터치 + 양봉, 시각 10:00~12:30, 진입 다음 봉 시가,
  손절 = 눌림 봉 저점(고점), 손절폭 1.5%~2.5%, 보유 120분, 하루 1회, 방향별 첫 신호) 인데 **move 와 익절을 고정 2%·3% 가 아니라 그날의 직전 변동성에 비례**:
    A = T.daily_atr(d, 10) / 전일 종가 (직전 10일 일봉 ATR%, 그날 미포함).  move = 0.5 × A,  익절 tp = 0.75 × A.  (A 가 없는 초기엔 매매 안 함)
  의미: d001 이 2025-10~ 의 변동성에 맞춰진 고정값이라면, 변동성 비례 값은 변동성이 다른 앞 구간(2025-04~09)에도 적응한다.
  왜 통할 것 같은가: 눌림 반등은 '오늘 얼마나 크게 움직였나' 가 평소 변동성 대비 의미 있어야 한다 — 고정 2% 는 변동성이 낮은 때 너무 크고 높은 때 너무 작다.
  왜 안 통할 것 같은가: 변동성이 큰 날 move·tp 가 모두 커져 매매가 줄고, 손절폭(1.5~2.5%)은 그대로라 손익비가 3:1 이상으로 틀어져 승률이 떨어진다.
  사후 착시 위험: 중간 (0.5·0.75 배율은 d001 의 평균 값(2%·3%)에 맞춘 것 — 평균 ATR%≈4% 가정).

트랙 F. 실행
  sh research/py.sh research/tests/f052_volscaled_pullback.py --smoke
  python3 research/harness.py lock research/tests/f052_volscaled_pullback.py "설명"
  sh research/py.sh research/tests/f052_volscaled_pullback.py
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
    atr = T.daily_atr(d, 10)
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
