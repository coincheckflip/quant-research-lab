# -*- coding: utf-8 -*-
"""
f015_ob_15m — 오더블럭(15분봉에서 정의, 5분봉 마감으로 터치 확인)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-OB-15M   (적응형 아님 — 고정 규칙. oos 그대로 판정)
  구조 돌파 봉·OB 정의는 f014 와 같되 15분봉에서: 스윙(좌우 3봉) · ATR 14봉 · 몸통 ≥ ATR×1.5 · OB = 돌파 직전 최대 10봉 안 마지막 반대색 봉(그날 봉만).
  유효 기간 = 돌파 15분봉이 끝난 시각부터 8봉(120분).
  터치·진입: 돌파 15분봉이 끝난 뒤의 5분봉 중 처음 OB 구간에 닿은 봉(상승: 저가 ≤ OB 고가). 그 5분봉 종가가 OB 저가 위(하락은 OB 고가 아래)면
      다음 5분봉 시가에 진입, 아니면 소멸. 손절 = OB 저가 ×(1−0.001) (하락: 고가 ×1.001), 익절 2R, 보유 120분, 하루 최대 2회, 포지션 하나.
  왜 통할 것 같은가: 15분봉 OB 는 5분봉보다 노이즈가 덜하고 기관 구간이 더 크다는 SMC 주장.
  왜 안 통할 것 같은가: 15분봉 몸통 ≥ 1.5 ATR 돌파 자체가 드물어 매매 수가 모자라고, OB 구간이 넓어 손절폭이 커 R 이 작다.
  사후 착시 위험: 낮음~중간 (f014 의 시간 단위만 바꾼 같은 아이디어 — 독립 증거 아님).

트랙 F. 실행
  sh research/py.sh research/tests/f015_ob_15m.py --smoke
  python3 research/harness.py lock research/tests/f015_ob_15m.py "설명"
  sh research/py.sh research/tests/f015_ob_15m.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-OB-15M"
SW_L = SW_R = 3
ATR_N, BODY_K = 14, 1.5
BACK_OB, VALID_MIN = 10, 120
STOP_PAD, TP_R, HOLD, MAX_DAY = 0.001, 2.0, 120, 2
OOS_A, OOS_B = H.PERIODS["oos"]


def find_obs(by_day, days_all, d):
    """그날 15분봉에서 만든 OB 목록 (born_m = 돌파 15분봉이 끝나는 분)"""
    bs, i0 = T.bars_hist(by_day, days_all, d, 15, back=3)
    if i0 >= len(bs):
        return []
    atr = T.atr(bs, ATR_N)
    obs = []
    for j in range(i0, len(bs)):
        b = bs[j]
        if j < 1 or atr[j - 1] is None:
            continue
        if abs(b["c"] - b["o"]) < BODY_K * atr[j - 1]:
            continue
        sw = T.swing_points(bs[:j], SW_L, SW_R)
        for side, kind in ((1, "H"), (-1, "L")):
            lv = [s for s in sw if s[1] == kind]
            if not lv:
                continue
            px = lv[-1][2]
            if side > 0 and not (b["c"] > px and b["c"] > b["o"]):
                continue
            if side < 0 and not (b["c"] < px and b["c"] < b["o"]):
                continue
            for q in range(j - 1, max(j - 1 - BACK_OB, i0 - 1), -1):
                bq = bs[q]
                if (bq["c"] < bq["o"]) if side > 0 else (bq["c"] > bq["o"]):
                    obs.append(dict(side=side, lo=bq["l"], hi=bq["h"], born_m=b["m"] + 15))
                    break
    return obs


def day_trades(by_day, days_all, d):
    obs = find_obs(by_day, days_all, d)
    if not obs:
        return []
    b5 = T.bars(by_day[d], d, 5)
    out, pending = [], list(obs)
    for j, b in enumerate(b5):
        for ob in list(pending):
            if b["m"] < ob["born_m"]:
                continue
            if b["m"] >= ob["born_m"] + VALID_MIN:
                pending.remove(ob)
                continue
            hit = (b["l"] <= ob["hi"]) if ob["side"] > 0 else (b["h"] >= ob["lo"])
            if not hit:
                continue
            pending.remove(ob)
            ok = (b["c"] > ob["lo"]) if ob["side"] > 0 else (b["c"] < ob["hi"])
            if not ok or len(out) >= MAX_DAY or j + 1 >= len(b5):
                continue
            m_in = b["m"] + 5
            if out and T.t_utc(d, m_in) < out[-1]["t_out"]:
                continue
            stop = ob["lo"] * (1 - STOP_PAD) if ob["side"] > 0 else ob["hi"] * (1 + STOP_PAD)
            t = T.trade(by_day[d], d, m_in, ob["side"], stop=stop, tp_R=TP_R, hold=HOLD, tag=FAMILY)
            if t:
                out.append(t)
    return out


def run(by_day, days):
    _, days_all = H.all_days()
    tr = []
    for d in days:
        tr += day_trades(by_day, days_all, d)
    return tr


def oos_trades(smoke=False):
    by, days = H.data("oos")
    if smoke:
        days = [d for d in days if d <= date(2025, 4, 30)]
    return run(by, days)


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회", [(str(t['date']), t['side'], t['why'], round(t['R'], 2)) for t in tr][:8])
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
