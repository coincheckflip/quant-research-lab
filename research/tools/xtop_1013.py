# -*- coding: utf-8 -*-
"""xtop_1013.py — 2026-10-13 사용자 사례에서 X-TOP·X-TOP2·X-TOP3 가 언제 청산했는지, 그리고 PEER 상태를 '진입 시점'에서 본 값. own_lab_s.py soxl 로 실행."""
import sys
src = open(__file__.rsplit("/", 1)[0] + "/xtop.py").read()
sys.argv = ["x", "tmp1013"]
g = {"__file__": __file__.rsplit("/", 1)[0] + "/xtop.py", "__name__": "xt"}
exec(compile(src, "xtop", "exec"), g)
np, date = g["np"], g["date"]; days = g["days"]; sim_exit = g["sim_exit"]; peer_state = g["peer_state"]
D = [d for d in days if d.d == date(2026, 10, 13)][0]
def hm(q): m = int(D.m[q]); return f"{9 + (m + 30) // 60}:{(m + 30) % 60:02d}"
print("====== 10-13 사례")
cases = [("라벨 B 사용자 진입 13:35 ET (포지션 롱, 손절 1.5%)", 245, 1, 0.015), ("E2-6 신호 진입 13:40 ET", 250, 1, 0.016), ("라벨 A·E2-4 진입 11:40 ET (손절 1.0%)", 130, 1, 0.01), ("② 진입 10:40 ET (손절 1.5%)", 70, 1, 0.015)]
for nm, minute, s, sd in cases:
    j = int(np.searchsorted(D.m, minute)); e = D.o[j]; stop = e * (1 - s * sd)
    cells = []
    for mode in ("NONE", "XTOP", "XTOP2", "XTOP3"):
        r, q, why = sim_exit(D, j, s, e, stop, mode)
        cells.append(f"{ {'NONE':'손절만·15:55','XTOP':'X-TOP','XTOP2':'X-TOP2','XTOP3':'X-TOP3'}[mode] }: {hm(q)} 시가 {D.o[q] if why in ('XTOP','XTOP2','XTOP3') else (stop if why=='STOP' else D.o[q]):.2f} ({why}) {r*100:+.2f}%")
    print(f"{nm}: 진입 {e:.2f} | " + " | ".join(cells))
ps = peer_state(D.d, 5 * 60 + 5)
for mm in (245, 330, 335):
    ps = peer_state(D.d, mm); print(f"주변 종목 상태 {9+(mm+30)//60}:{(mm+30)%60:02d} ET: {ps}")
# PEER 진입 시점 판정 (참고: 규칙 정의는 보유 120분 안이므로 미래정보 포함 — 진입 시점 값으로 다시)
rows = []
for (Dd, s, j, e, stop, ro) in g["ent"]["②"]:
    ps_ = peer_state(Dd.d, int(Dd.m[j])); rows.append((Dd.d, s, ro, bool(ps_ and ps_[0])))
yes = [r for r in rows if r[3]]; no = [r for r in rows if not r[3]]
f = g["stat"]; per = g["per"]
print(f"PEER 진입 시점 상태: 해당 {f([r[2] for r in yes])} (앞 {f([r[2] for r in yes if per(r[0])=='앞'])} | 뒤 {f([r[2] for r in yes if per(r[0])=='뒤'])}) / 아님 {f([r[2] for r in no])}")
for sd, nm in ((1, "롱"), (-1, "숏")):
    print(f"   {nm}: 해당 {f([r[2] for r in yes if r[1]==sd])} / 아님 {f([r[2] for r in no if r[1]==sd])}")
