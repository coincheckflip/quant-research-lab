# -*- coding: utf-8 -*-
"""
h039_b10_atr_stop_1r — 트랙 B: ② 진입 그대로, 손절 = 2.0×ATR(5분, 14봉) (최소 1.0%), 익절 = 1.0R

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.

위험을 '눌림 봉 저점 거리(1.5~2.5%, 넘으면 패스)' 대신 '그 시점의 변동성(ATR)' 으로 정한다.
  ATR% = 신호 봉까지 완성된 최근 14개 5분봉의 평균 진폭(max(고,전종가)−min(저,전종가)) / 신호 봉 종가. 오늘 앞 봉이 14개 미만이면 전일 마지막 봉들로 채운다(과거 값만).
  손절 폭 sd = max(2.0×ATR%, 1.0%), 익절 거리 = sd (1.0R), 보유 120분. 신호·진입은 ② 와 같되 '손절 폭 2.5% 초과 패스' 규칙은 쓰지 않는다(그 규칙이 없어져 신호 몇 개가 더 살아남을 수 있음).
왜 통할 듯: 눌림 봉 저점은 봉 하나의 우연한 길이인데 ATR 은 지금 시장의 실제 흔들림 폭이다. 변동성에 맞춘 손절·익절은 질이 일정하고, h032(1R 익절)가 보인 높은 승률을 유지하면서 변동성 큰 구간의 잘림을 줄인다.
왜 안 통할 듯: ② 의 손절은 이미 1.5~2.5% 로 ATR 폭과 비슷하다. 신호가 늘어나는 부분(원래 패스됐던 것)은 질이 낮을 수 있고, h032 와 같은 1R 익절이라 평균 R 은 작다.
사후 착시 위험: 중간 — h032(1R 익절이 확인 통과)를 알고 만든 가설이다. 값(2.0, 14, 1.0%)은 처음 정한 값.

실행
  python research/tests/hNNN_x.py --period smoke   # 잠그기 전 오류 확인 (판정 없음)
  python research/harness.py lock research/tests/hNNN_x.py "설명"
  python research/tests/hNNN_x.py                  # 찾기(disc) 판정
  python research/tests/hNNN_x.py --period hold    # 찾기 통과한 경우만
"""
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H  # noqa: E402

M = H.M

TRACK = "B"          # "B"(② 다듬기) 또는 "C"(② 와 별개의 새 매매). CLAUDE.md 의 트랙 설명 참고

# ── 고정 값 ────────────────────────────────────────────
TP = 0.03            # 익절 (+3%)
HOLD_MIN = 120       # 보유 시간(분)
ATR_N, ATR_K, SD_MIN = 14, 2.0, 0.01
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    return M.pull_at(b5, vw, i, side)


def atr_pct(b5, i, day, by_day):
    """i 번째 봉(방금 완성)까지의 최근 ATR_N 개 5분봉 평균 진폭 / 종가. 부족하면 전일 5분봉으로 채움."""
    bars = list(b5[:i + 1])
    if len(bars) < ATR_N + 1:
        prev = [d for d in by_day if d < day]
        if prev:
            pb = M.rth_5m(by_day[max(prev)], max(prev))
            bars = pb[-(ATR_N + 1 - len(bars)):] + bars
    bars = bars[-(ATR_N + 1):]
    if len(bars) < 2:
        return None
    tr = [max(b["h"], p["c"]) - min(b["l"], p["c"]) for p, b in zip(bars[:-1], bars[1:])]
    return (sum(tr) / len(tr)) / b5[i]["c"]


def run(by_day, days):
    trades = []
    for d in days:
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        used, busy_until, n_today = set(), None, 0
        for i in range(len(b5) - 1):
            if n_today >= MAX_PER_DAY:
                break
            t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                       + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
            if busy_until is not None and t_entry <= busy_until:
                continue                       # 포지션 하나만
            for side in (1, -1):
                if ONE_PER_SIDE and side in used:
                    continue
                ref = signal(b5, vw, i, side, d, by_day)
                if ref is None:
                    continue
                used.add(side)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                e0 = first[0][1]
                ap = atr_pct(b5, i, d, by_day)
                if ap is None:
                    continue
                sd = max(ATR_K * ap, SD_MIN)
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=sd, hold=HOLD_MIN)
                if st != "closed":
                    continue
                trades.append(dict(date=d, R=R, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
                busy_until, n_today = tx, n_today + 1
                break
    return trades


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="disc", choices=["smoke", "disc", "hold"])
    a = ap.parse_args()
    if a.period != "smoke":
        H.guard(__file__)
    by_day, days = H.data(a.period)
    tr = run(by_day, days)
    if a.period == "smoke":
        print(f"smoke {len(days)}일 {len(tr)}회", [(str(t['date']), t['why'], round(t['R'], 2)) for t in tr])
    else:
        H.judge(__file__, a.period, tr, track=TRACK)
