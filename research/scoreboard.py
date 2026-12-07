# -*- coding: utf-8 -*-
"""
scoreboard.py — '새 날짜'(2026-09-23 ~, 규칙을 정할 때 안 쓴 날) 성적판. 진짜 판정은 여기서 한다.
② 와 후보 규칙들을 같은 새 날짜에 돌려 나란히 보여 준다. 판정·기록은 하지 않는다(읽기 전용).

후보 목록: research/scoreboard_list.txt (한 줄에 가설 파일 이름 하나, # 은 주석). 없으면 d001·h012.
규칙: 이 표의 숫자를 보고 가설을 새로 만들거나 고치지 않는다 (새 날짜는 판정용으로만 쓴다).
사용: python3 research/scoreboard.py
"""
import importlib.util
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(__file__).resolve().parent
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402

DEFAULT = ["d001_pc_union_tp3", "h012_pc_union_tp2"]


def load(name):
    p = RES / "tests" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def names():
    f = RES / "scoreboard_list.txt"
    if not f.exists():
        return DEFAULT
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if line:
            out.append(line)
    return out or DEFAULT


def line(tag, tr, base_sum=None):
    R = [t["R"] for t in tr]
    if not R:
        return f"  {tag:<26}   0회"
    s = (f"  {tag:<26}{len(R):>4}회  승률 {sum(r > 0 for r in R) / len(R):>4.0%}  평균 {st.mean(R):+.2f}R  "
         f"합계 {sum(R):+6.1f}R")
    if base_sum is not None:
        s += f"  (② 대비 {sum(R) - base_sum:+.1f}R)"
    return s


def main():
    by_day, days = H.data("new")
    print(f"\n새 날짜 성적판 · {H.PERIODS['new'][0]} ~ (데이터 끝: {days[-1] if days else '없음'}) · {len(days)}거래일 · 비용 0.15%")
    if not days:
        print("  아직 새 날짜 데이터가 없습니다. PC 에서 수집기를 돌려 저장소에 올리세요.")
        return
    base = H.base_trades("new")
    bsum = sum(t["R"] for t in base)
    print(line("② (현재 실전 규칙)", base))
    rows = {"②": base}
    for n in names():
        try:
            m = load(n)
            tr = m.run(by_day, days)
            if getattr(m, "TRACK", "") == "C":
                tr = H.combine(base, tr)
            rows[n] = tr
            print(line(n, tr, bsum))
        except Exception as e:  # noqa: BLE001
            print(f"  {n:<26}오류: {type(e).__name__}: {e}")
    # 주별 누적
    wk = defaultdict(lambda: defaultdict(float))
    for n, tr in rows.items():
        for t in tr:
            wk[t["date"].isocalendar()[:2]][n] += t["R"]
    if wk:
        print("\n  주별 합계 R:  " + "  ".join(n[:10] for n in rows))
        for k in sorted(wk):
            print(f"  {k[0]}-W{k[1]:02d}      " + "  ".join(f"{wk[k][n]:+9.1f}" for n in rows))
    if len(days) < 40:
        print(f"\n  ※ 새 날짜가 {len(days)}일뿐입니다. 40거래일(약 2달) 전에는 차이 대부분이 우연입니다 — 판단은 그 뒤에.")


if __name__ == "__main__":
    main()
