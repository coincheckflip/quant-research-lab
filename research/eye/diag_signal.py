# -*- coding: utf-8 -*-
"""
research/eye/diag_signal.py — 가설의 '신호 자체'가 방향을 맞추는지 (손절·익절·포지션 겹침 없이) 보는 참고용 진단 (2026-10-15)
  python research/eye/diag_signal.py yNNN_이름 [--card]      # --card 면 research/cards/yNNN_이름.md 에 5b 절로 붙인다
판정과 무관. 카드의 '왜 탈락'이 신호 방향 문제인지 손절·청산 구조 문제인지 가르려는 목적.
  · 신호 = 가설의 모든 조건을 통과한 (날, 5분봉, 방향). 같은 날 같은 방향 60분(12봉) 안의 중복은 첫 번째만 쓴다.
  · 진입 = 다음 1분봉 시가(가설과 같음). 수익률은 비용 전, 진입 방향 기준 %.
  · 비교 기준: 같은 시간대(T0~T1) 모든 후보 봉의 평균 (방향 무조건) — 신호가 평균보다 나은지 본다.
"""
import importlib
import statistics as st
import sys
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests"))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import eye_lib as E  # noqa: E402

M = H.M
HZ = (15, 30, 60, 120)


def fwd(ctx, i, side):
    t0 = ctx.t_entry(i)
    after = [b for b in ctx.b1 if b[0] >= t0]
    if not after or (after[0][0] - t0) >= timedelta(minutes=2):
        return None
    e = after[0][1]
    out = {}
    t_cls = ctx.t_entry(len(ctx.b5) - 1)
    for h in HZ:
        lim = min(t0 + timedelta(minutes=h), t_cls)
        seg = [b for b in after if b[0] < lim]
        if not seg or lim < t0 + timedelta(minutes=h) and h > 15 and False:
            continue
        out[h] = side * (seg[-1][4] / e - 1)
    seg = [b for b in after if b[0] < min(t0 + timedelta(minutes=120), t_cls)]
    for tag, lvl in (("h1", 0.01), ("h15", 0.015)):          # 운영자 채점식: +lvl 먼저(1) / -lvl 먼저(-1) / 120분 안 둘 다 안 닿음(0), 같은 분봉이면 손실
        res = 0
        for b in seg:
            up = (b[2] >= e * (1 + lvl)) if side > 0 else (b[3] <= e * (1 - lvl))
            dn = (b[3] <= e * (1 - lvl)) if side > 0 else (b[2] >= e * (1 + lvl))
            if dn:
                res = -1; break
            if up:
                res = 1; break
        out[tag] = res
    if seg:
        out["mfe"] = (max(b[2] for b in seg) / e - 1) if side > 0 else (1 - min(b[3] for b in seg) / e)
        out["mae"] = (min(b[3] for b in seg) / e - 1) if side > 0 else (1 - max(b[2] for b in seg) / e)
    return out


def diagnose(mod_name):
    m = importlib.import_module(mod_name)
    by_day, days = H.data("full")
    days_all = H.all_days("SOXL")[1]
    sig, base = [], []
    ex = getattr(m, "extra_feats", None)
    for d in days:
        ctx = E.DayCtx(by_day, days_all, d)
        last = {}
        for i in range(1, len(ctx.b5) - 1):
            b = ctx.b5[i]
            if not (m.T0 <= b["m"] <= m.T1):
                continue
            for side in m.SIDES:
                f = E.feats(ctx, i, side)
                if ex:
                    f.update(ex(ctx, i, side))
                ok = all((f.get(k, float("nan")) == f.get(k, float("nan"))) and m.OPS[op](f.get(k, float("nan")), thr)
                         for _, k, op, thr in m.CONDS)
                if i % 3 == 0:                           # 비교 기준은 3봉마다 표본(속도)
                    r0 = fwd(ctx, i, side)
                    if r0:
                        base.append(r0)
                if not ok:
                    continue
                if (side in last) and i - last[side] < 12:
                    continue
                r = fwd(ctx, i, side)
                if r:
                    last[side] = i
                    r["m"], r["d"], r["side"] = b["m"], d, side
                    sig.append(r)
    return sig, base


def fmt(sig, base):
    L = []
    mean = lambda xs: (st.mean(xs) if xs else float("nan"))
    L.append(f"독립 신호 {len(sig)}개 (롱 {sum(1 for s in sig if s['side'] > 0)} / 숏 {sum(1 for s in sig if s['side'] < 0)}) · 비교 기준(같은 시간대 모든 후보 봉) {len(base)}개")
    L.append("")
    L.append("| 보유 후 | 신호 평균 % | 신호 중앙 % | 신호 +인 비율 | 기준 평균 % | (비용 왕복 0.15% 필요) |")
    L.append("|---|---|---|---|---|---|")
    for h in HZ:
        a = [s[h] for s in sig if h in s]
        b = [s[h] for s in base if h in s]
        if not a:
            continue
        L.append(f"| {h}분 | {mean(a) * 100:+.3f} | {st.median(a) * 100:+.3f} | {sum(1 for x in a if x > 0) / len(a):.0%} | {mean(b) * 100:+.3f} | |")
    hit = lambda xs, tag, v: sum(1 for x in xs if x.get(tag) == v) / len(xs) if xs else float("nan")
    L.append("")
    L.append("운영자 채점식(진입가 ±1% 중 120분 안에 먼저 닿는 쪽, 같은 분봉이면 손실): "
             f"신호 적중 {hit(sig, 'h1', 1):.0%} / 실패 {hit(sig, 'h1', -1):.0%} / 미결 {hit(sig, 'h1', 0):.0%}  · 기준(무조건 진입) 적중 {hit(base, 'h1', 1):.0%} / 실패 {hit(base, 'h1', -1):.0%}"
             f"  ·  ±1.5%: 신호 적중 {hit(sig, 'h15', 1):.0%} / 실패 {hit(sig, 'h15', -1):.0%}, 기준 {hit(base, 'h15', 1):.0%}/{hit(base, 'h15', -1):.0%}")
    mf = [s["mfe"] for s in sig if "mfe" in s]
    ma = [s["mae"] for s in sig if "mae" in s]
    if mf:
        L.append("")
        L.append(f"120분 안 최대 유리 이동(MFE) 평균 {mean(mf) * 100:.2f}% · 중앙 {st.median(mf) * 100:.2f}% / 최대 불리 이동(MAE) 평균 {mean(ma) * 100:.2f}% · 중앙 {st.median(ma) * 100:.2f}%")
        L.append(f"→ 손절 1.5% 였다면 MAE ≤ −1.5% 인 신호 {sum(1 for x in ma if x <= -0.015) / len(ma):.0%}, 익절 3% 였다면 MFE ≥ 3% 인 신호 {sum(1 for x in mf if x >= 0.03) / len(mf):.0%}")
    return "\n".join(L)


