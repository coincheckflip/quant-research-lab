# -*- coding: utf-8 -*-
"""
forward.py — '결승 후보' 실전 전 시험 (설정 세션 2026-10-04, 수정 금지)
==============================================================================
트랙 E 에서 고른 결승 후보 하나를, **고른 날 다음 거래일부터** 새로 들어온 데이터로만 시험한다.
고르기 전 날짜는 하나도 쓰지 않는다(성적판 2026-09-23~ 의 앞부분은 이미 본 날일 수 있으므로).

결승 후보 정하기 (미리 고정한 규칙):
  트랙 E 통과 가설 중  ① 과거 1년(참고) 평균 R > 0 인 것을 먼저,  ② 그 안에서 full 합계 R 가 가장 큰 것.
  과거 1년이 플러스인 통과 가설이 없으면 full 합계 R 가 가장 큰 통과 가설.
  python3 research/forward.py pick      → research/finalist.json 에 기록 (이미 시험 중이면 거부)

전진 시험 판정 (미리 고정, FWD_DAYS 거래일이 쌓이면):
  매매 ≥ 8회 · 평균 R > 0 · 같은 날들의 ② 합계보다 많이 벎  → '전진 통과' (실전 후보 — 사용자가 정한다)
  하나라도 아니면 '전진 불통과' → finalist.json 을 지난 기록(history)으로 옮기고 다음 후보를 pick.
  python3 research/forward.py           → 현재 성적 출력 (판정일이 되면 판정 기록)

주의: 15거래일은 짧다. '전진 통과'도 증명이 아니라 '작은 돈으로 실전 확인해 볼 만하다' 수준이다.
"""
import importlib.util
import json
import statistics as st
import sys
from datetime import date, datetime
from pathlib import Path

RES = Path(__file__).resolve().parent
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402

FWD_DAYS, FWD_MIN_N = 15, 8
F = RES / "finalist.json"


def load(name):
    p = RES / "tests" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _state():
    return json.loads(F.read_text(encoding="utf-8")) if F.exists() else {"current": None, "history": []}


def _save(s):
    F.write_text(json.dumps(s, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def pick():
    s = _state()
    if s["current"]:
        sys.exit(f"이미 전진 시험 중: {s['current']['id']} — 판정이 끝나야 다음 후보를 고릅니다.")
    tried = {x["id"] for x in s["history"]}
    passed = [x for x in H._all("runs") if x.get("track") == "E" and x["verdict"] == "통과" and x["id"] not in tried]
    if not passed:
        sys.exit("아직 트랙 E 통과 가설이 없습니다.")
    pos = [x for x in passed if x.get("m_old", {}).get("n") and x["m_old"]["mean"] > 0]
    best = max(pos or passed, key=lambda x: x["m"]["sum"])
    by_day, ds = H.all_days()
    last = ds[-1]
    s["current"] = dict(id=best["id"], family=best.get("family"), picked_at=datetime.now().isoformat(timespec="seconds"),
                        after=str(last), full_sum=best["m"]["sum"], old_mean=best.get("m_old", {}).get("mean"))
    _save(s)
    print(f"결승 후보: {best['id']} (계열 {best.get('family')}) · full 합계 {best['m']['sum']:+.1f}R · "
          f"과거 1년 평균 {best.get('m_old', {}).get('mean', float('nan')):+.2f}R")
    print(f"전진 시험은 {last} 다음 거래일부터 {FWD_DAYS}거래일.")


def show():
    s = _state()
    c = s["current"]
    if not c:
        print("전진 시험 중인 후보가 없습니다. 트랙 E 통과가 나오면: python3 research/forward.py pick")
        return
    by_day, ds = H.all_days()
    after = date.fromisoformat(c["after"])
    days = [d for d in ds if d > after][:FWD_DAYS]
    print(f"\n전진 시험 · {c['id']} (계열 {c.get('family')}) · {after} 다음 거래일부터 · {len(days)}/{FWD_DAYS}거래일")
    if not days:
        print("  아직 새 거래일 데이터가 없습니다 (PC 의 매일 수집이 올라오면 채워집니다).")
        return
    tr = load(c["id"]).run(by_day, days)
    H.PERIODS["_fwd"] = (days[0], days[-1])
    base = H.base_trades("_fwd")
    R, Rb = [t["R"] for t in tr], [t["R"] for t in base]
    print(f"  후보  {len(R):>3}회  승률 {(sum(r > 0 for r in R) / len(R)) if R else 0:.0%}  "
          f"평균 {(st.mean(R) if R else 0):+.2f}R  합계 {sum(R):+.1f}R")
    print(f"  ②     {len(Rb):>3}회  합계 {sum(Rb):+.1f}R")
    for t in tr:
        print(f"    {t['date']} {'롱' if t['side'] > 0 else '숏'} {t['why']} {t['R']:+.2f}R")
    if len(days) >= FWD_DAYS:
        ok = len(R) >= FWD_MIN_N and st.mean(R) > 0 and sum(R) > sum(Rb)
        v = "전진 통과" if ok else "전진 불통과"
        print(f"  판정: {v}  (기준: 매매 ≥{FWD_MIN_N} · 평균 > 0 · ② 보다 많이)")
        c.update(verdict=v, n=len(R), sum=sum(R), base_sum=sum(Rb), judged_at=datetime.now().isoformat(timespec="seconds"),
                 days=[str(days[0]), str(days[-1])])
        s["history"].append(c)
        s["current"] = None
        _save(s)
        if not ok:
            print("  → 다음 후보: python3 research/forward.py pick")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "pick":
        pick()
    else:
        show()
