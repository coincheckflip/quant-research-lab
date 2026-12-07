"""PCR1 판정 (작업서 claude/PCR1_작업서_풋콜선행_20261104.md, 11/04 05:15 고정).
입력: PCR1_SOXX_수집.csv (date,pcr_full), PCR1_결과표_입력.csv (date,prev_date,soxx_ret,drop,v4_net)
사용: python PCR1_judge.py <수집 csv> <결과표 csv>
먼저 개수만 출력하고, 개수 조건을 못 채우면 수익은 계산하지 않는다.
"""
import sys
import pandas as pd

raw = pd.read_csv(sys.argv[1], dtype={"pcr_full": str}).drop_duplicates("date")
collected = set(raw.date)  # 'NA'(알파밴티지에 값 없음)도 받은 날로 침
raw["pcr_full"] = pd.to_numeric(raw.pcr_full, errors="coerce")
pcr = raw.dropna().sort_values("date").reset_index(drop=True)  # 값 없는 날은 기준 20개에서 빠짐
res = pd.read_csv(sys.argv[2])
not_yet = sorted(set(res.prev_date) - collected)
pos = {d: i for i, d in enumerate(pcr.date)}
x = pcr.pcr_full.astype(float).tolist()

def hi(prev_date):
    """x_{t-1} 이 직전 20개(x_{t-21}..x_{t-2}) 중 큰 쪽 1/3 안: 자기보다 큰 값이 6개 이하."""
    i = pos.get(prev_date)
    if i is None or i < 20:
        return None
    base = x[i - 20:i]
    return int(sum(b > x[i] for b in base) <= 6)

def lo(prev_date):
    i = pos.get(prev_date)
    if i is None or i < 20:
        return None
    base = x[i - 20:i]
    return int(sum(b < x[i] for b in base) <= 6)

res["hi"] = res.prev_date.map(hi)
res["lo"] = res.prev_date.map(lo)
miss = res.hi.isna().sum()
r = res.dropna(subset=["hi"]).copy()
r["hi"] = r.hi.astype(int)
v = r.dropna(subset=["v4_net"])

print(f"판정일 {len(r)} / 108 (풋콜 값 없어 빠진 날 {miss}, 아직 안 받은 전날 {len(not_yet)})")
n_hi = int(r.hi.sum()); n_hi_v4 = int(v.hi.sum())
print(f"[개수] hi 날 {n_hi}일 (H1 조건 ≥15) · hi 날 V4 신호 {n_hi_v4}개 / 전체 {len(v)} (H2 조건 ≥8)")
if not_yet:
    print("※ 수집이 덜 끝남 — 판정하지 않음")
    sys.exit(0)

out = []
if n_hi >= 15:
    p1 = r[r.hi == 1]["drop"].mean(); p0 = r[r.hi == 0]["drop"].mean()
    ok1 = p1 >= 1.5 * p0 and (p1 - p0) >= 0.10
    out.append(f"H1 하락일: hi {p1:.0%} vs 나머지 {p0:.0%} → {'통과' if ok1 else '불통과'}")
else:
    out.append("H1: 개수 부족 → 불통과")
if n_hi_v4 >= 8:
    m1 = v[v.hi == 1].v4_net.mean(); m0 = v[v.hi == 0].v4_net.mean()
    w1 = (v[v.hi == 1].v4_net > 0).mean()
    ok2 = m1 >= m0 + 0.01 and m1 > 0
    out.append(f"H2 V4: hi 날 평균 {m1:+.2%} (승률 {w1:.0%}, {n_hi_v4}개) vs 나머지 {m0:+.2%} ({len(v)-n_hi_v4}개) → {'통과' if ok2 else '불통과'}")
else:
    out.append("H2: 개수 부족 → 불통과")
# 참고만 (판정 안 함)
rl = r.dropna(subset=["lo"]); vl = rl.dropna(subset=["v4_net"])
if len(rl):
    out.append(f"(참고) lo 날 {int(rl.lo.sum())}일 하락일 {rl[rl.lo==1]['drop'].mean():.0%} · lo 날 V4 {int(vl.lo.sum())}개 평균 {vl[vl.lo==1].v4_net.mean():+.2%}")
out.append(f"(참고) 전체 하락일 {r['drop'].mean():.0%} · 전체 V4 {len(v)}개 평균 {v.v4_net.mean():+.2%}")
print("\n".join(out))
