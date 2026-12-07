# -*- coding: utf-8 -*-
"""
rescore_d.py — 이미 시험한 모든 가설(tests/h*.py, d*.py)을 트랙 D '돈 기준'으로 다시 채점해 순위를 낸다.
판정·기록은 하지 않는다(읽기 전용). 결과를 이미 본 가설들이므로 새 증거가 아니라 '현재 지형도'다.
  · 트랙 C(② 와 별개 매매) 가설은 ② 와 한 계좌로 합친 성적(H.combine)으로 본다.
사용: python3 research/rescore_d.py            (전부)
      python3 research/rescore_d.py h012 d001  (이름 일부로 골라서)
"""
import importlib.util
import sys
from pathlib import Path

RES = Path(__file__).resolve().parent
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402


def load(p):
    spec = importlib.util.spec_from_file_location(p.stem, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    pick = sys.argv[1:]
    by_day, days = H.data("full")
    base = H.base_trades("full")
    mb = H.metrics(base, days)
    files = sorted(list((RES / "tests").glob("h[0-9]*.py")) + list((RES / "tests").glob("d[0-9]*.py")))
    if pick:
        files = [f for f in files if any(k in f.stem for k in pick)]
    rows = []
    for f in files:
        try:
            m = load(f)
            if not hasattr(m, "run"):
                continue
            tr = m.run(by_day, days)
            if getattr(m, "TRACK", "") == "C":
                tr = H.combine(base, tr)
            mm = H.metrics(tr, days)
            if not mm.get("n"):
                rows.append((f.stem, None))
                continue
            ok = (mm["n"] >= H.D_TRADE_MULT * mb["n"] and mm["sum"] >= mb["sum"] and mm["win"] >= H.D_WIN_MIN
                  and mm["mean"] > 0 and (mm["mean_cost2"] != mm["mean_cost2"] or mm["mean_cost2"] > 0)
                  and mm["maxdd"] >= H.D_DD_MIN)
            rows.append((f.stem, dict(mm, ok=ok, kind=getattr(m, "TRACK", "A"))))
        except SystemExit as e:
            rows.append((f.stem, f"건너뜀: {e}"))
        except Exception as e:  # noqa: BLE001
            rows.append((f.stem, f"오류: {type(e).__name__}: {e}"))
    print(f"\n트랙 D 재채점 · full {days[0]}~{days[-1]} ({len(days)}일) · 기록 안 함")
    print(f"  {'② 기준선':<34}{mb['n']:>4}회 승률 {mb['win']:.0%} 평균 {mb['mean']:+.2f}R 합계 {mb['sum']:+6.1f}R "
          f"비용0.3% {mb['mean_cost2']:+.2f}R 낙폭 {mb['maxdd']:+.1f}R")
    good = sorted([r for r in rows if isinstance(r[1], dict)], key=lambda r: -r[1]["sum"])
    for name, x in good:
        c2 = "  n/a" if x["mean_cost2"] != x["mean_cost2"] else f"{x['mean_cost2']:+.2f}R"
        print(f"  {name:<34}{x['n']:>4}회 승률 {x['win']:.0%} 평균 {x['mean']:+.2f}R 합계 {x['sum']:+6.1f}R "
              f"비용0.3% {c2} 낙폭 {x['maxdd']:+.1f}R  {'★D통과' if x['ok'] else ''}{' (C+②)' if x['kind'] == 'C' else ''}")
    for name, x in rows:
        if not isinstance(x, dict):
            print(f"  {name:<34}{x if x else '0회'}")


if __name__ == "__main__":
    main()
