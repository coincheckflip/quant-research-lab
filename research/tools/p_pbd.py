# -*- coding: utf-8 -*-
"""p_pbd.py — 트랙 P: PBD 셋업(패트릭 닐) P1~P5. 숫자는 queue_m.md '트랙 P' 절 그대로(결과 보기 전 고정, 2026-10-13).
15분봉(정규장만, 날을 넘겨 이어 계산), ATR14 = 15분봉 TR 14개 단순평균(TR 은 직전 봉 종가 포함, 날 경계 포함).
 Push: 연속 4봉 [i-3..i] 순이동 |c[i]-o[i-3]| ≥ K×ATR[i-4](push 시작 전 값, K=2.5). 방향=부호, S=o[i-3], 크기=|순이동|. 처음 맞는 i 가 push 끝 p.
 Range: p+1..p+6 의 (최고−최저) ≤ 0.5×크기 → 박스 H·L = 그 6봉 고저. 이후 봉은 종가가 [L,H] 안이면 H·L 을 그 봉 고저로 넓힘(꼬리 포함), 종가가 밖이면 '이탈 확정'(그 봉 e). p+40 까지 이탈 없으면 박스 소멸.
 가짜 이탈: 이탈 봉 뒤 3봉(e+1..e+3) 안에 종가가 이탈 직전 박스 안으로 복귀한 첫 봉 r. 진입 = r 다음 봉 시가.
 P1: push 반대 방향 가짜 이탈 → push 방향 진입, 손절 이탈 극값(e..r) ∓0.1×ATR, 목표 박스 반대편 ± 박스폭×1.0.
 P2: push 방향 이탈 확정 → e+1 시가 진입, 손절 박스 중간, 목표 진입가 ± 크기×0.5.
 P3: push 방향 가짜 이탈 → 반대 진입, 손절 이탈 극값 ±0.1×ATR, 목표 S.
 P4: push 반대 방향 이탈 확정 후 e+1..e+8 중 처음 경계 0.2×ATR 안까지 되돌림 터치(봉 고/저가) + 종가는 아직 박스 밖 → 다음 봉 시가에 이탈 방향 진입, 손절 박스 중간, 목표 S. (그 전에 종가가 박스 안으로 돌아오면 P4 포기)
 P5: 박스 폭 ≥ 1.5×ATR, 이탈 전 봉(p+7 이후)이 직전 박스 상단 −0.2×ATR 이상 터치+종가 상단 이하 → 다음 봉 시가 숏 / 하단 대칭 롱, 손절 경계 밖 0.3×ATR, 목표 반대 경계.
 ATR 은 모두 ATR[p-4](push 직전 값)로 고정.
[정의가 비어 있어 결과 보기 전에 더한 것] 진입 봉 시작 09:30~15:00 ET(같은 날), 최대 보유 16봉(240분)·15:55 ET 강제 청산(모든 P 공통), 규칙마다 독립 계산·동시 1포지션(포지션 있는 동안 신호 건너뜀), 1분봉으로 손절·익절 판정(같은 분 둘 다면 손절), 박스 하나당 규칙별 최대 1회(P5 만 여러 번).
 비용: 데이터 모드에 따라 SOXL 실제 / SOXX×3 합성(own_lab_s.py), 왕복 0.08%.
변형(결과 보기 전, 계열 3번): K=2.0 → 이름 뒤 'a', K=3.0 → 'b'. 사용: own_lab_s.py <soxl|soxx> p_pbd.py [K]
무작위 기준선: 각 매매 같은 진입 시각·같은 손절·목표 거리에서 방향만 동전(2000회) — 롱형/숏형 결과를 둘 다 미리 계산.
"""
import sys, json
from datetime import date
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import own_lab as L0

MODE = sys.argv[2] if len(sys.argv) > 2 else 'x'
K = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5
SUF = {2.5: "", 2.0: "a", 3.0: "b"}[K]
NB, MBOX, RNGF, MAXB, PADS, PPW, TOUCH, PPPAD, HOLD = 4, 6, 0.5, 40, 0.1, 1.5, 0.2, 0.3, 16
COST = 0.0008; EOD = 385; LASTSTART = 330     # 15:00 ET = 분 330
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)

days = L0.load()
# 15분봉
bo, bh, bl, bc, bm, bd = [], [], [], [], [], []
for di, x in enumerate(days):
    m = x["m"]; g = m // 15
    for k in np.unique(g):
        s = np.flatnonzero(g == k)
        bo.append(x["o"][s[0]]); bh.append(x["h"][s].max()); bl.append(x["l"][s].min()); bc.append(x["c"][s[-1]]); bm.append(int(k * 15)); bd.append(di)
