# -*- coding: utf-8 -*-
"""
e018_confluence — 겹친 레벨 구역의 첫 터치 반등/거부 (지지·저항: 레벨 겹침 × 첫 터치 반응)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CONFLUENCE
  규칙: 그날 시작 전 알 수 있는 레벨: 전일 고가(PDH)·전일 저가(PDL)·전일 종가(PDC)·프리마켓 고/저·플로어 피벗 P·전일 POC·
        시가 기준 라운드 넘버(가격 <25: $0.5, <50: $1, <100: $2.5, 이상: $5 간격, 시가 위아래 3개씩).
        서로 0.3% 안에 다른 종류의 레벨이 2개 이상 모인 곳을 '구역'(구역 가격 = 모인 레벨 평균)으로 본다.
        그날 처음 구역 가격이 5분봉 [저가, 고가] 안에 들어온 봉이 신호 후보 — 시가가 구역 아래서 올라왔으면(봉 시가 < 구역) 저항: 구역 아래에서
        음봉 마감 → 숏, 봉 시가 > 구역이면 지지: 구역 위에서 양봉 마감 → 롱. 못 채우면 그 구역은 소모.
        손절 = 터치 봉 반대 끝 ±0.1%, 익절 2R, 보유 120분, 터치 봉 시작 10:00~15:00(m 30~330), 구역마다 첫 터치만, 하루 최대 2회.
  값의 출처: 레벨이 겹칠수록 강하다는 '컨플루언스' 관행(Murphy 등). 0.3%·구성 레벨은 대기열 값.
  왜 통할 것 같은가: 여러 관점이 같은 가격을 지목하면 반응하는 참가자가 많음.
  왜 안 통할 것 같은가: 레벨을 많이 쓰면 우연히 겹칠 확률이 높아져 '구역'이 흔해짐, 라운드 넘버는 SOXL 가격대에서 촘촘함.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CONFLUENCE"
TOL = 0.003
WIN_A, WIN_B = 30, 330
HOLD = 120
BUF = 0.001
MAX_PER_DAY = 2


def round_step(p):
    return 0.5 if p < 25 else 1.0 if p < 50 else 2.5 if p < 100 else 5.0


def zones(c, by_day):
    lv = []   # (이름, 가격)
    pd = c["pd"]
    if pd:
        lv += [("PDH", pd["h"]), ("PDL", pd["l"]), ("PDC", pd["c"])]
        fp = T.floor_pivots(pd["h"], pd["l"], pd["c"])
        lv.append(("P", fp["P"]))
    if c["pm"]:
        lv += [("PMH", c["pm"]["h"]), ("PML", c["pm"]["l"])]
    if c["prev_d"]:
        vp = T.volume_profile(by_day[c["prev_d"]])
        if vp:
            lv.append(("POC", vp["poc"]))
    o = c["open"]
    for k, p in enumerate(T.round_levels(o, round_step(o), 3)):
        lv.append((f"R{k}", p))
    lv.sort(key=lambda x: x[1])
    zs, used = [], set()
    for a in range(len(lv)):
        if a in used:
            continue
        grp = [a]
        for b in range(a + 1, len(lv)):
            if lv[b][1] / lv[a][1] - 1 <= TOL:
                grp.append(b)
        names = {lv[x][0][0] if lv[x][0].startswith("R") else lv[x][0] for x in grp}
        if len(names) >= 2:
            zs.append(sum(lv[x][1] for x in grp) / len(grp))
            used.update(grp)
    return zs


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    zs = zones(c, by_day)
    if not zs:
        return out
    done = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        for z in zs:
            if z in done or not (b["l"] <= z <= b["h"]):
                continue
            done.add(z)
            if not (WIN_A <= b["m"] <= WIN_B):
                continue
            if b["o"] < z and b["c"] < z and b["c"] < b["o"]:
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            elif b["o"] > z and b["c"] > z and b["c"] > b["o"]:
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            if len(out) >= MAX_PER_DAY:
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
