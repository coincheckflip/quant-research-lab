# -*- coding: utf-8 -*-
"""
g013_dual_thrust — Michael Chalek 'Dual Thrust' (선물 일중 추세 시스템, 시가 ± K×직전 N일 범위)

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-DUAL-THRUST
  규칙: N=4. 직전 4거래일의 HH(최고가)·LL(최저가)·HC(최고종가)·LC(최저종가)로 Range = max(HH−LC, HC−LL).
        상단 = 그날 시가 + 0.5×Range, 하단 = 시가 − 0.5×Range. 개장 후 5분봉이 끝날 때마다 종가 > 상단이면 롱, 종가 < 하단이면 숏(다음 봉 시가 진입),
        반대 트리거 종가가 나오면 그 봉 종가에 청산하고 다음 봉 시가에 반대 진입(항상 포지션), 진입은 15:30 까지, 15:55 강제 청산. 손절선 없음(반전이 청산).
        R 의 sd = 진입가와 반대 트리거 가격 거리, 0.5% 아래는 0.5%, 4% 넘으면 4% 로 자름(SOXL Range 가 커서 반대 트리거가 대개 4% 밖이라 건너뛰지 않고 자르기로 정함).
  값의 출처: Chalek 원문 N=4·K1=K2=0.5(퀀트 커뮤니티 표준 값). SOXL 에 맞게 바꾼 것 없음. 일 단위 종목은 시가를 신호 기준으로 쓰고 장중에 트리거를 확인.
  왜 통할 것 같은가: 변동성 기반 돌파는 추세일을 잡고 횡보일엔 반전으로 손실을 제한(원문은 선물·주식 일중에서 샤프 1+ 보고).
  왜 안 통할 것 같은가: SOXL 의 4일 Range 는 8~12% 라 트리거가 시가에서 4~6% — 하루 한 번 닿기도 어렵고, 닿으면 이미 추격 진입이다. 반전이 잦으면 비용 0.15% 가 쌓인다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-DUAL-THRUST"
N = 4
K = 0.5


def levels(by_day, d):
    p = T.prev_days(d, N)
    if len(p) < N:
        return None
    dl = T.daily()[0]
    hh = max(dl[x]["h"] for x in p)
    ll = min(dl[x]["l"] for x in p)
    hc = max(dl[x]["c"] for x in p)
    lc = min(dl[x]["c"] for x in p)
    rng = max(hh - lc, hc - ll)
    op = by_day[d][0][1]
    return op + K * rng, op - K * rng


def day_trades(by_day, d):
    lv = levels(by_day, d)
    if lv is None:
        return []
    up, lo = lv
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    out = []
    side = 0
    i = 0
    while i < len(b5) - 1:
        b = b5[i]
        if b["m"] + 5 > T.LAST_ENTRY_M:
            break
        s = 1 if b["c"] > up else (-1 if b["c"] < lo else 0)
        if not s:
            i += 1
            continue
        m_in = b["m"] + 5
        e = b5[i + 1]["o"]
        opp = lo if s > 0 else up
        sd = min(max(s * (e - opp) / e, 0.005), 0.04)

        def exit_fn(k, x, s=s):
            m = G.bar_m(x)
            if (m + 1) % 5 != 0:
                return False
            return (x[4] < lo) if s > 0 else (x[4] > up)
        t = G.sim(b1, d, m_in, s, sd, exit_fn, tag=FAMILY)
        if not t:
            break
        out.append(t)
        if t["why"] != "지표 청산":
            break
        # 청산한 5분봉 다음 봉부터 다시 신호 확인
        m_exit = G.bar_m((t["t_out"], 0, 0, 0, 0, 0))
        i = next((j for j, bb in enumerate(b5) if bb["m"] > m_exit), len(b5))
        # 방금 청산한 쪽의 반대 트리거가 그 봉에서 이미 났으므로 그 봉 자체를 신호로 다시 본다
        i -= 1
        if i < 0:
            break
    return out


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
