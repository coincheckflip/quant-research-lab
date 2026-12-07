# -*- coding: utf-8 -*-
"""
h026_b4_split_tp — 트랙 B: ② 진입 그대로 + 분할 익절(절반 +1.5%, 나머지 +3%), R 은 두 절반 평균

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  아래 상수 블록이 전부다.

두 절반이 같은 손절선·같은 보유 시간을 쓴다(절반이 익절돼도 나머지 손절선은 그대로). 각 절반이 왕복 비용 0.15% 를 낸다.
R = (절반A R + 절반B R)/2. 승리 = 이 평균 R > 0 (A 가 익절되고 B 가 손절이면 손절폭 1.5% 일 땐 합계가 약간 음수 → 패).
왜 통할 듯: 가까운 익절로 승률을 올리고 먼 익절로 평균 R 을 지킨다(큐 B4).
왜 안 통할 듯: '평균 R>0' 으로 승패를 세므로 A 익절 + B 손절이 패로 잡힐 수 있어 승률이 오히려 낮아질 수 있다. 승률은 +1.5% 와 +3% 사이 값.
사후 착시 위험: 낮음(큐에 미리 적힌 값).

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
TP_A, TP_B = 0.015, 0.03   # 절반 A·B 익절
HOLD_MIN = 120       # 보유 시간(분)
SMIN, SMAX = 0.015, 0.025   # 손절 폭 최소·최대(초과면 패스)
MAX_PER_DAY = 1      # 하루 최대 매매 수 (② 는 1)
ONE_PER_SIDE = True  # 방향별 첫 신호만
# ─────────────────────────────────────────────────────


def signal(b5, vw, i, side, day, by_day):
    """i 번째 5분봉이 막 완성된 시점의 신호. 손절 기준가(롱=저점, 숏=고점) 또는 None.
    b5[:i+1] 와 그 이전 날짜 데이터만 써야 한다 (미래 정보 금지)."""
    return M.pull_at(b5, vw, i, side)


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
                sd = (e0 - ref) / e0 if side > 0 else (ref - e0) / e0
                if sd <= 0 or sd > SMAX:
                    continue                   # 손절 폭 초과 → 패스 (② 와 같음)
                sd = max(sd, SMIN)
                sa, e, Ra, txa, wa = H.track(b1, t_entry, side, sd, tp=TP_A, hold=HOLD_MIN)
                sb, e, Rb, txb, wb = H.track(b1, t_entry, side, sd, tp=TP_B, hold=HOLD_MIN)
                if sa != "closed" or sb != "closed":
                    continue
                R, tx, why = (Ra + Rb) / 2, max(txa, txb), wa + "/" + wb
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
