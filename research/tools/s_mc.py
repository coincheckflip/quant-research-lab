# -*- coding: utf-8 -*-
"""s_mc.py — '5,000만 원 도달 확률' 몬테카를로 (CLAUDE.md 보고서 규칙, 2026-10-13 사용자 지시). 모든 보고서 맨 위 한 줄의 출처.
[고정] 시작 2,200만 원 · 기한 2027-02-26 · 시작일 2026-10-14 · 미국 거래일만(휴장: 11/26·12/25·1/1·1/18·2/15) · 10,000회.
 매매 = 그 규칙의 지금까지 (앞+뒤+새) 매매 수익률을 복원추출(i.i.d.). 매매 수 ~ 푸아송(규칙의 거래일당 신호 수 × 배수 k). 계좌 = 매매마다 ×(1 + L × 매매수익률), 0 아래는 0.
 L = 레버리지 1·2·3·4 (매매수익률은 이미 SOXL 기준·비용 0.08% 반영 → 계좌 수익 = L × 수익률). 도달 = 마지막 자산 ≥ 5,000만 원. 파산 근접 = 경로 중 한 번이라도 자산 ≤ 1,100만 원(−50%).
 k = 매매 횟수 배수(×1 지금 규칙 그대로 / ×2 / ×4: '같은 엣지를 가진 신호가 2~4배 더 있다면' — 엣지가 있다는 가정이라 낙관적 상한. 비용만 곱해지는 경우는 엣지 0 행으로 확인).
 한계(보고서에 같이 적을 것): 규칙들은 많은 후보 중 골라서 표본 안 성적이 부풀었을 수 있음(선택 편향), 매매 사이 독립 가정, 조합은 같은 날 겹침을 무시.
 'ZERO' 행 = 같은 분포에서 평균만 0 으로 뺀 대조(= 엣지 없이 횟수만 늘린 경우). 'TARGET' 행 = 같은 분산에 평균 +1.0%/매매 (목표선이 이뤄질 때 필요한 수준).
사용: own_lab_s.py <soxl|soxx> tools/s_mc.py  → research/s_out/mc/rules_<mode>.json 갱신 후 표 출력. 새 규칙은 add_rule(mode, name, 수익률 배열, 거래일 수) 로 추가.
"""
import json, os, sys, runpy, io, contextlib
from datetime import date, timedelta
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MC = ROOT / "research" / "s_out" / "mc"
HOL = {date(2026, 11, 26), date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15)}
START, END = date(2026, 10, 14), date(2027, 2, 26)
START_W, TARGET_W = 2200.0, 5000.0


def trading_days():
    d, n = START, 0
    while d <= END:
        if d.weekday() < 5 and d not in HOL:
            n += 1
        d += timedelta(days=1)
    return n


def add_rule(mode, name, rets, ndays, path=None):
    p = Path(path) if path else MC / f"rules_{mode}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    d = json.load(open(p)) if p.exists() else {}
    d[name] = {"r": [float(x) for x in rets], "days": int(ndays)}
    json.dump(d, open(p, "w"))


def sim(r, rate, k, L, n=10000, seed=7):
    rng = np.random.default_rng(seed)
    r = np.asarray(r, float)
    T = trading_days()
    cnt = rng.poisson(rate * k * T, n)
    mx = int(cnt.max()) if n else 0
    if mx == 0:
        return 0.0, 0.0, START_W
    x = rng.choice(r, (n, mx))
    f = np.maximum(0.0, 1 + L * x)
    f[np.arange(mx)[None, :] >= cnt[:, None]] = 1.0          # 이 시행의 매매 수 넘는 칸은 쉼
    path = START_W * np.cumprod(f, axis=1)
    fin = path[:, -1]
    low = np.minimum(path.min(axis=1), START_W)
    return float((fin >= TARGET_W).mean()), float((low <= START_W * 0.5).mean()), float(np.median(fin))


def table(rules, ks=(1, 2, 4), Ls=(1, 2, 3, 4), n=10000):
    T = trading_days()
    out = [f"남은 미국 거래일 {T}일 (2026-10-14~2027-02-26). 칸 = 도달% / −50%이하% (자산 중앙값 만원)", "",
           "| 규칙 (매매 수·매매당 평균·하루 신호) | 횟수 | 1배 | 2배 | 3배 | 4배 |", "|---|---|---|---|---|---|"]
    for nm, v in rules.items():
        r = np.array(v["r"]); rate = len(r) / v["days"]
        variants = [(nm, r)]
        if not nm.startswith(("ZERO", "TARGET")):
            variants += [(f"ZERO·{nm}", r - r.mean()), (f"TARGET·{nm}", r - r.mean() + 0.01)]
        for vn, rr in variants:
            for k in ks:
                cells = []
                for L in Ls:
                    h, b, med = sim(rr, rate, k, L, n)
                    cells.append(f"{h:.1%} / {b:.0%} ({med:,.0f})")
                out.append(f"| {vn} ({len(r)}회·{rr.mean()*100:+.2f}%·{rate:.2f}/일) | ×{k} (평균 {rate*k*T:.0f}회) | " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    mode = os.environ.get("S_MODE", "soxl")
    if os.environ.get("S_ONLY"):        # 이미 저장된 규칙만 표로 (S_ONLY=이름1;이름2)
        rules = json.load(open(MC / f"rules_{mode}.json"))
        keep = os.environ["S_ONLY"].split(";")
        print(table({k: v for k, v in rules.items() if k in keep}))
        return
    with contextlib.redirect_stdout(io.StringIO()):
        g = runpy.run_path(str(ROOT / "research/tools/n_forward.py"), run_name="__nf__")
        pb = runpy.run_path(str(ROOT / "research/tools/s_pb.py"), run_name="__pb__")
    nd = len(g["days"]) - 20
    add_rule(mode, "W5 (IEF오전− & 5일하락)", g["r"], nd)
    add_rule(mode, "W6 (TLT오전−)", g["r6"], nd)
    add_rule(mode, "W7 (BondZ−)", g["r7"], nd)
    pr = [x[2] for x in pb["rows"]]
    add_rule(mode, "② PB2 (TP3_120)", pr, len(pb["days"]) - 20)
    rules = json.load(open(MC / f"rules_{mode}.json"))
    print(table(rules))


if __name__ == "__main__":
    main()
