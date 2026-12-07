# -*- coding: utf-8 -*-
"""
f017_ml_logit — 5분봉 진입 시점 특징으로 '다음 60분에 +1.5% 먼저 닿나' 를 로지스틱 회귀로 학습, 확률 상위 5% 봉에서 진입 (롱·숏 모델 따로)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  계열(FAMILY): F-ML-LOGIT
  행: 매 거래일 5분봉 중 시작 분 m = 30(10:00) ~ 300(14:30) 인 봉마다 하나. 봉이 끝난 시점(= 다음 봉 시가 진입 직전)까지의 값만 특징.
  특징 10개(queue_f 의 12개 중 QQQ·NVDA 시가 대비 수익률 2개는 제외 — 두 종목 1분봉이 2025-09-23 부터만 있어 학습 구간(2024-10~)을 못 채움):
    1 시가 대비 수익률(c/당일 시가−1)  2 전일 종가 대비(c/전일 종가−1)  3 VWAP 거리(c/vwap−1)  4~6 직전 1·3·6봉 수익률(c/c[i−k]−1)
    7 상대거래량(그 봉 거래량 / 직전 20 거래일 같은 시각 봉 평균, 최대 10 로 자름)  8 시각(m/390)  9 직전 20거래일 수익률(T.daily_return(d,20))
    10 일봉 ATR% (T.daily_atr(d,14)/전일 종가)
  라벨: 다음 봉 시가 e 에 진입했다고 보고 60분(1분봉 60개, 15:55 까지) 안에 고가가 e×1.015 에 닿기 전에 저가가 e×0.985 에 닿지 않으면 1(롱 모델; 같은 1분봉에 둘 다 닿으면 0).
        숏 모델은 거울(저가가 e×0.985 에 먼저).
  학습: 달 m 의 oos 매매는 [m−6개월, m) 행만으로 WF.LogReg(l2=1, lr=0.1, epochs=200) 두 개(롱·숏) 학습. 학습 행이 200개 미만이면 그 달 쉼.
  진입: 그 달 봉 중 롱 확률이 '학습 행 확률의 95 분위수'(롱) 를 넘거나 숏 확률이 숏의 95 분위수를 넘는 첫 봉(둘 다면 (확률−분위수)가 큰 쪽) → 다음 봉 시가 진입.
        손절 1.5% · 익절 1.5% · 보유 60분(T.trade), 하루 최대 2회, 포지션 하나(앞 매매 청산 뒤에만 다음 진입).
  왜 통할 것 같은가: 시각·변동성·모멘텀·거래량 같은 흔한 특징의 조합이 비선형은 아니어도 선형 확률로 일부 예측력을 줄 수 있다.
  왜 안 통할 것 같은가: 5분봉 수익률 예측은 효율 시장에서 거의 불가능하고, 1.5% 대칭 손익은 비용 0.1R 을 먼저 이겨야 한다. 선형 모델은 약하다.
  사후 착시 위험: 낮음 (특징·라벨·임계값 모두 결과 보기 전 고정, 워크포워드).

트랙 F. 실행
  sh research/py.sh research/tests/f017_ml_logit.py --smoke
  python3 research/harness.py lock research/tests/f017_ml_logit.py "설명"
  sh research/py.sh research/tests/f017_ml_logit.py
"""
import statistics as st
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402
import lib_wf as WF   # noqa: E402

FAMILY = "F-ML-LOGIT"
M_A, M_B = 30, 300
TRAIN_MONTHS, L2, Q = 6, 1.0, 0.95
SD = TP = 0.015
HOLD, MAX_DAY, MIN_ROWS = 60, 2, 200
OOS_A, OOS_B = H.PERIODS["oos"]


def label_pair(b1m, m_in):
    """b1m: 그날 1분봉 목록(index = 정규장 시작 후 분). 진입 m_in 분 시가. 반환 (롱라벨, 숏라벨) 또는 None"""
    if m_in + 1 >= len(b1m):
        return None
    e = b1m[m_in]["o"]
    up, dn = e * (1 + TP), e * (1 - SD)
    end = min(m_in + HOLD, 385, len(b1m))
    lng = sht = None
    for k in range(m_in, end):
        x = b1m[k]
        hit_dn, hit_up = x["l"] <= dn, x["h"] >= up
        if lng is None and (hit_dn or hit_up):
            lng = 1 if (hit_up and not hit_dn) else 0
        if sht is None and (hit_dn or hit_up):
            sht = 1 if (hit_dn and not hit_up) else 0
        if lng is not None and sht is not None:
            break
    return (lng or 0, sht or 0)


