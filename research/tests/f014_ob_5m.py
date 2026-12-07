# -*- coding: utf-8 -*-
"""
f014_ob_5m — 오더블럭(5분봉) 첫 터치: 구조 돌파 직전 마지막 반대색 봉 구간으로 되돌아오면 돌파 방향 진입 (스마트머니 개념, 기계적 정의 고정)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-OB-5M   (적응형 아님 — 고정 규칙. oos 그대로 판정)
  구조 돌파 봉(5분봉 k): 종가가 '직전까지 확정된 스윙 고점'(좌우 3봉, bs[:k] 만으로 확정된 것 중 가장 최근) 위 AND
      몸통 |종−시| ≥ 직전 14봉 와일더 ATR(k−1 시점) × 1.5 AND 양봉.  (하락은 대칭: 스윙 저점 아래, 음봉)
  상승 OB = 돌파 봉 직전(최대 10봉 전까지)의 마지막 음봉, 구간 = 그 봉 저가~고가.
  터치: 돌파 봉 다음 봉부터 24봉(2시간) 안의 '처음' OB 구간에 닿은 봉(저가 ≤ OB 고가).
      그 봉 종가 > OB 저가면 다음 봉 시가에 롱, 아니면(저가 아래 마감) 그 OB 는 소멸.
  손절 = OB 저가 × (1−0.001), 익절 2R(손절폭 배수), 보유 120분. 하락 OB 대칭 숏(OB 고가 × 1.001).
  하루 최대 2회, 포지션 하나. 지표 계산엔 직전 3거래일 봉을 이어 붙여 예열하되 신호·OB 는 그날 봉만.
  왜 통할 것 같은가: 큰 몸통 돌파 직전의 반대 봉은 기관 주문이 쌓인 자리라 되돌림 때 지지/저항으로 작동한다는 가설(ICT/SMC).
  왜 안 통할 것 같은가: SMC 개념은 정의가 모호해 기계적으로 옮기면 평범한 눌림매매가 되고, 3x ETF 는 5분 변동이 커서 손절(OB 저가)이 비용·슬리피지에 비해 근접하다. 대칭 규칙이라 방향 감각이 없다.
  사후 착시 위험: 중간. 정의는 queue_f 에서 받은 그대로이고 숫자를 바꿔 다시 돌리지 않는다.

트랙 F. 실행
  sh research/py.sh research/tests/f014_ob_5m.py --smoke
  python3 research/harness.py lock research/tests/f014_ob_5m.py "설명"
  sh research/py.sh research/tests/f014_ob_5m.py
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "F-OB-5M"
SW_L = SW_R = 3
ATR_N, BODY_K = 14, 1.5
BACK_OB, VALID = 10, 24
STOP_PAD, TP_R, HOLD, MAX_DAY = 0.001, 2.0, 120, 2
OOS_A, OOS_B = H.PERIODS["oos"]


def day_trades(by_day, days_all, d):
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    if i0 >= len(bs):
        return []
    atr = T.atr(bs, ATR_N)
    out, pending = [], []          # pending: dict(side, lo, hi, born)
    for j in range(i0, len(bs)):
        b = bs[j]
        # 1) 대기 중 OB 의 첫 터치 확인 (봉 j 가 완성된 시점)
        for ob in list(pending):
            if j <= ob["born"]:
                continue
            if j - ob["born"] > VALID:
                pending.remove(ob)
                continue
            hit = (b["l"] <= ob["hi"]) if ob["side"] > 0 else (b["h"] >= ob["lo"])
            if not hit:
                continue
            pending.remove(ob)                       # 첫 터치만
            ok = (b["c"] > ob["lo"]) if ob["side"] > 0 else (b["c"] < ob["hi"])
            if not ok or len(out) >= MAX_DAY or j + 1 >= len(bs):
                continue
            m_in = b["m"] + 5
            if out and T.t_utc(d, m_in) < out[-1]["t_out"]:
                continue
            stop = ob["lo"] * (1 - STOP_PAD) if ob["side"] > 0 else ob["hi"] * (1 + STOP_PAD)
            t = T.trade(by_day[d], d, m_in, ob["side"], stop=stop, tp_R=TP_R, hold=HOLD, tag=FAMILY)
            if t:
                out.append(t)
        # 2) 새 구조 돌파 봉
        if j < 1 or atr[j - 1] is None:
            continue
        body = abs(b["c"] - b["o"])
        if body < BODY_K * atr[j - 1]:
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
                    pending.append(dict(side=side, lo=bq["l"], hi=bq["h"], born=j))
                    break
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
