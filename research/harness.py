# -*- coding: utf-8 -*-
"""
research/harness.py — 자동 연구 루프 공용 모듈 (수정 금지: 판정 기준이 여기 있다)
==============================================================================
모든 가설 스크립트는 이 모듈로 데이터 불러오기 · 기간 나누기 · 성적 계산 · 판정 · 기록을 한다.
② 기준선은 soxl_monitor.py 의 리플레이(load_days, run_days)를 그대로 쓴다.

기간 (사용자와 2026-10-03 합의)
  찾기(disc)   2025-10-01 ~ 2026-06-30  가설을 고르고 다듬는 데만 쓴다
  시험(smoke)  2025-09-22 ~ 2025-09-30  잠그기 전에 코드가 돌아가는지만 확인 (판정·기록 안 함)
  확인(hold)   2026-07-01 ~ 2026-09-22  찾기 통과한 가설만, 한 번만 돌린다
  새 날짜(new) 2026-09-23 ~            실전 확인용. 자동 루프에선 쓰지 않는다

통과 기준 (사용자와 합의, 바꾸지 않는다)
  1) 매매 수 ≥ 같은 기간 ② 기준선의 1.3배
  2) 승률 ≥ 60%   (승리 = 비용 뺀 R > 0)
  3) 1회 평균 R > 0
  + 안정성: 기간 앞·뒤 절반 모두 승률 ≥ 55% 이고 평균 R > 0
  확인 기간도 같은 기준(1~3)을 만족해야 '새 날짜로 확인할 후보'.

트랙 (2026-10-03 사용자 결정 — 트랙 A 는 묶음 1~5 로 끝, 이제 B·C 를 연다)
  A  원래 목표: ② 보다 매매 1.3배 + 승률 60% (위 기준)                         — 닫힘
  B  ② 다듬기: 매매 수는 ② 의 0.9배 이상 유지, 승률을 ② 보다 +5%p 이상, 평균 R > 0
     (찾기: ≥55회 · 승률 ≥62.4% · 앞뒤 절반 승률 ≥55%·평균>0 / 확인: ≥24회 · 승률 ≥55%)
  C  ② 와 별개의 새 매매 (그 전략 단독으로 판정): ② 매매 수의 0.5배 이상, 승률 60%, 평균 R > 0,
     그리고 같은 날 ② 매매와 보유 시간이 겹치면 안 됨(계좌 하나·포지션 하나)
     (찾기: ≥31회 · 앞뒤 절반 승률 ≥55%·평균>0 / 확인: ≥13회 · 승률 ≥60%)
  확인 기간 예산: 트랙마다 확인(hold) 실행 횟수 제한 (A 3 · B 2 · C 3). 찾기 통과가 많으면 가장 나은 것만 골라 쓴다.

트랙 D '돈 기준' (2026-10-03 사용자 결정 — 기준 완화: 승률·안정성보다 '진입 수 + 번 돈')
  · 판정 기간 full = 2025-10-01 ~ 2026-09-22 (찾기+확인 245일 전체). 확인 기간은 이미 여러 번 봤으므로 나누지 않는다.
  · 통과(= '② 보다 낫다'): 매매 수 ≥ ② 의 1.3배(≥114회) · 합계 R ≥ ② 합계(+25.9R) · 승률 ≥ 50% · 평균 R > 0
                         · 비용 0.30% 로 다시 계산해도 평균 R > 0 · 최대 낙폭 ≥ −8R (② 는 −5.2R)
  · 진짜 판정은 '새 날짜'(2026-09-23~) 성적판(research/scoreboard.py)이 한다. 트랙 D 통과는 성적판에 올라갈 자격일 뿐.
  · 챔피언: d001(② ∪ 전일 종가 ±2%, 익절 3%) 125회 · +32.8R 에서 시작. 승격 = D 통과 + 합계 ≥ 챔피언 + 2R.
    (h012 는 진입이 같고 익절만 2% — +31.4R · 승률 60%. ② 에서 바꾸는 게 하나뿐인 d001 을 챔피언으로 둔다.)

트랙 E '새 방향' (2026-10-04 사용자 결정 — ② 틀의 숫자 바꾸기가 아니라 아예 다른 방법: 미국 데이트레이더가 쓰는 보조지표, 지지·저항)
  · 판정 기간 full(연구 1년) 하나. 과거 1년(old)은 같은 규칙으로 계산해 '참고'로만 출력·기록한다(통과 조건 아님).
  · 통과(= '② 초과 후보'): 매매 ≥ 75회 · 합계 R > ② 합계 · 평균 R > 0 · 비용 0.30% 에도 평균 > 0 · 최대 낙폭 ≥ −8R
  · 한 계열(FAMILY, 예: "ORB", "PDH/PDL")은 판정 3번까지. 같은 생각의 숫자만 바꿔 끝없이 돌리는 것을 막는다.
  · 사용: H.judge_e(__file__, trades_full, trades_old, family="ORB")

기록 파일: locks*.jsonl · runs*.jsonl 을 모두 읽는다. 클라우드는 locks.jsonl/runs.jsonl, 설정 세션은
SOXL_LOG_SUFFIX=_setup 으로 locks_setup.jsonl/runs_setup.jsonl 에 쓴다 (git 합칠 때 충돌 방지).

강제 장치
  · lock: 가설 파일의 해시를 실행 전에 기록. 같은 가설 이름으로 두 번 잠글 수 없다.
  · judge: 파일 해시가 잠근 값과 다르면 중단. 같은 가설·같은 기간 판정은 한 번만 기록된다.
  · hold 는 disc 를 통과한 가설만 돌릴 수 있다.

사용
  python research/harness.py lock research/tests/h001_name.py     # 결과 보기 전에
  python research/harness.py baseline                             # ② 기준선 숫자
  python research/harness.py status                               # 누적 비교 횟수 등
가설 스크립트 안에서
  import harness as H
  H.guard(__file__)                       # 잠금 확인 (맨 위에서)
  by_day, days = H.data("disc")           # SOXL 정규장 1분봉 (봉 시각 보정 끝난 것)
  trades = [...]                          # dict(date=date, R=float, side=+1/-1, why=str) 목록
  H.judge(__file__, "disc", trades)       # 판정 출력 + 기록
"""
import hashlib
import json
import math
import os
import statistics as st
import sys
from datetime import date, datetime
from pathlib import Path

