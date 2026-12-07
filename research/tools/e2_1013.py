# -*- coding: utf-8 -*-
"""e2_1013.py — 2026-10-13 하루(장 전체)에서 E2-4·E2-6·E2-7 이 무엇을 냈는지 (라벨 A 11:40, B 13:35 진입, 청산 14:35). own_lab_s.py soxl 로 실행."""
import sys
src = open(__file__.rsplit("/", 1)[0] + "/e2_six.py").read()
sys.argv = ["x", "tmp1013"]
g = {"__file__": __file__.rsplit("/", 1)[0] + "/e2_six.py", "__name__": "e2"}
exec(compile(src, "e2_six", "exec"), g)
np, date = g["np"], g["date"]
print("====== 10-13 상세")
for (D, sg, k, H, L, P) in sorted(g["sig_info"], key=lambda x: (x[0].d, x[2])):
    if D.d != date(2026, 10, 13): continue
    b = D.b5; m0 = int(b["m"][k])
    jk = int(np.searchsorted(D.m, m0 + 5)); e = D.o[jk]
    print(f"E2-6 신호({'롱' if sg>0 else '숏'}): 신호 봉 {9+(m0+30)//60}:{(m0+30)%60:02d} ET → 진입 {e:.2f} (다리 H {abs(H):.2f} L {abs(L):.2f} 되돌림 최저 {abs(P):.2f})")
Dl, feat, lab = g["Dl"], g["feat"], g["lab"]
i = [q for q, D in enumerate(Dl) if D.d == date(2026, 10, 13)][0]
D = Dl[i]; res = []
for k in range(24, len(D.b5["m"]) - 1):
    f = feat(i, k)
    if f is not None: res.append((float(np.linalg.norm(f - lab)), k))
res.sort()
print("E2-7 라벨 A 본보기와 10-13 내 가장 가까운 5봉(거리·신호 봉 시작 ET):", [(round(d, 2), f"{9+(int(D.b5['m'][k])+30)//60}:{(int(D.b5['m'][k])+30)%60:02d}") for d, k in res[:5]])
dist_all = g["dist_all"]; cut = max(1, len(dist_all) // 100)
print(f"E2-7 하위 1% 거리 문턱 {dist_all[cut-1][0]:.2f} (다른 날 기준). 10-13 최소 거리 {res[0][0]:.2f} → {'문턱 안 (신호 가능)' if res[0][0] <= dist_all[cut-1][0] else '문턱 밖'}")
kB = int(np.searchsorted(D.b5["m"], 245))      # 13:35 ET 봉 시작 분 = 245 → 라벨 B 신호 봉은 13:30 (분 240)
kB = int(np.searchsorted(D.b5["m"], 240))
fB = feat(i, kB + 1)
print("라벨 B(13:30 봉 종가 → 13:35 진입) 와 라벨 A 본보기 거리:", None if fB is None else round(float(np.linalg.norm(fB - lab)), 2))
