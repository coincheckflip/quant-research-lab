# -*- coding: utf-8 -*-
"""트랙 G 사후 견제(판정 아님): python3 g_an.py g001_noise_area ... — 상위 3일 뺀 합계·롱/숏·시간대별. oos 매매를 다시 계산(판정 기록은 건드리지 않음)."""
import importlib.util
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(__file__).resolve().parent
sys.path.insert(0, str(RES))
sys.path.insert(0, str(RES / "tests"))
import g_common as G  # noqa: E402
import harness as H   # noqa: E402


def load(name):
    p = RES / "tests" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def summ(x):
    if not x:
        return "0회"
    R = [t["R"] for t in x]
    return f"{len(R)}회 평균 {st.mean(R):+.2f}R 합계 {sum(R):+.1f}R"


for name in sys.argv[1:]:
    m = load(name)
    tr = G.run_oos(m.day_trades)
    byd = defaultdict(float)
    for t in tr:
        byd[t["date"]] += t["R"]
    top3 = sorted(byd.values(), reverse=True)[:3]
    print(f"[{name}] 전체 {summ(tr)} · 상위3일({sum(top3):+.1f}R) 뺀 합계 {sum(t['R'] for t in tr) - sum(top3):+.1f}R")
    print("   롱", summ([t for t in tr if t["side"] > 0]), "| 숏", summ([t for t in tr if t["side"] < 0]))
    for a, b, lab in [(0, 30, "09:30~10:00"), (30, 90, "10:00~11:00"), (90, 150, "11:00~12:00"), (150, 240, "12:00~13:30"), (240, 400, "13:30~")]:
        print("   진입", lab, summ([t for t in tr if a <= t["m"] < b]))
    print("   청산사유", {w: sum(1 for t in tr if t["why"] == w) for w in {t["why"] for t in tr}})
