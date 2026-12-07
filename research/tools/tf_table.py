# -*- coding: utf-8 -*-
"""tf_table.py — 트랙 TF 결과 집계: 규칙 × 봉 크기 표(앞/뒤/새), 형식 통과 판정, 이웃 두 봉 크기 규칙. 판정 숫자는 tf_lab.py 머리말 그대로(앞·뒤 평균>0, 각 20회+, 각 기간 무작위 방향 95선 위).
이웃 두 봉 크기(5-15, 15-60, 60-240) 모두 형식 통과 + 두 칸 모두 롱/숏 다수 방향이 같을 때만 '후보'."""
import json
from datetime import date
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
S = ROOT / "research/s_out"
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
def per(d): return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")
rng = np.random.default_rng(99)
ND = {}
def cellj(tr):
    """tr = [(date_str, side, ret, alt)]"""
    res = {}
    for p in ("앞", "뒤", "새"):
        x = [t for t in tr if per(date.fromisoformat(t[0])) == p]; n = len(x)
        if not n: res[p] = dict(n=0); continue
        v = np.array([t[2] for t in x]); al = np.array([[t[2], t[3] if t[3] is not None else t[2]] for t in x])
        r = dict(n=n, win=float((v > 0).mean()), mean=float(v.mean()), longs=int(sum(1 for t in x if t[1] > 0)))
        if n >= 5:
            sel = rng.integers(0, 2, (2000, n)); mm = al[np.arange(n), sel].mean(1); r["p95"] = float(np.percentile(mm, 95)); r["above"] = bool(v.mean() > r["p95"])
        res[p] = r
    res["formal"] = all(res[p].get("n", 0) >= 20 and res[p].get("mean", -1) > 0 and res[p].get("above", False) for p in ("앞", "뒤"))
    tot_l = sum(res[p].get("longs", 0) for p in ("앞", "뒤")); tot_n = sum(res[p].get("n", 0) for p in ("앞", "뒤"))
    res["side"] = "롱" if tot_n and tot_l / tot_n > 0.5 else "숏"
    return res
TS = (5, 15, 60, 240)
out = {}
for mode in ("soxl", "soxx"):
    tfj = json.load(open(S / f"tf_lab_{mode}.json"))
    for key in ("②", "②w", "E2-4 TP3", "E2-4 TP5", "E2-4 HV"):
        for T in TS:
            k = f"{key}|{T}"
            if k in tfj: out[(mode, key, T)] = tfj[k] | {"side": "롱/숏"}
    for r in ("P1", "P2", "P3", "P4", "P5"):
        for T in TS:
            j = json.load(open(S / f"pbd_trades_{mode}_T{T}_K2.5_T{T}.json"))
            out[(mode, r, T)] = cellj([tuple(t) for t in j[r]])
for T in TS:
    j = json.load(open(S / f"w2_T{T}.json"))
    tr = [(t[0], t[1], t[2], a) for t, a in zip(j["w2"], j["alt"])]
    c = cellj(tr)
    for mode in ("soxl", "soxx"): out[(mode, "W2", T)] = c
rules = ["②", "②w", "E2-4 TP3", "E2-4 TP5", "E2-4 HV", "P1", "P2", "P3", "P4", "P5", "W2"]
def fmt(c):
    if not c or c.get("앞", {}).get("n", 0) + c.get("뒤", {}).get("n", 0) == 0: return "—"
    f = lambda p: (f"{c[p]['n']}회 {c[p]['mean']*100:+.2f}%" if c[p].get("n") else "0회")
    return f"{f('앞')} / {f('뒤')}" + (" ★" if c.get("formal") else "")
lines = []
for mode in ("soxx", "soxl"):
    lines.append(f"\n### {mode.upper()} 기준 (칸 = 앞 n회 매매당 / 뒤 n회 매매당, ★ = 형식 통과)\n")
    lines.append("| 규칙 | 5분 | 15분 | 1시간 | 4시간 |"); lines.append("|---|---|---|---|---|")
    for r in rules:
        lines.append(f"| {r} | " + " | ".join(fmt(out.get((mode, r, T))) for T in TS) + " |")
    lines.append("\n이웃 규칙 판정:")
    for r in rules:
        flags = [out.get((mode, r, T), {}).get("formal", False) for T in TS]
        pairs = [(TS[i], TS[i + 1]) for i in range(3) if flags[i] and flags[i + 1] and out[(mode, r, TS[i])]["side"] == out[(mode, r, TS[i + 1])]["side"]]
        lines.append(f"- {r}: 형식 통과 봉 크기 {[T for T, f in zip(TS, flags) if f]} → 이웃 쌍 {pairs if pairs else '없음'}")
print("\n".join(lines))
open(S / "tf_table.md", "w", encoding="utf-8").write("\n".join(lines))
json.dump({f"{k[0]}|{k[1]}|{k[2]}": v for k, v in out.items()}, open(S / "tf_all.json", "w"), default=float)