def call_check(mod_name):
    """운영자 실제 진입 타점(my_calls.csv)에서 이 가설의 조건이 어디까지 맞는지. 데이터가 없는 타점은 표시만."""
    import csv
    from datetime import datetime
    from zoneinfo import ZoneInfo
    m = importlib.import_module(mod_name)
    KST = ZoneInfo("Asia/Seoul")
    by_day, days_all = H.all_days("SOXL")
    src = HERE / "my_calls.csv"
    ex = getattr(m, "extra_feats", None)
    L = ["| 운영자 타점 (KST) | 방향 | 결과 | 이 규칙 | 맞은 조건 / 떨어진 조건 (값 vs 문턱) |", "|---|---|---|---|---|"]
    n_pass = n_tot = 0
    for r in csv.DictReader(open(src, encoding="utf-8-sig")):
        call = (r.get("my_call") or "").strip()
        if not (r.get("date_kst") or "").startswith("20") or call.startswith(("오클릭", "조건부", "청산", "익절")):
            continue
        if not ("롱" in call or "숏" in call):
            continue
        side = 1 if "롱" in call else -1
        t = datetime.fromisoformat(f"{r['date_kst']} {r['time_kst']}").replace(tzinfo=KST).astimezone(M.ET)
        d, mm = t.date(), t.hour * 60 + t.minute
        tag = f"{r['date_kst'][5:]} {r['time_kst']}"
        res = (r.get("result") or "")[:30].replace("|", "/")
        if d not in by_day:
            L.append(f"| {tag} | {'롱' if side > 0 else '숏'} | {res} | (1분봉 없음) | |"); continue
        ctx = E.DayCtx(by_day, days_all if d in days_all else days_all + [d], d)
        i = (mm - M.OPEN_M) // 5 - 1
        if i < 1 or i >= len(ctx.b5):
            L.append(f"| {tag} | {'롱' if side > 0 else '숏'} | {res} | (정규장 밖) | |"); continue
        n_tot += 1
        if side not in m.SIDES:
            L.append(f"| {tag} | {'롱' if side > 0 else '숏'} | {res} | 이 가설은 이 방향을 안 봄 | |"); continue
        f = E.feats(ctx, i, side)
        if ex:
            f.update(ex(ctx, i, side))
        good, bad = [], []
        if not (m.T0 <= ctx.b5[i]["m"] <= m.T1):
            bad.append(f"신호 시각 {ctx.b5[i]['m']}분 (범위 {m.T0}~{m.T1})")
        for name, k, op, thr in m.CONDS:
            v = f.get(k, float("nan"))
            ok = v == v and m.OPS[op](v, thr)
            (good if ok else bad).append(f"{name}: {v:.4g} {op} {thr}" if v == v else f"{name}: 값 없음")
        ok_all = not bad
        n_pass += ok_all
        L.append(f"| {tag} | {'롱' if side > 0 else '숏'} | {res} | {'**통과**' if ok_all else '탈락'} | " + ("✓ " + " ; ".join(good) if good else "") + (" ✗ " + " ; ".join(bad) if bad else "") + " |")
    return f"운영자 실제 진입 타점 {n_tot}건 중 이 규칙이 잡은 것 {n_pass}건 (방향·1분봉 있는 것만)\n\n" + "\n".join(L)


def put_section(t, marker, title, body):
    sect = f"\n## {marker} {title}\n" + body + "\n"
    if f"## {marker}" in t:
        a = t.index(f"\n## {marker}")
        b = t.index("\n## ", a + 5)
        return t[:a] + sect + t[b:]
    b = t.index("\n## 6.")
    return t[:b] + sect + t[b:]


def main():
    name = sys.argv[1]
    text = fmt(*diagnose(name))
    print(text)
    chk = call_check(name)
    print(chk)
    if "--card" in sys.argv:
        p = HERE.parent / "cards" / f"{name}.md"
        t = p.read_text(encoding="utf-8")
        t = put_section(t, "5b.", "신호 자체의 방향성 (손절·익절 없이, 참고) — `eye/diag_signal.py`", text)
        t = put_section(t, "5c.", "운영자 실제 타점에서 이 규칙은? (참고)", chk)
        p.write_text(t, encoding="utf-8")
        print("카드에 붙임:", p)


if __name__ == "__main__":
    main()
