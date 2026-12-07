# -*- coding: utf-8 -*-
"""
x002_old_year — 아무 규칙도 만들 때 쓰지 않은 '과거 1년'(2024-10-01 ~ 2025-09-19)에서 ② · d001 · h012 를 한 번 시험
(설정 세션에서 직접 실행. 이 파일은 그 기간 데이터를 받기 전에 고정했다 — 2026-10-04 KST)

배경: ② 와 모든 후보는 2025-10-01 ~ 2026-09-22 데이터로 만들고 골랐다. 그보다 앞선 1년은 한 번도 안 봤다.
     토스 수집기로 그 1년 1분봉을 받을 수 있으면, 새 날짜 40거래일을 기다리지 않고 지금 판정할 수 있다.

[결과 보기 전에 고정한 판정]
  A. ② 의 우위가 남아 있나:   ② 1회 평균 R > 0 이면 '유지 근거', 그리고 t ≥ 2 이면 '강한 근거'.
                               평균 R ≤ 0 이면 '② 우위 의심' (실전 규모를 늘리지 말 것).
  B. d001 이 ② 보다 낫나:     d001 합계 R > ② 합계 R  그리고  d001 이 '새로 더한 매매'의 평균 R > 0  → 'd001 우세'
                               둘 중 하나라도 아니면 'd001 근거 없음'.
  C. h012 도 같은 방식으로 본다(참고, B 와 같은 기준).
  · 비용 0.15%, 규칙은 각 파일 그대로(값 수정 없음). 이 기간 판정은 한 번만 한다.
  · h048 은 코드 점검(손절 1.5% 하한 적용 여부)이 끝난 뒤에만, 같은 기준(B)으로 덧붙인다.
"""
import importlib.util
import statistics as st
import sys
from datetime import date
from pathlib import Path

RES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402

H.PERIODS["old"] = (date(2024, 10, 1), date(2025, 9, 19))


def load(name):
    p = RES / "tests" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def tstat(R):
    return st.mean(R) / (st.stdev(R) / len(R) ** 0.5) if len(R) > 1 and st.stdev(R) > 0 else float("nan")


def line(tag, tr, days):
    if not tr:
        return f"  {tag:<26}   0회"
    m = H.metrics(tr, days)
    return (f"  {tag:<26}{m['n']:>4}회  승률 {m['win']:.0%}  평균 {m['mean']:+.2f}R  합계 {m['sum']:+6.1f}R  t {m['t']:.1f}"
            f"  낙폭 {m['maxdd']:+.1f}R  | 앞 {m['h1_n']}회 {m['h1_mean']:+.2f}  뒤 {m['h2_n']}회 {m['h2_mean']:+.2f}")


def added(tr, base):
    k = {(t["date"], t["side"], t.get("m")) for t in base}
    return [t for t in tr if (t["date"], t["side"], t.get("m")) not in k]


def main(extra=()):
    by_day, days = H.data("old")
    if len(days) < 150:
        sys.exit(f"과거 1년 데이터가 부족합니다: {len(days)}일 ({days[0] if days else '-'} ~ {days[-1] if days else '-'}). "
                 "toss_soxl_collect.py --symbols SOXL --days 730 으로 받았는지 확인하세요.")
    base = H.base_trades("old")
    print(f"\n과거 1년 (아무 규칙도 안 본 기간) {days[0]} ~ {days[-1]} · {len(days)}거래일 · 비용 0.15%")
    print(line("②", base, days))
    Rb = [t["R"] for t in base]
    a = ("② 우위 의심" if st.mean(Rb) <= 0 else ("강한 근거" if tstat(Rb) >= 2 else "유지 근거"))
    print(f"   A 판정: {a}")
    bsum = sum(Rb)
    for name in ("d001_pc_union_tp3", "h012_pc_union_tp2") + tuple(extra):
        m = load(name)
        tr = m.run(by_day, days)
        ad = added(tr, base)
        print(line(name, tr, days))
        ok = sum(t["R"] for t in tr) > bsum and ad and st.mean([t["R"] for t in ad]) > 0
        adm = f"{st.mean([t['R'] for t in ad]):+.2f}R" if ad else "-"
        print(f"   새로 더한 매매 {len(ad)}회 평균 {adm} · 합계 차이 {sum(t['R'] for t in tr) - bsum:+.1f}R"
              f" → {'우세' if ok else '근거 없음'}")


if __name__ == "__main__":
    main(tuple(sys.argv[1:]))
