# -*- coding: utf-8 -*-
"""
research/eye/mc_eye.py — y 가설(들)과 ② 의 full 기간 매매를 '5,000만 원 도달 확률' 몬테카를로(tools/s_mc.py 의 sim)에 넣는다 (2026-10-15)
  python research/eye/mc_eye.py y021_f12c_pb_window_cleanwick y022_f12d_pb_window_plain
 · 매매 수익률 = R×손절폭 + 0.15%(harness 비용 되돌림) − 0.08%(운영자 실제 비용) → SOXL 기준 매매 수익률
 · 횟수 배수 k=1(지금 그대로)·2·4, 레버리지 L=1~4. 선택 편향·i.i.d. 가정 한계는 tools/s_mc.py 머리말 참조.
"""
import importlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests")); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "tools"))
import harness as H  # noqa: E402
import s_mc as S  # noqa: E402


def rets_of(trades):
    return [t["R"] * t["sd"] + H.COST - 0.0008 for t in trades]


def main():
    by_day, days = H.data("full")
    days_all = H.all_days("SOXL")[1]
    out = {"② (87회)": (rets_of(H.base_trades("full")), len(days))}
    for name in sys.argv[1:]:
        m = importlib.import_module(name)
        tr, *_ = m.run(by_day, days, days_all)
        out[f"{name.split('_')[0]} ({len(tr)}회)"] = (rets_of(tr), len(days))
    T = S.trading_days()
    print(f"남은 미국 거래일 {T}일 · 시작 {S.START_W:.0f}만 · 목표 {S.TARGET_W:.0f}만 · 칸 = 도달% / −50%이하% (10,000회)")
    print("| 규칙 | 평균 % | 횟수배수 | 1배 | 2배 | 3배 | 4배 |\n|---|---|---|---|---|---|---|")
    for nm, (r, nd) in out.items():
        import statistics as st
        for k in (1, 2, 4):
            cells = []
            for L in (1, 2, 3, 4):
                a, b, med = S.sim(r, len(r) / nd, k, L)
                cells.append(f"{a:.1%} / {b:.1%}")
            print(f"| {nm} | {st.mean(r) * 100:+.2f} | ×{k} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
