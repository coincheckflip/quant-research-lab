# -*- coding: utf-8 -*-
"""트랙 F 사후 견제 (판정 뒤 출력만, 가설을 만들거나 고치지 않음): 상위 3일 제외 · 롱/숏 · 시간대 · 월별.
사용: sh research/py.sh research/f_an.py f005_select_top1 [...]"""
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_wf as WF  # noqa: E402


def line(tr):
    if not tr:
        return "0회"
    R = [t["R"] for t in tr]
    return f"{len(R)}회 승률 {sum(r > 0 for r in R) / len(R):.0%} 평균 {st.mean(R):+.2f}R 합계 {sum(R):+.1f}R"


def analyze(tr):
    out = []
    byd = defaultdict(float)
    for t in tr:
        byd[t["date"]] += t["R"]
    top = sorted(byd, key=lambda d: -byd[d])[:3]
    out.append("상위 3일 제외: " + line([t for t in tr if t["date"] not in top]) + " (" + ", ".join(map(str, top)) + ")")
    out.append("롱: " + line([t for t in tr if t["side"] > 0]) + " · 숏: " + line([t for t in tr if t["side"] < 0]))
    b = defaultdict(list)
    for t in tr:
        h = t["t_in"].astimezone(__import__("soxl_monitor").ET).hour
        b["~10시" if h < 10 else "10~12시" if h < 12 else "12시~"].append(t)
    out.append("시간대: " + " | ".join(f"{k} {line(v)}" for k, v in sorted(b.items())))
    m = defaultdict(float)
    for t in tr:
        m[(t["date"].year, t["date"].month)] += t["R"]
    out.append("월별 합계: " + " ".join(f"{y}-{mm:02d}:{v:+.0f}" for (y, mm), v in sorted(m.items())))
    return out


if __name__ == "__main__":
    for n in sys.argv[1:]:
        sys.path.insert(0, str(WF.RES / "tests"))
        m = WF.load_module(n)
        print(f"[{n}]")
        for s in analyze(m.oos_trades()):
            print("  " + s)
