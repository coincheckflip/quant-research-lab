# -*- coding: utf-8 -*-
"""
research/eye/card.py — 가설 하나의 '자세한 탈락(또는 통과) 카드'를 research/cards/hNNN.md 로 쓴다.
"탈락" 한 줄로 끝내지 않고, 운영자이 차트를 열어 "아 이 수치보단 이 정도가 맞았겠다" 를 적을 수 있게 만든다.

가설 파일 끝에서:
    verdict, m, mb = H.judge(__file__, period, trades)
    card.write(__file__, period, verdict, m, mb, trades, funnel=fn.summary(), meta=META, shadow=shadow_fn)

trades 원소: dict(date, R, side, why, m, sd, [entry], [feat: {이름: 값}])  — m = 신호 봉 시작(개장 후 분)
META: dict(family="eye"|"explore", source="근거가 된 운영자 타점/아이디어", parent="hNNN 또는 None",
           conds=[(조건 이름, 문턱, "왜 이 값인가 — 운영자 타점 몇 개에서 본 값 등")], stop="손절 방식", exit="청산 방식")
shadow(cand) → R 또는 None : 단독 탈락 후보를 '그 조건만 풀었다면' 매매했을 때의 R (참고용, 판정과 무관)
"""
import statistics as st
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ET, KST = ZoneInfo("America/New_York"), ZoneInfo("Asia/Seoul")
CARDS = Path(__file__).resolve().parents[1] / "cards"


def kst(d, m):
    """신호 봉 시작 m(개장 후 분) → 진입 시각(봉 끝) KST 'MM-DD HH:MM'"""
    if isinstance(d, str):
        d = datetime.fromisoformat(d).date()
    t = datetime(d.year, d.month, d.day, 9, 30, tzinfo=ET) + timedelta(minutes=m + 5)
    return t.astimezone(KST).strftime("%m-%d %H:%M")


def _wr(x):
    return sum(r > 0 for r in x) / len(x) if x else float("nan")


def _row(name, x):
    if not x:
        return f"| {name} | 0 | - | - | - |"
    return f"| {name} | {len(x)} | {_wr(x):.0%} | {st.mean(x):+.2f} | {sum(x):+.1f} |"


def _q(vals):
    v = sorted(x for x in vals if isinstance(x, (int, float)) and x == x)
    if not v:
        return "-"
    pick = lambda p: v[min(len(v) - 1, int(p * (len(v) - 1) + 0.5))]
    return f"최소 {v[0]:.3g} · 25% {pick(.25):.3g} · 중앙 {pick(.5):.3g} · 75% {pick(.75):.3g} · 최대 {v[-1]:.3g}"


