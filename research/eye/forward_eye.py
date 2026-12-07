# -*- coding: utf-8 -*-
"""
research/eye/forward_eye.py — 잠긴 y 가설을 '새 날짜(2026-09-23~)'에서만 돌려 본다 (판정 아님, 전진 시험 참고용, 2026-10-15)
  python research/eye/forward_eye.py y015_f1e_dblbottom_fail_short [--card]
 · harness.guard 로 잠금 확인. 규칙은 가설 파일 그대로. 기록(runs)에는 남기지 않는다.
 · 새 날짜가 15거래일 안팎이라 표본이 매우 작다 — 방향만 본다. (CLAUDE.md: 새 날짜 = 전진 시험 전용)
"""
import importlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests")); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402


def forward(name, period="new"):
    path = HERE.parent / "tests" / f"{name}.py"
    H.guard(str(path))
    m = importlib.import_module(name)
    by_day, days = H.data(period)
    days_all = H.all_days("SOXL")[1]
    tr, fn, skip, _ = m.run(by_day, days, days_all)
    mt = H.metrics(tr, days) if tr else {}
    base = H.metrics(H.base_trades(period), days)
    return days, tr, mt, base


if __name__ == "__main__":
    name = sys.argv[1]
    period = "old" if "--old" in sys.argv else "new"
    days, tr, mt, base = forward(name, period)
    line = f"{name} {'이전 해(old, 표본 밖)' if period == 'old' else '새 날짜'} {days[0]}~{days[-1]} ({len(days)}일): "
    line += (f"{mt['n']}회 승률 {mt['win']:.0%} 평균 {mt['mean']:+.2f}R 합계 {mt['sum']:+.1f}R" if tr else "0회")
    line += f" | ② {base.get('n', 0)}회 " + (f"승률 {base['win']:.0%} 평균 {base['mean']:+.2f}R" if base.get("n") else "")
    print(line)
    if "--card" in sys.argv:
        p = HERE.parent / "cards" / f"{name}.md"
        t = p.read_text(encoding="utf-8")
        tag, ttl = ("5g.", "이전 해 표본 밖 확인 (2024-10-04~2025-09-19, 가설 만들 때 안 쓴 기간, 참고 · 판정 아님)") if period == "old" else ("5d.", "새 날짜 전진 시험 (2026-09-23~, 참고 · 판정 아님)")
        sect = f"\n## {tag} {ttl}\n" + line + "\n"
        if f"\n## {tag}" in t:
            a = t.index(f"\n## {tag}"); b = t.index("\n## ", a + 5); t = t[:a] + sect + t[b:]
        else:
            b = t.index("\n## 6."); t = t[:b] + sect + t[b:]
        p.write_text(t, encoding="utf-8")
