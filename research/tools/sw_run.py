# -*- coding: utf-8 -*-
"""sw_run.py — SW S1~S6 실행·표 (규칙·청산은 sw_lab.py 머리말). 출력: research/sw/sw_results.json, 표 텍스트."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import sw_lab as S

R = {}
def add(name, sigs, stop, mode, tp=None, cap=10, noweek=False):
    tr = S.run(sigs, stop, mode, tp=tp, noweek=noweek, cap=cap)
    R[name] = tr
    return tr

up_dn = None
for src in ("X", "L"):
    s1 = S.S1(src)
    add(f"S1·{src}·a 2박", s1, 0.06, ("nights", 2)); add(f"S1·{src}·b 5일선", s1, 0.06, ("ma5",)); add(f"S1·{src}·c +10/-6", s1, 0.06, ("nights", 99), tp=0.10)
    for n in (1, 2, 3): add(f"S1·{src}·{n}박", s1, 0.06, ("nights", n))
    s3 = S.S3(src)
    for n in (1, 2, 3): add(f"S3·{src}·{n}박", s3, 0.05, ("nights", n))
    s4 = S.S3(src, rev=True)
    for n in (1, 2, 3): add(f"S4·{src}·{n}박", s4, 0.05, ("nights", n))
s5 = S.S5()
add("S5·X·종가>5일선", s5, 0.08, ("ma5s5",), cap=5)
for n in (1, 2, 3): add(f"S5·X·{n}박", s5, 0.08, ("nights", n))
s6, boxes = S.S6()
def st6(k, side):
    m = boxes.get(k - 1)
    if m is None: return None
    d = abs(3 * (m / S.XO[k] - 1))
    return min(max(d, 0.02), 0.08)
for n in (1, 2, 3): add(f"S6·X·{n}박", s6, st6, ("nights", n))
s2, up, dn = S.S2()
add("S2·X·한방향 멈춤", s2, 0.08, ("flag", up), cap=3)
# 방향 반대 판정: 숏은 dn 플래그가 필요 → 별도
def sim_s2():
    out = []; busy = -1
    for (i, side) in s2:
        k = i + 1
        if k >= S.N or k <= busy: continue
        flag = up if side > 0 else dn
        ret, j, liq, over = S.sim(k, side, 0.08, None, ("flag", flag), False, 3)
        out.append((S.dates[k], side, ret, j - k, liq, over, S.dates[j])); busy = j
    return out
R["S2·X·한방향 멈춤"] = sim_s2()
for n in (1, 2, 3): add(f"S2·X·{n}박", s2, 0.08, ("nights", n))
# 주말 금지 (C) 판: 주요 청산만
for nm, sigs, stop, mode in (("S1·X·a 2박", S.S1("X"), 0.06, ("nights", 2)), ("S3·X·2박", S.S3("X"), 0.05, ("nights", 2)), ("S4·X·1박", S.S3("X", True), 0.05, ("nights", 1)),
                             ("S5·X·종가>5일선", s5, 0.08, ("ma5s5",)), ("S6·X·2박", s6, st6, ("nights", 2))):
    add(nm + " (C 주말금지)", sigs, stop, mode, cap=5 if "S5" in nm else 10, noweek=True)

def fm(p):
    if not p or p.get("n", 0) == 0: return "0회"
    return f"{p['n']}회 {p['win']:.0%} {p['mean']*100:+.2f}%"
rows = []
print("규칙 | 앞(~2019) | 뒤(2020~) | 최근(25-10~) | 새 | 전체 3배 낙폭 강제정리 최악1회(계좌) 갭초과 최대연패 롱/전체")
for nm, tr in R.items():
    sp = S.split(tr); a = sp["전체"]
    ok = sp["앞"].get("n", 0) >= 20 and sp["뒤"].get("n", 0) >= 20 and sp["앞"].get("mean", -1) > 0 and sp["뒤"].get("mean", -1) > 0
    print(f"{nm} | {fm(sp['앞'])} | {fm(sp['뒤'])} | {fm(sp['최근'])} | {fm(sp['새'])} | {fm(a)} 낙폭 {a.get('dd',0)*100:.0f}% 강제 {a.get('liq',0)} 최악 {a.get('maxloss',0)*100:.0f}% 갭초과 {a.get('over',0)} 연패 {a.get('streak',0)} 롱 {a.get('longs',0)}/{a.get('n',0)} {'★통과후보' if ok else ''}")
json.dump({k: [(str(t[0].date()), t[1], t[2], t[3], bool(t[4]), bool(t[5]), str(t[6].date())) for t in v] for k, v in R.items()}, open("research/sw/sw_results.json", "w"))
