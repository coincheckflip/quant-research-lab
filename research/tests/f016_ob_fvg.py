# -*- coding: utf-8 -*-
"""
f016_ob_fvg — 공정가치갭(FVG) 첫 되돌림 진입 (5분봉)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-OB-FVG   (적응형 아님 — 고정 규칙. oos 그대로 판정)
  FVG: 연속 5분봉 3개(k−2, k−1, k)에서 봉 k−2 고가 < 봉 k 저가(상승 갭), 가운데 봉 k−1 이 양봉이고 몸통 ≥ ATR(14, k−2 시점)×1.5. 세 봉 모두 그날 봉.
      갭 구간 = [봉 k−2 고가, 봉 k 저가]. 하락 FVG 는 대칭(봉 k−2 저가 > 봉 k 고가, 가운데 음봉).
  진입: 봉 k 다음 봉부터 24봉 안에서 처음 갭 구간에 닿은 봉(상승: 저가 ≤ 갭 상단=봉 k 저가). 그 봉 종가 ≥ 갭 하단(봉 k−2 고가)이면 다음 봉 시가 롱,
      종가가 갭 아래면 소멸. 손절 = 봉 k−2 저가(하락: 고가), 익절 2R, 보유 120분, 하루 최대 2회, 포지션 하나. 첫 터치만.
  왜 통할 것 같은가: 큰 몸통 급등이 남긴 '메우지 않은 가격대'를 되돌림이 채우고 반등한다는 SMC 개념.
  왜 안 통할 것 같은가: 갭이 크면 손절(봉 k−2 저가)이 멀어 R 이 작고, 급등 뒤 되돌림이 갭을 뚫고 추세를 반전하기도 한다.
  사후 착시 위험: 낮음 (queue_f 정의 그대로).

트랙 F. 실행
  sh research/py.sh research/tests/f016_ob_fvg.py --smoke
  python3 research/harness.py lock research/tests/f016_ob_fvg.py "설명"
  sh research/py.sh research/tests/f016_ob_fvg.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-OB-FVG"
ATR_N, BODY_K, VALID = 14, 1.5, 24
TP_R, HOLD, MAX_DAY = 2.0, 120, 2
OOS_A, OOS_B = H.PERIODS["oos"]


def day_trades(by_day, days_all, d):
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    if i0 >= len(bs):
        return []
    atr = T.atr(bs, ATR_N)
    out, pending = [], []
    for j in range(i0, len(bs)):
        b = bs[j]
        for g in list(pending):
            if j <= g["born"]:
                continue
            if j - g["born"] > VALID:
                pending.remove(g)
                continue
            hit = (b["l"] <= g["top"]) if g["side"] > 0 else (b["h"] >= g["bot"])
            if not hit:
                continue
            pending.remove(g)
            ok = (b["c"] >= g["bot"]) if g["side"] > 0 else (b["c"] <= g["top"])
            if not ok or len(out) >= MAX_DAY or j + 1 >= len(bs):
                continue
            m_in = b["m"] + 5
            if out and T.t_utc(d, m_in) < out[-1]["t_out"]:
                continue
            t = T.trade(by_day[d], d, m_in, g["side"], stop=g["stop"], tp_R=TP_R, hold=HOLD, tag=FAMILY)
            if t:
                out.append(t)
        if j - 2 < i0 or atr[j - 2] is None:
            continue
        a, m, c = bs[j - 2], bs[j - 1], b
        body = abs(m["c"] - m["o"])
        if body < BODY_K * atr[j - 2]:
            continue
        if m["c"] > m["o"] and a["h"] < c["l"]:
            pending.append(dict(side=1, bot=a["h"], top=c["l"], stop=a["l"], born=j))
        elif m["c"] < m["o"] and a["l"] > c["h"]:
            pending.append(dict(side=-1, bot=c["h"], top=a["l"], stop=a["h"], born=j))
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