def build_rows():
    by, days = WF.all_period_days()
    b5_by = {d: T.bars(by[d], d, 5) for d in days}
    vol_by = {d: {b["m"]: b["v"] for b in b5_by[d]} for d in days}
    rows = []   # (date, features, lab_long, lab_short, m_in)
    for k, d in enumerate(days):
        b5 = b5_by[d]
        if len(b5) < 60:
            continue
        pc = T.prev_ohlc(d)
        ret20, atr14 = T.daily_return(d, 20), T.daily_atr(d, 14)
        if pc is None or ret20 is None or atr14 is None or k < 20:
            continue
        b1m = T.bars(by[d], d, 1)
        vw, _ = T.vwap_bands(b5)
        o0 = b1m[0]["o"]
        for i, b in enumerate(b5):
            if not (M_A <= b["m"] <= M_B) or i < 6 or vw[i] is None:
                continue
            avg = [vol_by[x].get(b["m"]) for x in days[k - 20:k]]
            avg = [a for a in avg if a]
            if len(avg) < 10:
                continue
            c = b["c"]
            f = [c / o0 - 1, c / pc["c"] - 1, c / vw[i] - 1, c / b5[i - 1]["c"] - 1, c / b5[i - 3]["c"] - 1, c / b5[i - 6]["c"] - 1,
                 min(10.0, b["v"] / (sum(avg) / len(avg))), b["m"] / 390, ret20, atr14 / pc["c"]]
            lab = label_pair(b1m, b["m"] + 5)
            if lab is None:
                continue
            rows.append((d, f, lab[0], lab[1], b["m"] + 5))
    return rows


def oos_trades(smoke=False):
    by, days = WF.all_period_days()
    rows = build_rows()
    end = date(2025, 4, 30) if smoke else OOS_B
    out = []
    for ym in WF.months(days):
        m0 = date(ym[0], ym[1], 1)
        if m0 < date(2025, 4, 1) or m0 > end:
            continue
        tr0 = date(*WF.add_months(ym, -TRAIN_MONTHS), 1)
        train = [r for r in rows if tr0 <= r[0] < m0]
        if len(train) < MIN_ROWS:
            continue
        X = [r[1] for r in train]
        mods, thr = {}, {}
        for side, idx in ((1, 2), (-1, 3)):
            y = [r[idx] for r in train]
            if len(set(y)) < 2:
                continue
            mdl = WF.LogReg(l2=L2).fit(X, y)
            ps = sorted(mdl.predict(x) for x in X)
            mods[side], thr[side] = mdl, ps[int(Q * len(ps))]
        if smoke:
            print("  ", ym, len(train), {s: round(v, 3) for s, v in thr.items()})
        test = [r for r in rows if WF.month_key(r[0]) == ym and OOS_A <= r[0] <= end]
        by_d = {}
        for r in test:
            by_d.setdefault(r[0], []).append(r)
        for d, rs in by_d.items():
            n_today, busy = 0, None
            for r in sorted(rs, key=lambda r: r[4]):
                if n_today >= MAX_DAY:
                    break
                t_in = T.t_utc(d, r[4])
                if busy is not None and t_in < busy:
                    continue
                best = None
                for side, mdl in mods.items():
                    ex = mdl.predict(r[1]) - thr[side]
                    if ex > 0 and (best is None or ex > best[0]):
                        best = (ex, side)
                if best is None:
                    continue
                t = T.trade(by[d], d, r[4], best[1], sd=SD, tp=TP, hold=HOLD, tag=FAMILY)
                if t:
                    out.append(t)
                    n_today += 1
                    busy = t["t_out"]
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    if smoke:
        tr = oos_trades(smoke=True)
        print(f"smoke {len(tr)}회")
    else:
        H.guard(__file__)
        H.judge_f(__file__, oos_trades(), family=FAMILY)
