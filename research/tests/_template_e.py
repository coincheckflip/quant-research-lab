# -*- coding: utf-8 -*-
"""
eNNN_name — (한 줄 설명)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): (queue_e.md 의 계열 이름 그대로)
  규칙 (말로 먼저): 언제 · 어떤 레벨/지표가 · 어떻게 되면 · 어느 방향으로 진입 · 손절 어디 · 익절 어디 · 언제 청산
  값의 출처: (교과서/흔히 쓰는 값 — 예: MACD 12·26·9, 볼린저 20·2, ORB 15분. 결과 보고 고른 값이 아님)
  왜 통할 것 같은가:
  왜 안 통할 것 같은가:
  같은 계열 몇 번째인가: (1번째 = 교과서 그대로 / 2·3번째 = 앞 판정에서 '무엇을 왜' 하나만 바꿈)

트랙 E. 실행
  sh research/py.sh research/tests/eNNN_name.py --period smoke    # 잠그기 전 오류 확인 (판정 없음)
  python3 research/harness.py lock research/tests/eNNN_name.py "설명"
  sh research/py.sh research/tests/eNNN_name.py                   # 판정 (한 번만): full + 과거 1년 참고
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H  # noqa: E402
import lib_ta as T   # noqa: E402

FAMILY = "계열 이름"

# ── 고정 값 ────────────────────────────────────────────
WIN_A, WIN_B = 15, 330     # 신호 볼 시간 (정규장 시작부터 분: 15 = 09:45, 330 = 15:00)
HOLD = 120                 # 최대 보유 분 (15:55 강제 청산)
MAX_PER_DAY = 1
# ─────────────────────────────────────────────────────


def day_trades(by_day, days_all, d):
    """그날 매매 목록. 완성된 봉까지만 보고, 진입은 다음 봉 시작."""
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        # 예시 자리: 신호 조건을 여기에 — side = +1(롱) / -1(숏), 손절 가격, 익절
        side, stop = None, None
        if side is None:
            continue
        busy = out[-1]["t_out"] if out else None
        m_in = b["m"] + 5
        if busy is not None and T.t_utc(d, m_in) < busy:
            continue
        t = T.trade(b1, d, m_in, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
        if t:
            out.append(t)
    return out


def run(by_day, days):
    days_all = sorted(by_day)
    tr = []
    for d in days:
        tr += day_trades(by_day, days_all, d)
    return tr


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="full", choices=["smoke", "full"])
    a = ap.parse_args()
    if a.period == "smoke":
        by_day, days = H.data("smoke")
        tr = run(by_day, days)
        print(f"smoke {len(days)}일 {len(tr)}회", [(str(t['date']), t['side'], t['why'], round(t['R'], 2)) for t in tr])
    else:
        H.guard(__file__)
        by_day, days = H.data("full")
        _, days_old = H.data("old")
        H.judge_e(__file__, run(by_day, days), run(by_day, days_old), family=FAMILY)
