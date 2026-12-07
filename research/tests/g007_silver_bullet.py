# -*- coding: utf-8 -*-
"""
g007_silver_bullet — ICT Silver Bullet (10:00~11:00 ET 창, 유동성 스윕 → 변위 → FVG 첫 되돌림 진입) 그대로

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-SILVER-BULLET
  규칙: 창 = 10:00~11:00 ET (정규장 m 30~90). 기준 유동성 = 프리마켓 고가·저가, 09:30~10:00 고가·저가(창 전에 아는 값).
        ① 스윕: 창 안 5분봉의 고가가 기준 고가 중 하나라도 넘으면(= 낮은 쪽 기준 고가 초과) 매도 스윕, 저가가 기준 저가 중 하나라도 깨면(= 높은 쪽 기준 저가 미만) 매수 스윕.
        ② 변위: 스윕 이후(또는 같은 봉부터) 반대 방향으로 몸통 |c−o| ≥ 1.5 × ATR(14, 5분봉 와일더, 전일 봉 포함 예열)(직전 봉까지) 인 5분봉 k 가 FVG 를 만든다 —
           매도 쪽: low[k−1] > high[k+1], 구간 [high[k+1], low[k−1]]. 매수 쪽: high[k−1] < low[k+1], 구간 [high[k−1], low[k+1]]. (k+1 봉이 끝난 뒤부터 유효)
        ③ 진입: k+1 봉이 끝난 뒤 1분봉 중 처음으로 FVG 구간에 닿는 봉(매도: 고가 ≥ 구간 아래끝, 매수: 저가 ≤ 구간 위끝)이 끝나면 다음 1분봉 시가에 진입(그 봉 종가가 구간을 통째로 넘어가면 무효 = 그날 매매 없음).
        손절 = 스윕 극값(스윕 이후 진입 전까지 고가/저가), 익절 = 반대쪽 기준 유동성 중 진입가에서 가장 가까운 것(손절폭의 2배보다 가까우면 그날 건너뜀), 창(11:00) 안에서만 진입, 15:55 강제 청산. 하루 1회.
  값의 출처: ICT Silver Bullet (10~11 ET 창·FVG·반대 유동성 목표), ATR×1.5 몸통 조건은 대기열 규칙. 값 그대로.
  왜 통할 것 같은가: 개장 1시간 안 유동성 스윕 후의 변위·FVG 는 스마트머니 되돌림 진입점이라는 ICT 가설.
  왜 안 통할 것 같은가: f014~f016 에서 기계적 FVG 가 우위 없음(−0.04R). 조건이 많아(스윕+변위+FVG+되돌림) 매매 수가 110 에 못 미칠 가능성이 크다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째 (14:00~15:00 창 버전은 2번째 가설로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-SILVER-BULLET"
W_A, W_B = 30, 90
BODY_ATR = 1.5
WIN_START_M, WIN_END_M = 30, 90


def build_levels(b1, d):
    pm = T.premarket(d)
    orr = T.opening_range(b1, d, 30)
    if pm is None or orr is None:
        return None
    return dict(highs=[pm["h"], orr["h"]], lows=[pm["l"], orr["l"]])


def day_trades(by_day, d, w_a=W_A, w_b=W_B):
    b1 = by_day[d]
    lev = build_levels(b1, d)
    if lev is None:
        return []
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=2)
    atr = T.atr(bs, 14)
    n = len(bs)
    sweep_hi = None   # 매도 스윕 극값 (고가)
    sweep_lo = None
    for i in range(i0, n - 2):
        b = bs[i]
        if b["m"] < w_a or b["m"] >= w_b:
            if b["m"] >= w_b:
                break
            continue
        if b["h"] > min(lev["highs"]):
            sweep_hi = max(sweep_hi or 0, b["h"])
        if b["l"] < max(lev["lows"]):
            sweep_lo = min(sweep_lo or 1e18, b["l"])
        a = atr[i - 1] if i - 1 >= 0 else None
        if a is None:
            continue
        body = b["c"] - b["o"]
        for side in (-1, 1):
            if side < 0 and sweep_hi is None or side > 0 and sweep_lo is None:
                continue
            if side * body <= 0 or abs(body) < BODY_ATR * a:
                continue
            p, nx = bs[i - 1], bs[i + 1]
            if side < 0:
                if not (p["l"] > nx["h"]):
                    continue
                zlo, zhi = nx["h"], p["l"]
            else:
                if not (p["h"] < nx["l"]):
                    continue
                zlo, zhi = p["h"], nx["l"]
            # 되돌림 진입: k+1 봉 끝난 뒤 1분봉
            t0 = T.t_utc(d, nx["m"] + 5)
            ext = sweep_hi if side < 0 else sweep_lo
            for x in b1:
                if x[0] < t0:
                    continue
                m = G.bar_m(x)
                if m + 1 >= w_b + 1:
                    break
                ext = max(ext, x[2]) if side < 0 else min(ext, x[3])
                touched = (x[2] >= zlo) if side < 0 else (x[3] <= zhi)
                if not touched:
                    continue
                through = (x[4] > zhi) if side < 0 else (x[4] < zlo)
                if through:
                    return []
                bm = {y["m"]: y for y in T.bars(b1, d, 1)}
                if (m + 1) not in bm:
                    return []
                e = bm[m + 1]["o"]
                stop = ext
                sd = side * (e - stop) / e
                if sd <= 0:
                    return []
                cands = [lv for lv in (lev["lows"] if side < 0 else lev["highs"]) if side * (lv - e) > 0]
                if not cands:
                    return []
                tgt = max(cands) if side < 0 else min(cands)
                if side * (tgt - e) < 2 * max(sd, 0.005) * e:
                    return []
                t = T.trade(b1, d, m + 1, side, stop=stop, target=tgt, hold=400, tag=FAMILY)
                return [t] if t else []
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