RES = Path(__file__).resolve().parent
ROOT = RES.parent
sys.path.insert(0, str(ROOT))
import soxl_monitor as M  # noqa: E402

PERIODS = {"smoke": (date(2025, 9, 22), date(2025, 9, 30)),   # 잠그기 전 실행 오류 확인용 (판정 없음)
           "disc": (date(2025, 10, 1), date(2026, 6, 30)),
           "hold": (date(2026, 7, 1), date(2026, 9, 22)),
           "new": (date(2026, 9, 23), date(2099, 1, 1)),
           "full": (date(2025, 10, 1), date(2026, 9, 22)),      # 트랙 D·E 판정 기간 (disc + hold)
           "old": (date(2024, 10, 1), date(2025, 9, 19)),
           "oos": (date(2025, 4, 1), date(2026, 9, 22))}        # 트랙 F 워크포워드 판정 기간 (그 앞은 학습용). old = 트랙 E 참고 기간
COST = 0.0015
TRADE_MULT, WIN_MIN, HALF_WIN_MIN = 1.3, 0.60, 0.55
_SUFFIX = os.environ.get("SOXL_LOG_SUFFIX", "")
LOCKS, RUNS = RES / f"locks{_SUFFIX}.jsonl", RES / f"runs{_SUFFIX}.jsonl"
D_TRADE_MULT, D_WIN_MIN, D_DD_MIN, D_COST2 = 1.3, 0.50, -8.0, 0.0030
CHAMPION_REF = ("d001_pc_union_tp3", 32.8)   # 시작 챔피언 (설정 세션 2026-10-03). 승격: D 통과 + 합계 ≥ 챔피언 + 2R
PROMOTE_MARGIN = 2.0
E_MIN_N, E_FAMILY_MAX = 75, 3
F_MIN_N, F_FAMILY_MAX, F_DD_MIN = 110, 3, -10.0   # 트랙 F: oos 18개월 매매 ≥110회(연 75회 수준) · 계열당 3번 · 낙폭 ≥ −10R. 위 줄은 트랙 E (full ≥75회 · 계열당 3번)
DATA = ROOT / "toss_data" / "soxl_lab"

M.RULE["cost"] = COST
_cache = {}


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _jl(p):
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _append(p, obj):
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False, default=str) + "\n")


def _all(kind):
    """locks*.jsonl 또는 runs*.jsonl 전부 (클라우드 + 설정 세션 기록)"""
    out = []
    for p in sorted(RES.glob(f"{kind}*.jsonl")):
        out += _jl(p)
    return out


def hid(path):
    return Path(path).stem


# ── 데이터 ─────────────────────────────────────────────
def all_days(symbol="SOXL"):
    """정규장 1분봉 by_day{date: [(t_utc,o,h,l,c,v),...]}, 완전한 날짜 목록 (전 기간)"""
    if symbol not in _cache:
        _cache[symbol] = M.load_days(DATA / f"{symbol}_1m.csv", 0, None)
    return _cache[symbol]


def data(period, symbol="SOXL"):
    """by_day 는 전 기간(지표 계산용 과거 포함), days 는 그 기간 날짜만"""
    by_day, ds = all_days(symbol)
    a, b = PERIODS[period]
    return by_day, [d for d in ds if a <= d <= b]


def track(b1, t_entry, side, sd, tp=None, hold=None, cost=COST):
    """soxl_monitor.track 과 같은 계산(손절 먼저 확인), 익절·보유시간만 바꿀 수 있다"""
    old = dict(M.RULE)
    try:
        if tp is not None:
            M.RULE["tp"] = tp
        if hold is not None:
            M.RULE["hold"] = hold
        M.RULE["cost"] = cost
        return M.track(b1, t_entry, side, sd)
    finally:
        M.RULE.clear()
        M.RULE.update(old)