bo, bh, bl, bc, bm, bd = map(np.array, (bo, bh, bl, bc, bm, bd))
n = len(bc)
tr = np.maximum.reduce([bh - bl, np.abs(bh - np.r_[bc[0], bc[:-1]]), np.abs(bl - np.r_[bc[0], bc[:-1]])]); tr[0] = bh[0] - bl[0]
atr = np.full(n, np.nan)
cs = np.cumsum(tr)
for i in range(13, n):
    atr[i] = (cs[i] - (cs[i - 14] if i >= 14 else 0)) / 14


def entry_ok(k):          # k = 신호 봉. 다음 봉 k+1 이 같은 날, 시작 ≤ 15:00
    return k + 1 < n and bd[k + 1] == bd[k] and bm[k + 1] <= LASTSTART


def sim_path(di, m0, s, stp, tgt):
    """진입 분 m0(15분봉 시작) 시가 진입 → (수익률, 진입가, 손절거리비) 또는 None"""
    x = days[di]; m = x["m"]
    j = int(np.searchsorted(m, m0))
    if j >= len(m) or m[j] != m0:
        return None
    e = x["o"][j]
    if s > 0 and not (stp < e < tgt): return None
    if s < 0 and not (tgt < e < stp): return None
    t_end = min(m0 + HOLD * 15, EOD)
    for q in range(j, len(m)):
        if m[q] >= t_end:
            px = x["o"][q]; break
        lo, hi = x["l"][q], x["h"][q]
        if (lo <= stp) if s > 0 else (hi >= stp):
            px = stp if q == j else (min(x["o"][q], stp) if s > 0 else max(x["o"][q], stp)); break
        if (hi >= tgt) if s > 0 else (lo <= tgt):
            px = tgt; break
    else:
        px = x["c"][-1]
    return s * (px / e - 1) - COST, e, (int(m[q]) if q < len(m) else EOD)


RULES = ("P1", "P2", "P3", "P4", "P5")
sig = {r: [] for r in RULES}       # (bar k, side, stop, target) — 진입 봉 k+1


def add(r, k, s, stp, tgt):
    if entry_ok(k):
        sig[r].append((k + 1, s, stp, tgt))


i = NB + 14
while i < n:
    a = atr[i - NB]
    if not np.isfinite(a):
        i += 1; continue
    net = bc[i] - bo[i - NB + 1]
    if abs(net) < K * a:
        i += 1; continue
    p, size, pdir, S = i, abs(net), (1 if net > 0 else -1), bo[i - NB + 1]
    if p + MBOX >= n:
        break
    rng = bh[p + 1:p + 1 + MBOX].max() - bl[p + 1:p + 1 + MBOX].min()
    if rng > RNGF * size:
        i += 1; continue
    H, Lw = bh[p + 1:p + 1 + MBOX].max(), bl[p + 1:p + 1 + MBOX].min()
    wide = (H - Lw) >= PPW * a
    e = None
    for k in range(p + 1 + MBOX, min(p + MAXB + 1, n)):
        if bc[k] > H or bc[k] < Lw:
            e = k; break
        # P5: 이탈 전 봉 — 직전 박스 경계 기준 터치
        if wide:
            if bh[k] >= H - TOUCH * a and bc[k] <= H:
                add("P5", k, -1, H + PPPAD * a, Lw)
            elif bl[k] <= Lw + TOUCH * a and bc[k] >= Lw:
                add("P5", k, 1, Lw - PPPAD * a, H)
        H, Lw = max(H, bh[k]), min(Lw, bl[k])
    if e is None:
        i = p + 1; continue
    bdir = 1 if bc[e] > H else -1
    mid = (H + Lw) / 2; w = H - Lw
    if bdir == pdir:
        add("P2", e, pdir, mid, None)                         # 목표는 진입가 기준이라 아래서 계산
        sig["P2"][-1:] = [(t[0], t[1], t[2], ("rel", size * 0.5)) for t in sig["P2"][-1:]] if sig["P2"] and sig["P2"][-1][0] == e + 1 else sig["P2"][-1:]
    # 가짜 이탈
    ext = bh[e] if bdir > 0 else bl[e]
    for r_ in range(e + 1, min(e + 4, n)):
        ext = max(ext, bh[r_]) if bdir > 0 else min(ext, bl[r_])
        if Lw <= bc[r_] <= H:
            if bdir != pdir:      # P1: 반대쪽 가짜 이탈 → push 방향
                stp = (ext - PADS * a) if pdir > 0 else (ext + PADS * a)
                tgt = (H + w) if pdir > 0 else (Lw - w)
                add("P1", r_, pdir, stp, tgt)
            else:                 # P3: push 방향 가짜 이탈 → 반대
                stp = (ext + PADS * a) if pdir > 0 else (ext - PADS * a)
                add("P3", r_, -pdir, stp, S)
            break
    # P4
    if bdir != pdir:
        bnd = Lw if bdir < 0 else H
        for j in range(e + 1, min(e + 9, n)):
            if (bdir < 0 and bc[j] >= Lw) or (bdir > 0 and bc[j] <= H):
                break
            if (bdir < 0 and bh[j] >= bnd - TOUCH * a) or (bdir > 0 and bl[j] <= bnd + TOUCH * a):
                add("P4", j, bdir, mid, S)
                break
    i = e + 1

