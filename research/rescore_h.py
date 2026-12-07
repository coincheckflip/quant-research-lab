# -*- coding: utf-8 -*-
"""rescore_h.py — 2026-10-05 사용자 결정(앞 구간 성적은 고지만, 거르는 기준에서 뺌) 이전에 판정된 트랙 H 기록을
새 기준으로 다시 채점한다(다시 돌리지 않음, 기록도 바꾸지 않음). 사용: python3 research/rescore_h.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402

KEY = "앞(2025-04~09)·뒤(2025-10~) 모두 합계 > 0"
rows = [x for x in H._all("runs") if x.get("track") == "H"]
print(f"트랙 H 기록 {len(rows)}개 — 새 기준(앞 구간 조건 제외) 재채점")
for x in sorted(rows, key=lambda r: r["id"]):
    c = {k: v for k, v in x["checks"].items() if k != KEY}
    new = "통과" if all(c.values()) else "불통과"
    m, f = x["m"], x.get("m_front", {})
    miss = [k for k, v in c.items() if not v]
    print(f"  {x['id']:<34} 옛 {x['verdict']:<3} → 새 {new:<3} | {m.get('n', 0)}회 합계 {m.get('sum', 0):+.1f}R"
          f" 낙폭 {m.get('maxdd', 0):+.1f}R | 앞 구간 {f.get('sum', 0):+.1f}R (고지)" + (f" | 못 넘은 것: {', '.join(miss)}" if miss else ""))
