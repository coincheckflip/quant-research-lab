# -*- coding: utf-8 -*-
"""e2_case.py — 사례 2026-10-13 ② 롱(10:35 ET 진입)의 5분봉 모양과 E2-3 조건 점검 (own_lab_s.py soxl 로 실행)."""
import sys
sys.argv = ["x", "case"]
src = open(__file__.rsplit("/", 1)[0] + "/e2_lab.py").read().split("# ── E2-1 / E2-2")[0]
src = src.split('print("== 롱 / 숏')[0]
g = {"__file__": __file__.rsplit("/", 1)[0] + "/e2_lab.py", "__name__": "e2"}
exec(compile(src, "e2_lab", "exec"), g)
pb, date = g["pb"], g["date"]
D = [t for t in pb if t["d"] == date(2026, 10, 13)][0]
b = D["D"].b5; i5 = D["i5"]
print("② 10-13: 신호 봉 시작(분)", int(b["m"][i5]), "K", D["K"], "R", D["R"], "진입", D["e"], "손절", round(D["e"] * (1 - D["sd"]), 2))
for k in range(i5 - 1, min(i5 + 7, len(b["m"]))):
    rg = max(1e-9, b["h"][k] - b["l"][k])
    print(k, f"{9 + (int(b['m'][k]) + 30) // 60}:{(int(b['m'][k]) + 30) % 60:02d}ET", f"o{b['o'][k]:.2f} h{b['h'][k]:.2f} l{b['l'][k]:.2f} c{b['c'][k]:.2f} v{b['v'][k]:.0f} vw{b['vw'][k]:.2f} 몸통/범위 {abs(b['c'][k]-b['o'][k])/rg:.2f}")