# ── 매매 시뮬 + 기준선
rng_ = np.random.default_rng(11)
out = {}
for r in RULES:
    trades = []; busy = -1
    for (kb, s, stp, tgt) in sorted(sig[r], key=lambda t: t[0]):
        di = bd[kb]; m0 = bm[kb]
        gt = (di, m0)
        if busy >= 0 and gt < busy_t: continue
        if isinstance(tgt, tuple):
            e0 = days[di]["o"][int(np.searchsorted(days[di]["m"], m0))]
            tgt = e0 + s * tgt[1]
        res = sim_path(di, m0, s, stp, tgt)
        if res is None: continue
        ret, e0, mx_ = res
        # 반대 방향(동전) 결과: 같은 거리의 손절·익절
        ds, dt = abs(e0 - stp), abs(tgt - e0)
        alt = sim_path(di, m0, -s, e0 + s * ds, e0 - s * dt)
        trades.append((days[di]["d"], s, ret, alt[0] if alt else None, ds / e0))
        # 포지션 종료 시각은 정확히 모르므로 보수적으로 같은 날 같은 규칙의 다음 신호는 진입 시각이 최대보유 이후일 때만
        busy = 1; busy_t = (di, mx_)
    out[r] = trades


def per(d): return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")
def streak(x):
    st = cur = 0; run = worst = 0.0
    for v in x:
        if v <= 0: cur += 1; run += v
        else: cur = 0; run = 0.0
        st = max(st, cur); worst = min(worst, run)
    return st, 4 * worst
nd = {"앞": sum(1 for x in days if x["d"] <= A_END), "뒤": sum(1 for x in days if A_END < x["d"] <= B_END), "새": sum(1 for x in days if x["d"] > B_END)}
print(f"K={K} 이름접미 '{SUF}' 15분봉 {n}개 / 일수 {len(days)} / push→박스 신호 수:", {r: len(sig[r]) for r in RULES})
res_json = {}
for r in RULES:
    T = out[r]
    cells = []
    for p_ in ("앞", "뒤", "새"):
        x = [t for t in T if per(t[0]) == p_]
        if not x: cells.append(f"{p_} 0회"); continue
        v = np.array([t[2] for t in x]); st, w = streak(v)
        wk = len(x) / max(1, nd[p_]) * 5
        # 기준선: 같은 매매에서 방향 동전 2000회 평균의 분포 → 실제 평균이 95% 선 위인가
        alts = np.array([[t[2], t[3] if t[3] is not None else t[2]] for t in x])
        if len(x) >= 5:
            sel = rng_.integers(0, 2, (2000, len(x)))
            mm = alts[np.arange(len(x)), sel].mean(axis=1)
            p95 = np.percentile(mm, 95); pct = (mm < v.mean()).mean()
            b = f" 기준선95선 {p95*100:+.2f}%(위 {pct:.0%})"
        else: b = ""
        L_ = sum(1 for t in x if t[1] > 0)
        cells.append(f"{p_} {len(x)}회 승률 {np.mean(v>0):.0%} 평균 {v.mean()*100:+.2f}% 연패{st}({w*100:+.0f}%@4x) 주당{wk:.2f} 롱{L_}/숏{len(x)-L_}{b}")
    print(f"P{r[1]}{SUF} | " + " | ".join(cells))
    res_json[r + SUF] = [(str(t[0]), t[1], t[2]) for t in T]
json.dump(res_json, open(ROOT / "research/s_out" / ("pbd_trades_%s_%s.json" % (MODE, "K%.1f" % K)), "w"))
