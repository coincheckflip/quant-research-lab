# -*- coding: utf-8 -*-
"""
g021_adr_fuel2 — g004 의 2번째: 연료 문턱 0.4 → 0.8

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ADR-FUEL   (2번째)
  바꾼 것 하나: 연료 문턱 < 0.4 → < 0.8. 나머지(② 그대로, 연료 정의, 20일)는 g004 와 같다.
  이유: 출처('ADR% 40% 미만 = 연료 남음, 80% 이상 = 소진')의 소진 경계. g004 는 124→19회로 매매 수가 구조적으로 부족했다 — '소진 전' 이라는 같은 의미의 넓은 경계로.
  사후 착시 위험: 중간 (g004 결과: 19회 +0.30R 앞 +4.9R 뒤 +0.9R 를 본 뒤의 시험).
  규칙: ② 그대로(soxl_monitor.pull_at 기본 RULE, 하루 1회, 방향별 첫 신호, harness.base_trades 와 같은 매매 계산) + 필터:
        연료 = (개장부터 신호 봉이 끝날 때까지 고가−저가)/그날 시가 ÷ 직전 20거래일 평균 (일 고가−저가)/그날 시가 (그날 미포함).
        연료 < 0.4 인 신호만 받는다(안 받은 신호는 없던 것으로, 그 방향은 이후 신호를 계속 본다).
  값의 출처: 금 FX 트레이더 'ADR%' 규칙(오늘 범위 ÷ ADR(20) — 40% 미만 = 아직 연료 남음, 80% 이상 = 소진). 40%·20일 그대로, SOXL 에 맞게 바꾼 것 없음(범위는 % 단위로 환산).
  왜 통할 것 같은가: 하루 평균 범위의 40% 만 쓴 상태의 눌림 반등이 앞으로 더 갈 여지가 크다(연료).
  왜 안 통할 것 같은가: ② 는 시가 대비 +2% 이동이 있어야 신호가 나는데, 일 범위가 5~8% 인 SOXL 에서 2% 는 이미 ADR 의 25~40% — 연료 < 0.4 이면 신호가 대부분 사라질 수 있다(매매 수 미달 위험).
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 2번째
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

M = H.M
FAMILY = "G-ADR-FUEL"
FUEL_MAX = 0.8
NADR = 20


def adr_pct(by_day, d):
    p = T.prev_days(d, NADR)
    if len(p) < NADR:
        return None
    xs = []
    for x in p:
        b = by_day[x]
        o = b[0][1]
        xs.append((max(y[2] for y in b) - min(y[3] for y in b)) / o)
    return sum(xs) / NADR


def day_trades(by_day, d):
    adr = adr_pct(by_day, d)
    if adr is None:
        return []
    b1 = by_day[d]
    b5 = M.rth_5m(b1, d)
    vw = M.vwap_series(b5)
    done = {1: False, -1: False}
    for i in range(len(b5) - 1):
        for side in (1, -1):
            if done[side]:
                continue
            ref = M.pull_at(b5, vw, i, side)
            if ref is None:
                continue
            hi = max(x["h"] for x in b5[:i + 1])
            lo = min(x["l"] for x in b5[:i + 1])
            fuel = ((hi - lo) / b5[0]["o"]) / adr
            if fuel >= FUEL_MAX:
                continue
            done[side] = True
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
            first = [b for b in b1 if b[0] >= t_entry]
            if not first:
                continue
            sd, _ = M.stop_dist(first[0][1], ref, side)
            if sd is None:
                continue
            st_, e, R_, tx, why = M.track(b1, t_entry, side, sd)
            if st_ != "closed":
                continue
            return [dict(date=d, R=R_, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx, tag=FAMILY)]
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