# ── 성적 ───────────────────────────────────────────────
def tstat(x):
    if len(x) < 2 or st.stdev(x) == 0:
        return float("nan")
    return st.mean(x) / (st.stdev(x) / math.sqrt(len(x)))


def metrics(trades, days):
    n = len(trades)
    if not n:
        return dict(n=0)
    R = [t["R"] for t in trades]
    half = days[len(days) // 2]
    h = [[t["R"] for t in trades if t["date"] < half], [t["R"] for t in trades if t["date"] >= half]]
    wr = lambda x: (sum(v > 0 for v in x) / len(x)) if x else float("nan")
    mu = lambda x: st.mean(x) if x else float("nan")
    cum = pk = dd = 0.0
    for t in sorted(trades, key=lambda x: (x["date"], str(x.get("t_in", "")), x.get("m", 0))):
        cum += t["R"]
        pk = max(pk, cum)
        dd = min(dd, cum - pk)
    R2 = [t["R"] - (D_COST2 - COST) / t["sd"] for t in trades if t.get("sd")]
    return dict(n=n, win=wr(R), mean=st.mean(R), sum=sum(R), t=tstat(R),
                h1_n=len(h[0]), h1_win=wr(h[0]), h1_mean=mu(h[0]),
                h2_n=len(h[1]), h2_win=wr(h[1]), h2_mean=mu(h[1]),
                maxdd=dd, mean_cost2=(st.mean(R2) if len(R2) == n else float("nan")),
                days=len(days), half=str(half))


def baseline(period):
    by_day, ds = data(period)
    res, _ = M.run_days(by_day, ds)
    return [dict(date=date.fromisoformat(r["date"]), R=r["R"], side=1 if r["side"] == "롱" else -1, why=r["result"]) for r in res], ds


# 트랙 B 는 2번: 설정 점검 중 'h020 ② + 익절 +2%' 를 한 번 돌려 확인 기간을 이미 봤다
# (찾기 61회 승률 64% +0.30R 통과 / 확인 26회 승률 54% +0.11R, 기준 55% 에 불통과). CLAUDE.md 참고.
HOLD_BUDGET = {"A": 3, "B": 2, "C": 3}


def _check(m, base_n, stability, track="A", base_win=None):
    has = m.get("n", 0) > 0
    if track == "B":
        c = {"매매 수 ≥ 기준선×0.9": m.get("n", 0) >= 0.9 * base_n,
             "승률 ≥ 기준선+5%p": has and m["win"] >= base_win + 0.05,
             "1회 평균 R > 0": has and m["mean"] > 0}
    elif track == "C":
        c = {"매매 수 ≥ 기준선×0.5": m.get("n", 0) >= 0.5 * base_n,
             "승률 ≥ 60%": has and m["win"] >= WIN_MIN,
             "1회 평균 R > 0": has and m["mean"] > 0}
    else:
        c = {"매매 수 ≥ 기준선×1.3": m.get("n", 0) >= TRADE_MULT * base_n,
             "승률 ≥ 60%": has and m["win"] >= WIN_MIN,
             "1회 평균 R > 0": has and m["mean"] > 0}
    if stability:
        c["앞·뒤 절반 승률 ≥ 55% · 평균 > 0"] = (m.get("n", 0) > 0 and m["h1_win"] >= HALF_WIN_MIN and m["h2_win"] >= HALF_WIN_MIN
                                           and m["h1_mean"] > 0 and m["h2_mean"] > 0)
    return c


# ── 잠금·판정 ──────────────────────────────────────────
def lock(path, note=""):
    i = hid(path)
    if any(x["id"] == i for x in _all("locks")):
        sys.exit(f"{i} 는 이미 잠겼습니다. 기준을 바꾸려면 새 가설 이름으로 새 파일을 만드세요.")
    _append(LOCKS, dict(id=i, sha=_sha(path), at=datetime.now().isoformat(timespec="seconds"), note=note))
    print(f"잠금: {i} {_sha(path)[:12]}")


def guard(path):
    i = hid(path)
    rec = [x for x in _all("locks") if x["id"] == i]
    if not rec:
        sys.exit(f"{i} 가 잠기지 않았습니다. 먼저: python research/harness.py lock {path}")
    if rec[0]["sha"] != _sha(path):
        sys.exit(f"{i} 파일이 잠근 뒤 바뀌었습니다. 결과를 본 뒤 수정한 것이면 새 가설 이름으로 다시 만드세요.")


def base_windows(period):
    """② 기준선 매매의 (진입 UTC, 청산 UTC) — 날짜별. 트랙 C 의 '겹침 금지' 확인용."""
    from datetime import timedelta as _td
    by_day, ds = data(period)
    out = {}
    for d in ds:
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        done = {1: False, -1: False}
        took = False
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = M.pull_at(b5, vw, i, side)
                if ref is None:
                    continue
                done[side] = True
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET) + _td(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                sd, _ = M.stop_dist(first[0][1], ref, side)
                if sd is None:
                    continue
                st_, e, R_, tx, why = M.track(b1, t_entry, side, sd)
                if st_ != "closed":
                    continue
                out[d] = (t_entry, tx)
                took = True
                break
            if took:
                break
    return out


def base_trades(period):
    """② 기준선 매매를 템플릿과 같은 형식(date, R, side, why, m, sd, t_in, t_out)으로. combine() 용."""
    from datetime import timedelta as _td
    by_day, ds = data(period)
    out = []
    for d in ds:
        b1 = by_day[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        done = {1: False, -1: False}
        took = False
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = M.pull_at(b5, vw, i, side)
                if ref is None:
                    continue
                done[side] = True
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET) + _td(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                sd, _ = M.stop_dist(first[0][1], ref, side)
                if sd is None:
                    continue
                st_, e, R_, tx, why = M.track(b1, t_entry, side, sd)
                if st_ != "closed":
                    continue
                out.append(dict(date=d, R=R_, side=side, why=why, m=b5[i]["m"], sd=sd, t_in=t_entry, t_out=tx))
                took = True
                break
            if took:
                break
    return out


def combine(*lists):
    """여러 매매 목록을 한 계좌(포지션 하나)로 합친다. 먼저 진입한 것 우선, 같은 시각이면 앞 목록 우선.
    각 매매에 t_in·t_out 이 있어야 한다."""
    cand = []
    for pri, lst in enumerate(lists):
        for t in lst:
            if "t_in" not in t or "t_out" not in t:
                sys.exit("combine() 은 매매마다 t_in·t_out 이 필요합니다.")
            cand.append((t["t_in"], pri, t))
    cand.sort(key=lambda x: (x[0], x[1]))
    out, busy = [], None
    for t_in, pri, t in cand:
        if busy is not None and t_in < busy:
            continue
        out.append(t)
        busy = t["t_out"]
    return out


def judge(path, period, trades, days=None, note="", track="A"):
    """trades: dict(date, R, ...) 목록. days 를 안 주면 그 기간 전체 날짜.
    track: "A"(닫힘) · "B"(② 다듬기) · "C"(별개 새 매매 — trades 에 t_in·t_out(UTC datetime) 필수)."""
    guard(path)
    i = hid(path)
    if track not in ("A", "B", "C", "D"):
        sys.exit("track 은 A·B·C·D 중 하나")
    if track == "D":
        return _judge_d(path, period, trades, note)
    if track == "A" and period == "disc" and not any(x["id"] == i for x in _all("runs")):
        sys.exit("트랙 A 는 닫혔습니다. H.judge(..., track=\"B\") 또는 track=\"C\" 로 판정하세요.")
    if period not in ("disc", "hold"):
        sys.exit("자동 루프의 판정은 disc 또는 hold 만")
    done = [x for x in _all("runs") if x["id"] == i and x["period"] == period]
    if done:
        sys.exit(f"{i} 의 {period} 판정은 이미 기록됐습니다 ({done[0]['verdict']}). 다시 돌리지 않습니다.")
    if period == "hold":
        d0 = [x for x in _all("runs") if x["id"] == i and x["period"] == "disc"]
        if not d0 or d0[0]["verdict"] != "통과":
            sys.exit(f"{i} 는 찾기 기간을 통과하지 않아 확인 기간을 돌릴 수 없습니다.")
        used = [x for x in _all("runs") if x["period"] == "hold" and x.get("track", "A") == track]
        if len(used) >= HOLD_BUDGET[track]:
            sys.exit(f"트랙 {track} 의 확인 기간 예산({HOLD_BUDGET[track]}번)을 다 썼습니다. 새 날짜 데이터를 기다리세요.")
    if days is None:
        days = data(period)[1]
    base, _ = baseline(period)
    mb, m = metrics(base, days), metrics(trades, days)
    c = _check(m, mb["n"], stability=(period == "disc"), track=track, base_win=mb.get("win"))
    if track == "C":
        bw = base_windows(period)
        bad = 0
        for t in trades:
            if "t_in" not in t or "t_out" not in t:
                sys.exit("트랙 C 는 매매마다 t_in·t_out(UTC datetime)이 있어야 합니다.")
            w = bw.get(t["date"])
            if w and t["t_in"] < w[1] and t["t_out"] > w[0]:
                bad += 1
        c["② 매매와 시간 겹침 없음"] = bad == 0
        if bad:
            print(f"  ② 매매와 겹친 매매 {bad}회 — 겹치는 시간엔 진입하지 않도록 규칙에 넣어야 합니다.")
    verdict = "통과" if all(c.values()) else "불통과"
    fmt = lambda x: (f"{x['n']:>4}회  승률 {x['win']:.0%}  평균 {x['mean']:+.2f}R  합계 {x['sum']:+.1f}R  t {x['t']:.1f}"
                     f"  | 앞 {x['h1_n']}회 {x['h1_win']:.0%} {x['h1_mean']:+.2f}  뒤 {x['h2_n']}회 {x['h2_win']:.0%} {x['h2_mean']:+.2f}") if x.get("n") else "   0회"
    print(f"\n  [{i}] 트랙 {track} · {period} {days[0]}~{days[-1]} ({len(days)}일) · 비용 {COST * 100:.2f}%")
    print(f"  ② 기준선  {fmt(mb)}")
    print(f"  이 가설    {fmt(m)}")
    for k, v in c.items():
        print(f"   {'O' if v else 'X'} {k}")
    print(f"  판정: {verdict}")
    n_cmp = len({x['id'] for x in _all("runs")}) + (0 if any(x['id'] == i for x in _all("runs")) else 1)
    _append(RUNS, dict(id=i, track=track, period=period, verdict=verdict, at=datetime.now().isoformat(timespec="seconds"),
                       sha=_sha(path), base=mb, m=m, checks=c, note=note, comparisons=n_cmp))
    return verdict, m, mb


def champion():
    """시작 챔피언에서 출발해, 기록 순서대로 'D 통과 + 합계 ≥ 챔피언 + 2R' 인 가설이 나올 때만 바뀐다."""
    champ = CHAMPION_REF
    recs = sorted((x for x in _all("runs") if x.get("track") == "D" and x["verdict"] == "통과"), key=lambda x: x["at"])
    for x in recs:
        if x["id"] != champ[0] and x["m"]["sum"] >= champ[1] + PROMOTE_MARGIN:
            champ = (x["id"], x["m"]["sum"])
    return champ


def _judge_d(path, period, trades, note=""):
    i = hid(path)
    if period != "full":
        sys.exit("트랙 D 는 period=\"full\" (2025-10-01~2026-09-22) 로만 판정합니다.")
    done = [x for x in _all("runs") if x["id"] == i and x["period"] == "full"]
    if done:
        sys.exit(f"{i} 의 full 판정은 이미 기록됐습니다 ({done[0]['verdict']}). 다시 돌리지 않습니다.")
    if any("sd" not in t for t in trades):
        sys.exit("트랙 D 는 매매마다 sd(손절 폭, 비율)가 있어야 합니다 (비용 0.30% 점검용).")
    days = data("full")[1]
    base = base_trades("full")
    mb, m = metrics(base, days), metrics(trades, days)
    has = m.get("n", 0) > 0
    c = {"매매 수 ≥ ②×1.3": m.get("n", 0) >= D_TRADE_MULT * mb["n"],
         "합계 R ≥ ② 합계": has and m["sum"] >= mb["sum"],
         "승률 ≥ 50%": has and m["win"] >= D_WIN_MIN,
         "1회 평균 R > 0": has and m["mean"] > 0,
         "비용 0.30% 에도 평균 R > 0": has and m["mean_cost2"] > 0,
         "최대 낙폭 ≥ −8R": has and m["maxdd"] >= D_DD_MIN}
    verdict = "통과" if all(c.values()) else "불통과"
    champ = champion()
    fmt = lambda x: (f"{x['n']:>4}회  승률 {x['win']:.0%}  평균 {x['mean']:+.2f}R  합계 {x['sum']:+.1f}R  t {x['t']:.1f}"
                     f"  | 비용0.3% {x['mean_cost2']:+.2f}R  최대낙폭 {x['maxdd']:+.1f}R") if x.get("n") else "   0회"
    print(f"\n  [{i}] 트랙 D (돈 기준) · full {days[0]}~{days[-1]} ({len(days)}일) · 비용 {COST * 100:.2f}%")
    print(f"  ② 기준선  {fmt(mb)}")
    print(f"  이 가설    {fmt(m)}")
    for k, v in c.items():
        print(f"   {'O' if v else 'X'} {k}")
    print(f"  판정: {verdict}" + (f"  (챔피언 {champ[0]} {champ[1]:+.1f}R 대비 {m['sum'] - champ[1]:+.1f}R)" if has else ""))
    n_cmp = len({x['id'] for x in _all("runs")}) + 1
    _append(RUNS, dict(id=i, track="D", period="full", verdict=verdict, at=datetime.now().isoformat(timespec="seconds"),
                       sha=_sha(path), base=mb, m=m, checks=c, note=note, comparisons=n_cmp))
    return verdict, m, mb


def judge_e(path, trades, trades_old, family, note=""):
    """트랙 E 판정. trades = full 기간 매매, trades_old = 과거 1년(참고). 매매마다 date·R·side·sd·t_in·t_out."""
    guard(path)
    i = hid(path)
    fam = str(family).strip()
    if not fam:
        sys.exit("트랙 E 는 family(계열 이름)가 필요합니다.")
    done = [x for x in _all("runs") if x["id"] == i]
    if done:
        sys.exit(f"{i} 는 이미 판정됐습니다 ({done[0]['verdict']}). 다시 돌리지 않습니다.")
    used = [x for x in _all("runs") if x.get("track") == "E" and x.get("family") == fam]
    if len(used) >= E_FAMILY_MAX:
        sys.exit(f"계열 '{fam}' 은 이미 {len(used)}번 판정했습니다(최대 {E_FAMILY_MAX}). 새 계열로 가세요.")
    for t in list(trades) + list(trades_old):
        if any(k not in t for k in ("sd", "t_in", "t_out")):
            sys.exit("트랙 E 는 매매마다 sd·t_in·t_out 이 있어야 합니다 (lib_ta.trade() 결과를 그대로 쓰면 됨).")
    days, days_o = data("full")[1], data("old")[1]
    a, b = PERIODS["full"]
    if any(not (a <= t["date"] <= b) for t in trades):
        sys.exit("trades 에 full 기간 밖 날짜가 있습니다.")
    base, base_o = base_trades("full"), base_trades("old")
    mb, m = metrics(base, days), metrics(trades, days)
    mbo, mo = metrics(base_o, days_o), metrics(trades_old, days_o)
    has = m.get("n", 0) > 0
    c = {f"매매 수 ≥ {E_MIN_N}회": m.get("n", 0) >= E_MIN_N,
         "합계 R > ② 합계": has and m["sum"] > mb["sum"],
         "1회 평균 R > 0": has and m["mean"] > 0,
         "비용 0.30% 에도 평균 R > 0": has and m["mean_cost2"] > 0,
         "최대 낙폭 ≥ −8R": has and m["maxdd"] >= D_DD_MIN}
    verdict = "통과" if all(c.values()) else "불통과"
    fmt = lambda x: (f"{x['n']:>4}회  승률 {x['win']:.0%}  평균 {x['mean']:+.2f}R  합계 {x['sum']:+.1f}R  t {x['t']:.1f}"
                     f"  | 비용0.3% {x['mean_cost2']:+.2f}R  최대낙폭 {x['maxdd']:+.1f}R") if x.get("n") else "   0회"
    print(f"\n  [{i}] 트랙 E (새 방향) · 계열 {fam} · full {days[0]}~{days[-1]} ({len(days)}일) · 비용 {COST * 100:.2f}%")
    print(f"  ② 기준선  {fmt(mb)}")
    print(f"  이 가설    {fmt(m)}")
    for k, v in c.items():
        print(f"   {'O' if v else 'X'} {k}")
    print(f"  판정: {verdict}  (계열 '{fam}' {len(used) + 1}/{E_FAMILY_MAX}번째)")
    print(f"  참고 · 과거 1년 {days_o[0]}~{days_o[-1]} ({len(days_o)}일) — 통과 조건 아님")
    print(f"  ② 과거    {fmt(mbo)}")
    print(f"  이 가설    {fmt(mo)}")
    n_cmp = len({x['id'] for x in _all("runs")}) + 1
    _append(RUNS, dict(id=i, track="E", family=fam, period="full", verdict=verdict,
                       at=datetime.now().isoformat(timespec="seconds"), sha=_sha(path), base=mb, m=m,
                       base_old=mbo, m_old=mo, checks=c, note=note, comparisons=n_cmp))
    return verdict, m, mo


def judge_f(path, trades, family, note=""):
    """트랙 F 판정 (2026-10-05 사용자 결정 '스스로 발전하는 방법'). trades = oos 기간(2025-04-01~2026-09-22) 매매.
    매 순간의 결정은 그 이전 데이터로만 해야 한다(워크포워드). 같은 기간 ② 와 비교하고, 앞(2025-04~09)·뒤(2025-10~) 를 따로 본다."""
    guard(path)
    i = hid(path)
    fam = str(family).strip()
    if not fam:
        sys.exit("트랙 F 는 family(계열 이름)가 필요합니다.")
    done = [x for x in _all("runs") if x["id"] == i]
    if done:
        sys.exit(f"{i} 는 이미 판정됐습니다 ({done[0]['verdict']}). 다시 돌리지 않습니다.")
    used = [x for x in _all("runs") if x.get("track") == "F" and x.get("family") == fam]
    if len(used) >= F_FAMILY_MAX:
        sys.exit(f"계열 '{fam}' 은 이미 {len(used)}번 판정했습니다(최대 {F_FAMILY_MAX}). 새 계열로 가세요.")
    a, b = PERIODS["oos"]
    for t in trades:
        if any(k not in t for k in ("sd", "t_in", "t_out")):
            sys.exit("트랙 F 는 매매마다 sd·t_in·t_out 이 있어야 합니다.")
        if not (a <= t["date"] <= b):
            sys.exit("trades 에 oos 기간 밖 날짜가 있습니다.")
    days = data("oos")[1]
    cut = date(2025, 10, 1)
    base = base_trades("oos")
    mb, m = metrics(base, days), metrics(trades, days)
    d1, d2 = [d for d in days if d < cut], [d for d in days if d >= cut]
    m1 = metrics([t for t in trades if t["date"] < cut], d1)
    m2 = metrics([t for t in trades if t["date"] >= cut], d2)
    b1 = metrics([t for t in base if t["date"] < cut], d1)
    b2 = metrics([t for t in base if t["date"] >= cut], d2)
    has = m.get("n", 0) > 0
    c = {f"매매 수 ≥ {F_MIN_N}회": m.get("n", 0) >= F_MIN_N,
         "합계 R > 같은 기간 ②": has and m["sum"] > mb["sum"],
         "1회 평균 R > 0": has and m["mean"] > 0,
         "비용 0.30% 에도 평균 R > 0": has and m["mean_cost2"] > 0,
         f"최대 낙폭 ≥ {F_DD_MIN}R": has and m["maxdd"] >= F_DD_MIN,
         "앞(2025-04~09)·뒤(2025-10~) 모두 합계 > 0": m1.get("n", 0) > 0 and m2.get("n", 0) > 0 and m1["sum"] > 0 and m2["sum"] > 0}
    verdict = "통과" if all(c.values()) else "불통과"
    fmt = lambda x: (f"{x['n']:>4}회  승률 {x['win']:.0%}  평균 {x['mean']:+.2f}R  합계 {x['sum']:+.1f}R  t {x['t']:.1f}"
                     f"  | 비용0.3% {x['mean_cost2']:+.2f}R  최대낙폭 {x['maxdd']:+.1f}R") if x.get("n") else "   0회"
    print(f"\n  [{i}] 트랙 F (워크포워드) · 계열 {fam} · oos {days[0]}~{days[-1]} ({len(days)}일) · 비용 {COST * 100:.2f}%")
    print(f"  ② 같은 기간 {fmt(mb)}")
    print(f"  이 가설      {fmt(m)}")
    print(f"    앞 2025-04~09  가설 {fmt(m1)}  | ② {fmt(b1)}")
    print(f"    뒤 2025-10~    가설 {fmt(m2)}  | ② {fmt(b2)}")
    for k, v in c.items():
        print(f"   {'O' if v else 'X'} {k}")
    print(f"  판정: {verdict}  (계열 '{fam}' {len(used) + 1}/{F_FAMILY_MAX}번째)")
    n_cmp = len({x['id'] for x in _all("runs")}) + 1
    _append(RUNS, dict(id=i, track="F", family=fam, period="oos", verdict=verdict,
                       at=datetime.now().isoformat(timespec="seconds"), sha=_sha(path), base=mb, m=m,
                       m_front=m1, m_back=m2, base_front=b1, base_back=b2, checks=c, note=note, comparisons=n_cmp))
    return verdict, m


def judge_h(path, trades, family, note=""):
    """트랙 H 판정 (2026-10-05, 사용자 실제 환경: 비트겟 SOXLUSDT 무기한, 지정가 진입, 왕복 비용 0.08%).
    trades = oos(2025-04-01~2026-09-22) 매매, 비용 0.08% 로 계산된 R (lib_h.trade_limit 또는 lib_ta.trade(cost=0.0008)).
    ② 기준선도 같은 비용으로 다시 계산해 비교. 비용 두 배 점검은 0.16%.
    2026-10-05 사용자 결정: 앞 구간(2025-04~09)·이전(2024-10~2025-03) 성적은 고지만 하고 통과 조건에서 뺀다
    (사용자 예측: 그때와 다른 상승장이 다시 온다). 이 결정 전에 판정된 h101~h124 는 rescore_h.py 로 새 기준 재채점."""
    import lib_h as LH
    guard(path)
    i = hid(path)
    fam = str(family).strip()
    if not fam:
        sys.exit("트랙 H 는 family(계열 이름)가 필요합니다.")
    if any(x["id"] == i for x in _all("runs")):
        sys.exit(f"{i} 는 이미 판정됐습니다. 다시 돌리지 않습니다.")
    used = [x for x in _all("runs") if x.get("track") == "H" and x.get("family") == fam]
    if len(used) >= F_FAMILY_MAX:
        sys.exit(f"계열 '{fam}' 은 이미 {len(used)}번 판정했습니다(최대 {F_FAMILY_MAX}).")
    a, b = PERIODS["oos"]
    for t in trades:
        if any(k not in t for k in ("sd", "t_in", "t_out")):
            sys.exit("트랙 H 는 매매마다 sd·t_in·t_out 이 있어야 합니다.")
        if not (a <= t["date"] <= b):
            sys.exit("trades 에 oos 기간 밖 날짜가 있습니다.")
        if t["date"].weekday() >= 5:
            sys.exit("주말 매매가 있습니다(사용자는 주말 매매 안 함).")
    days = data("oos")[1]
    cut = date(2025, 10, 1)
    base = [dict(t, R=LH.R_at_cost(t, LH.COST_H)) for t in base_trades("oos")]
    mb, m = metrics(base, days), metrics(trades, days)
    d1, d2 = [d for d in days if d < cut], [d for d in days if d >= cut]
    m1 = metrics([t for t in trades if t["date"] < cut], d1)
    m2 = metrics([t for t in trades if t["date"] >= cut], d2)
    b1 = metrics([t for t in base if t["date"] < cut], d1)
    b2 = metrics([t for t in base if t["date"] >= cut], d2)
    has = m.get("n", 0) > 0
    c2 = st.mean([LH.R_at_cost(t, LH.COST_H2, LH.COST_H) for t in trades]) if has else float("nan")
    c = {f"매매 수 ≥ {F_MIN_N}회": m.get("n", 0) >= F_MIN_N,
         "합계 R > 같은 기간 ②(같은 비용)": has and m["sum"] > mb["sum"],
         "1회 평균 R > 0": has and m["mean"] > 0,
         "비용 0.16% 에도 평균 R > 0": has and c2 > 0,
         f"최대 낙폭 ≥ {F_DD_MIN}R": has and m["maxdd"] >= F_DD_MIN}
    # 2026-10-05 사용자 결정: 앞 구간(2025-04~09)·그 이전(2024-10~2025-03) 성적은 '고지만' 하고 거르는 기준으로 쓰지 않는다.
    front_ok = m1.get("n", 0) > 0 and m2.get("n", 0) > 0 and m1["sum"] > 0 and m2["sum"] > 0
    verdict = "통과" if all(c.values()) else "불통과"
    fmt = lambda x: (f"{x['n']:>4}회  승률 {x['win']:.0%}  평균 {x['mean']:+.2f}R  합계 {x['sum']:+.1f}R  t {x['t']:.1f}"
                     f"  최대낙폭 {x['maxdd']:+.1f}R") if x.get("n") else "   0회"
    print(f"\n  [{i}] 트랙 H (실제 조건: 비용 0.08%) · 계열 {fam} · oos {days[0]}~{days[-1]} ({len(days)}일)")
    print(f"  ② 같은 기간 {fmt(mb)}")
    print(f"  이 가설      {fmt(m)}  | 비용 0.16% 평균 {c2:+.2f}R")
    print(f"    앞 2025-04~09  가설 {fmt(m1)}  | ② {fmt(b1)}")
    print(f"    뒤 2025-10~    가설 {fmt(m2)}  | ② {fmt(b2)}")
    for k, v in c.items():
        print(f"   {'O' if v else 'X'} {k}")
    print(f"  판정: {verdict}  (계열 '{fam}' {len(used) + 1}/{F_FAMILY_MAX}번째)")
    print(f"  고지(판정 아님): 앞(2025-04~09)·뒤 모두 플러스 = {'예' if front_ok else '아니오'} — 약한 구간 성적은 보고서에 반드시 적는다")
    if has:
        LH.report_accounts(trades, "이 가설")
        LH.report_accounts(base, "②    ")
    n_cmp = len({x['id'] for x in _all("runs")}) + 1
    _append(RUNS, dict(id=i, track="H", family=fam, period="oos", verdict=verdict,
                       at=datetime.now().isoformat(timespec="seconds"), sha=_sha(path), base=mb, m=m,
                       m_front=m1, m_back=m2, base_front=b1, base_back=b2, mean_cost016=c2, checks=c, front_back_both_positive=front_ok, note=note,
                       comparisons=n_cmp))
    return verdict, m


def status():
    runs = _all("runs")
    ids = sorted({x["id"] for x in runs})
    print(f"잠긴 가설 {len(_all('locks'))}개 · 판정한 가설 {len(ids)}개 (자동 루프 누적 비교 횟수, 이전 연구 약 51회 별도)")
    for x in runs:
        m = x["m"]
        s = f"{m['n']}회 승률 {m['win']:.0%} 평균 {m['mean']:+.2f}R" if m.get("n") else "0회"
        print(f"  {x['id']:<32} {x.get('track', 'A')} {x['period']:<5} {x['verdict']:<4} {s}")
    for tk in "ABC":
        h = sum(1 for x in runs if x["period"] == "hold" and x.get("track", "A") == tk)
        n = len({x["id"] for x in runs if x.get("track", "A") == tk})
        print(f"  트랙 {tk}: 가설 {n}개 · 확인 기간 사용 {h}/{HOLD_BUDGET[tk]}")
    dp = [x for x in runs if x.get("track") == "D"]
    ch = champion()
    print(f"  트랙 D: 가설 {len(dp)}개 · 통과 {sum(x['verdict'] == '통과' for x in dp)}개 · 챔피언 {ch[0]} ({ch[1]:+.1f}R)")
    ep = [x for x in runs if x.get("track") == "E"]
    fams = {}
    for x in ep:
        fams[x["family"]] = fams.get(x["family"], 0) + 1
    hp = [x for x in runs if x.get("track") == "H"]
    print(f"  트랙 H: 가설 {len(hp)}개 · 통과 {sum(x['verdict'] == '통과' for x in hp)}개")
    fp = [x for x in runs if x.get("track") == "F"]
    print(f"  트랙 F: 가설 {len(fp)}개 · 통과 {sum(x['verdict'] == '통과' for x in fp)}개")
    print(f"  트랙 E: 가설 {len(ep)}개 · 통과 {sum(x['verdict'] == '통과' for x in ep)}개 · 계열 {len(fams)}개 {fams}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "lock":
        lock(sys.argv[2], " ".join(sys.argv[3:]))
    elif cmd == "baseline":
        for p in ("disc", "hold", "full"):
            b, ds = baseline(p)
            m = metrics(b, ds)
            print(f"  {p} {ds[0]}~{ds[-1]} {len(ds)}일 · ② {m['n']}회 승률 {m['win']:.0%} 평균 {m['mean']:+.2f}R"
                  f" · 통과에 필요한 매매 수 {math.ceil(TRADE_MULT * m['n'])}회 이상")
    else:
        status()
