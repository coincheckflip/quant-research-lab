# -*- coding: utf-8 -*-
"""
research/eye/soxx_rescore.py — 가설의 신호(SOXL 5분봉에서 나온 것)를 SOXX 1분봉에서 'SOXX×3 근사'로 재채점 (CLAUDE.md: 통과 후보는 SOXX 로도 한 번)
  python research/eye/soxx_rescore.py yNNN_이름 [--card]
 · 같은 날·방향·진입 시각, 손절 폭 ÷3, 익절 ÷3, 비용 0.15% ÷3, 보유 시간 그대로. 꼭대기/특수 청산이 있는 매매는 제외.
"""
import importlib, statistics as st, sys
from datetime import timedelta
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests")); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import eye_lib as E  # noqa: E402


def run(name):
    m = importlib.import_module(name)
    by_day, days = H.data("full")
    days_all = H.all_days("SOXL")[1]
    tr, *_ = m.run(by_day, days, days_all)
    sx, _ = H.all_days("SOXX")
    tp, hold = getattr(m, "TP", 0.03) or 0.03, getattr(m, "HOLD", 120)
    res = []
    for x in tr:
        if x["why"] not in ("손절", "익절", "시간 청산", "장 끝") or x["date"] not in sx:
            continue
        ctx = E.DayCtx(by_day, days_all, x["date"])
        t0 = ctx.t_entry(x["m"] // 5)
        side, sd = x["side"], x["sd"] / 3
        after = [b for b in sx[x["date"]] if b[0] >= t0]
        if not after or (after[0][0] - t0) >= timedelta(minutes=2):
            continue
        e = after[0][1]; stop = e * (1 - side * sd); tgt = e * (1 + side * tp / 3); end = t0 + timedelta(minutes=hold); last = None; R = None
        for t, o, h, l, c, v in after:
            if t >= end:
                break
            last = c
            if (l <= stop) if side > 0 else (h >= stop):
                R = (-sd - H.COST / 3) / sd; break
            if (h >= tgt) if side > 0 else (l <= tgt):
                R = (tp / 3 - H.COST / 3) / sd; break
        if R is None and last:
            R = (side * (last / e - 1) - H.COST / 3) / sd
        if R is not None:
            res.append((x["R"], R))
    a, b = [r[0] for r in res], [r[1] for r in res]
    return (f"SOXX×3 근사 재채점 {len(res)}회: SOXL R 합 {sum(a):+.1f} 평균 {st.mean(a):+.2f} 승률 {sum(r > 0 for r in a) / len(a):.0%} → "
            f"SOXX R 합 {sum(b):+.1f} 평균 {st.mean(b):+.2f} 승률 {sum(r > 0 for r in b) / len(b):.0%}")


if __name__ == "__main__":
    txt = run(sys.argv[1])
    print(txt)
    if "--card" in sys.argv:
        p = HERE.parent / "cards" / f"{sys.argv[1]}.md"
        t = p.read_text(encoding="utf-8")
        sect = "\n## 5f. SOXX×3 근사 재채점 (참고) — `eye/soxx_rescore.py`\n" + txt + "\n"
        if "\n## 5f." in t:
            a = t.index("\n## 5f."); b = t.index("\n## ", a + 5); t = t[:a] + sect + t[b:]
        else:
            b = t.index("\n## 6."); t = t[:b] + sect + t[b:]
        p.write_text(t, encoding="utf-8")
