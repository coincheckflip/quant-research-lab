# -*- coding: utf-8 -*-
"""
f036_orb_switch — 오프닝 레인지(15분) 돌파를 '따라갈까 / 거스를까'를 직전 20일 성적으로 갈아탄다 (가짜 돌파 vs 진짜 돌파를 시장이 정하게)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-ORB-SWITCH
  신호: 09:45(m=15) 이후 첫 5분봉 종가가 개장 15분(09:30~09:45) 고가 위면 +1, 저가 아래면 −1 (신호 봉 시작 m = 15~120 안에서만, 하루 첫 신호만). 진입 = 다음 봉 시가.
  두 가지 가상 매매: '추종'(신호 방향) · '역추세'(반대 방향). 둘 다 손절 2.0% · 익절 2.0% · 보유 120분(T.trade, sd=tp=0.02).
  선택: 매 신호일 d 에서, 직전 20 신호일(그 전 날들, 결과 확정)의 추종 R 평균 μf 와 역추세 R 평균 μr(같은 날들). max(μf, μr) ≤ 0 이면 그날은 쉼, 아니면 큰 쪽 방식으로 실제 매매.
    직전 신호일이 10일 미만이면 쉼. 전 기간(2024-10~) 가상 매매를 쌓고 oos 날짜만 출력.
  왜 통할 것 같은가: 시장이 추세장이면 돌파가 이어지고 박스장이면 가짜 돌파가 된다 — 최근 20일이 그 국면을 알려 준다(f021 의 오전 모멘텀 버전과 달리 '돌파' 사건 기준).
  왜 안 통할 것 같은가: 추종과 역추세가 같은 손절·익절 2% 대칭이라 평균 R 이 둘 다 비용(0.075R) 만큼 음수이면 항상 쉰다. 20일 평균은 잡음.
  사후 착시 위험: 낮음 (값 사전 고정, f021 과 같은 아이디어의 사건 기준 변형).

트랙 F. 실행
  sh research/py.sh research/tests/f036_orb_switch.py --smoke
  python3 research/harness.py lock research/tests/f036_orb_switch.py "설명"
  sh research/py.sh research/tests/f036_orb_switch.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-ORB-SWITCH"
OR_MIN, WIN_A, WIN_B = 15, 15, 120
SD = TP = 0.02
HOLD, LOOK, MIN_PAST = 120, 20, 10
OOS_A, OOS_B = H.PERIODS["oos"]


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    end = date(2025, 5, 31) if smoke else OOS_B
    hist = []                 # (date, R_follow, R_fade) — 쌓기만 하고 그 전 날까지만 사용
    out = []
    for d in days:
        if d > end:
            break
        orr = T.opening_range(by[d], d, OR_MIN)
        if not orr:
            continue
        b5 = T.bars(by[d], d, 5)
        sig = None
        for i, b in enumerate(b5):
            if not (WIN_A <= b["m"] <= WIN_B):
                continue
            s = 1 if b["c"] > orr["h"] else (-1 if b["c"] < orr["l"] else 0)
            if s and i + 1 < len(b5):
                sig = (s, b["m"] + 5)
                break
        if sig is None:
            continue
        side, m_in = sig
        tf = T.trade(by[d], d, m_in, side, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
        tr_ = T.trade(by[d], d, m_in, -side, sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
        past = hist[-LOOK:]
        if d >= OOS_A and len(past) >= MIN_PAST:
            mf = sum(x[1] for x in past) / len(past)
            mr = sum(x[2] for x in past) / len(past)
            if max(mf, mr) > 0:
                pick = tf if mf >= mr else tr_
                if pick:
                    out.append(pick)
        if tf and tr_:
            hist.append((d, tf["R"], tr_["R"]))
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