def write(path, period, verdict, m, mb, trades, funnel=None, meta=None, shadow=None):
    meta = meta or {}
    hid = Path(path).stem
    CARDS.mkdir(exist_ok=True)
    out = CARDS / f"{hid}.md"
    R = [t["R"] for t in trades]
    L = []
    w = L.append
    w(f"# {hid} — {period} 판정: **{verdict}**  ({datetime.now():%Y-%m-%d %H:%M})")
    w("")
    w(f"- 계열: **{'내 눈(운영자 타점)' if meta.get('family') == 'eye' else '일반 탐색'}** · 부모 가설: {meta.get('parent') or '없음'}")
    w(f"- 근거: {meta.get('source', '-')}")
    w(f"- 손절: {meta.get('stop', '-')} · 청산: {meta.get('exit', '-')}")
    w("")
    # 1. 기준과의 거리
    w("## 1. 기준과의 거리 (몇 개가 모자랐나)")
    need_n = 1.3 * mb.get("n", 0)
    if m.get("n"):
        wins = sum(r > 0 for r in R)
        d_mode = "maxdd" in m                     # 트랙 D (돈 기준, full 기간) 인지
        win_need = 0.50 if d_mode else 0.60
        need_w = max(0, int(win_need * m["n"] + 0.999) - wins)
        w(f"| 항목 | 이 가설 | 필요 | 차이 |")
        w(f"|---|---|---|---|")
        w(f"| 매매 수 | {m['n']} | {need_n:.0f}+ (② {mb.get('n')}회×1.3) | {m['n'] - need_n:+.0f} |")
        w(f"| 승률 | {m['win']:.0%} | {win_need:.0%}+ | {(m['win'] - win_need) * 100:+.0f}%p → 진 매매 {need_w}개가 이겼어야 함 |")
        w(f"| 평균 R | {m['mean']:+.2f} | > 0 (② {mb.get('mean', 0):+.2f}) | |")
        if d_mode:
            w(f"| 합계 R | {m['sum']:+.1f} | ≥ ② {mb.get('sum', 0):+.1f} | {m['sum'] - mb.get('sum', 0):+.1f} |")
            w(f"| 비용 0.30% 평균 R | {m.get('mean_cost2', float('nan')):+.2f} | > 0 | |")
            w(f"| 최대 낙폭 | {m.get('maxdd', float('nan')):+.1f}R | ≥ −8R (② {mb.get('maxdd', float('nan')):+.1f}R) | |")
        else:
            w(f"| 합계 R | {m['sum']:+.1f} | (② {mb.get('sum', 0):+.1f}) | |")
        if "h1_win" in m:
            w(f"| 앞 절반 (참고) | {m['h1_n']}회 {m['h1_win']:.0%} {m['h1_mean']:+.2f}R | {'(D는 판정 아님)' if d_mode else '55%+, >0'} | |")
            w(f"| 뒤 절반 (참고) | {m['h2_n']}회 {m['h2_win']:.0%} {m['h2_mean']:+.2f}R | {'(D는 판정 아님)' if d_mode else '55%+, >0'} | |")
    else:
        w("매매 0회 — 조건이 너무 좁다. 아래 깔때기에서 어디서 다 떨어졌는지 볼 것.")
    w("")
    # 2. 깔때기
    if funnel:
        w("## 2. 깔때기 — 조건마다 '처음 떨어진' 후보 수")
        w(f"후보 {funnel['n_cand']}개 → 모든 조건 통과 {funnel['n_pass']}개 (그중 포지션 겹침·손절폭 등으로 실제 매매 {len(trades)}회)")
        w("")
        w("| 순서 | 조건 | 여기서 떨어짐 | 이 조건 하나 때문에만 떨어짐 |")
        w("|---|---|---|---|")
        for k, name in enumerate(funnel["order"], 1):
            w(f"| {k} | {name} | {funnel['first_fail'][name]} | {len(funnel['solo'][name])} |")
        w("")
        w("## 3. 아깝게 탈락 — 다른 조건은 다 맞았는데 이 조건 하나로 빠진 자리")
        w("차트에서 이 시각들을 열어 보고, '내 눈엔 들어갈 자리였다/아니었다'를 아래 6번 칸에 적어 주세요.")
        for name in funnel["order"]:
            sol = funnel["solo"][name]
            if not sol:
                continue
            thr = sol[0].get("thr")
            w("")
            w(f"### {name} (문턱 {thr}) — {len(sol)}개")
            w(f"- 그 자리들의 값: {_q([s['val'] for s in sol])}")
            if shadow:
                rs = [r for r in (shadow(s) for s in sol) if r is not None]
                if rs:
                    w(f"- 참고(판정과 무관): 이 조건만 풀었다면 {len(rs)}회 승률 {_wr(rs):.0%} 평균 {st.mean(rs):+.2f}R")
            w("")
            w("(문턱에 가장 가까웠던 순 · 하루에 하나씩)")
            w("")
            w("| KST | 방향 | 가격 | 값 | 문턱 |")
            w("|---|---|---|---|---|")
            try:
                tnum = float(str(thr).split()[-1])
            except (ValueError, IndexError):
                tnum = None
            seen, pick = set(), []
            key = (lambda s: abs(s["val"] - tnum)) if tnum is not None else (lambda s: 0)
            for s in sorted(sol, key=lambda s: key(s) if isinstance(s["val"], (int, float)) else 9e9):
                if s["date"] in seen:
                    continue                      # 하루에 하나만 (문턱에 가장 가까운 것)
                seen.add(s["date"]); pick.append(s)
                if len(pick) >= 10:
                    break
            for s in pick:
                v = s["val"]
                w(f"| {kst(s['date'], s['m'])} | {'롱' if s['side'] > 0 else '숏'} | {s['price']:.2f} | {v:.4g} | {s['thr']} |" if isinstance(v, (int, float)) else
                  f"| {kst(s['date'], s['m'])} | {'롱' if s['side'] > 0 else '숏'} | {s['price']:.2f} | {v} | {s['thr']} |")
        w("")
    # 4. 쪼개 보기
    if trades:
        w("## 4. 쪼개 보기")
        w("| 묶음 | 매매 | 승률 | 평균 R | 합계 R |")
        w("|---|---|---|---|---|")
        w(_row("전체", R))
        w(_row("롱", [t["R"] for t in trades if t["side"] > 0]))
        w(_row("숏", [t["R"] for t in trades if t["side"] < 0]))
        for a, b, lab in ((0, 30, "개장~30분"), (30, 90, "30~90분"), (90, 180, "90~180분"), (180, 300, "180~300분"), (300, 400, "300분~")):
            w(_row(f"신호 {lab}", [t["R"] for t in trades if a <= t.get("m", -1) < b]))
        whys = sorted({t.get("why") for t in trades})
        for y in whys:
            w(_row(f"청산: {y}", [t["R"] for t in trades if t.get("why") == y]))
        w("")
        # 결과 견제 4가지
        w("## 5. 결과 견제")
        c30 = [t["R"] - 0.0015 / t["sd"] for t in trades if t.get("sd")]
        days = {}
        for t in trades:
            days[t["date"]] = days.get(t["date"], 0) + t["R"]
        top3 = set(sorted(days, key=days.get, reverse=True)[:3])
        wo = [t["R"] for t in trades if t["date"] not in top3]
        w(f"- 비용 0.30% 로 다시: 평균 {st.mean(c30):+.2f}R" if c30 else "- 비용 0.30%: 손절폭 정보 없음")
        w(f"- 상위 3일({', '.join(str(x) for x in sorted(top3))}) 빼면: {len(wo)}회 평균 {st.mean(wo):+.2f}R" if wo else "- 상위 3일 빼면 매매 없음")
        w(f"- 롱 {sum(t['side'] > 0 for t in trades)} / 숏 {sum(t['side'] < 0 for t in trades)}")
        w("- 미래 정보 점검: (클로드가 코드를 다시 읽고 여기에 한 줄로 적는다)")
        w("")
        w("### 가장 크게 진 5회 / 가장 크게 이긴 5회 (차트 확인용)")
        w("| 구분 | KST | 방향 | R | 청산 | 그때 값 |")
        w("|---|---|---|---|---|---|")
        srt = sorted(trades, key=lambda t: t["R"])
        for lab, grp in (("패", [t for t in srt if t["R"] <= 0][:5]), ("승", [t for t in srt[::-1] if t["R"] > 0][:5])):
            for t in grp:
                ft = t.get("feat") or {}
                fs = " · ".join(f"{k}={v:.3g}" for k, v in list(ft.items())[:5] if isinstance(v, (int, float)))
                w(f"| {lab} | {kst(t['date'], t.get('m', 0))} | {'롱' if t['side'] > 0 else '숏'} | {t['R']:+.2f} | {t.get('why', '')} | {fs} |")
        w("")
    # 6. 운영자 확인 칸
    w("## 6. 운영자 확인 칸 (여기에 적으면 다음 묶음이 새 가설로 만든다)")
    w("형식: `조건 이름: 지금 문턱 → 내 눈엔 ___ (이유)` 또는 `MM-DD HH:MM: 들어갈 자리였다/아니었다 (이유)`")
    for name, thr, why in meta.get("conds", []):
        w(f"- {name}: 지금 {thr} (정한 이유: {why}) → 내 눈엔: ")
    w("- 손절 방식: 지금 " + str(meta.get("stop", "-")) + " → 내 눈엔: ")
    w("- 기타: ")
    w("")
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"  카드: {out}")
    return out
