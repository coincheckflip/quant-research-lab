# -*- coding: utf-8 -*-
"""
research/eye/added_edge.py — 가설의 매매를 ② 와 같은 신호 / ② 에 없던 추가 매매로 나눠 본다 (트랙 D 의 '채우기 통과' 허점 점검, 2026-10-15)
  python research/eye/added_edge.py yNNN_이름 [--card]
 · '같은' = (날짜, 방향, 신호 봉 분) 이 ② 매매와 같은 것. 추가 매매의 평균 R ≥ +0.10 이면 '스스로 엣지 있음'(비용 후) 으로 본다.
"""
import importlib, statistics as st, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests")); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402


def analyze(name):
    m = importlib.import_module(name)
    by_day, days = H.data("full")
    tr, *_ = m.run(by_day, days, H.all_days("SOXL")[1])
    base = H.base_trades("full")
    key = lambda t: (t["date"], t["side"], t["m"])
    bs = {key(t) for t in base}
    same = [t for t in tr if key(t) in bs]
    add = [t for t in tr if key(t) not in bs]
    f = lambda x: (f"{len(x)}회 합 {sum(t['R'] for t in x):+.1f}R 평균 {st.mean(t['R'] for t in x):+.2f}R 승률 {sum(t['R'] > 0 for t in x) / len(x):.0%}" if x else "0회")
    miss = len(bs - {key(t) for t in tr})
    verdict = "추가 매매에 스스로 엣지 있음(평균 ≥ +0.10R)" if add and st.mean(t["R"] for t in add) >= 0.10 and len(add) >= 15 else "추가 매매에 뚜렷한 엣지 없음(채우기 가능성)" if add else "추가 매매 없음"
    return f"전체 {len(tr)}회 = ② 와 같은 신호 {f(same)} (② 87회 중 {miss}회는 빠짐) + ② 에 없던 추가 {f(add)} → {verdict}"


if __name__ == "__main__":
    txt = analyze(sys.argv[1])
    print(txt)
    if "--card" in sys.argv:
        p = HERE.parent / "cards" / f"{sys.argv[1]}.md"
        t = p.read_text(encoding="utf-8")
        sect = "\n## 5e. ② 와 같은 신호 vs 추가 매매 (채우기 통과 점검, 참고) — `eye/added_edge.py`\n" + txt + "\n"
        if "\n## 5e." in t:
            a = t.index("\n## 5e."); b = t.index("\n## ", a + 5); t = t[:a] + sect + t[b:]
        else:
            b = t.index("\n## 6."); t = t[:b] + sect + t[b:]
        p.write_text(t, encoding="utf-8")
