# -*- coding: utf-8 -*-
"""research/h_new.py — 트랙 H 후보의 '새 날짜'(2026-09-23~) 성적 (읽기 전용, 판정·기록 안 함).
scoreboard.py 는 비용 0.15%·run() 인터페이스라 트랙 H(지정가·0.08%)를 못 돌려서 따로 만든 것. 이 숫자로 가설을 만들거나 고치지 않는다.
사용: sh research/py.sh research/h_new.py [가설파일이름 ...]   (없으면 기본 목록)"""
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H   # noqa: E402
import lib_h as LH    # noqa: E402
import h_an           # noqa: E402

DEFAULT = ["h121_pb_allday_limit", "h113_pb_limit2", "h118_d001_limit"]


def line(tag, R):
    if not R:
        return f"  {tag:<26}   0회"
    return f"  {tag:<26}{len(R):>4}회  승률 {sum(r > 0 for r in R) / len(R):>4.0%}  평균 {st.mean(R):+.2f}R  합계 {sum(R):+6.1f}R"


def main(names):
    by, days = H.data("new")
    print(f"\n트랙 H 새 날짜 성적 · {H.PERIODS['new'][0]} ~ (데이터 끝: {days[-1] if days else '없음'}) · {len(days)}거래일 · 비용 0.08%")
    if not days:
        print("  아직 새 날짜 데이터가 없습니다.")
        return
    base = [LH.R_at_cost(t, LH.COST_H) for t in H.base_trades("new")]
    print(line("② (같은 비용 0.08%)", base))
    for n in names:
        m = h_an.load(n)
        tr = []
        for d in days:
            r = m.day_trades(by, d)
            if r:
                tr += r if isinstance(r, list) else [r]
        print(line(n, [t["R"] for t in tr]))
        for t in tr:
            print(f"      {t['date']} {'롱' if t['side'] > 0 else '숏'} {t['why']} {t['R']:+.2f}R")


if __name__ == "__main__":
    main(sys.argv[1:] or DEFAULT)
