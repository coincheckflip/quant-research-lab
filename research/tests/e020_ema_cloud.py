# -*- coding: utf-8 -*-
"""
e020_ema_cloud — 리퍼스타(Ripster) EMA 구름 눌림 (보조지표: 이동평균 구름 지지·저항)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-EMA-CLOUD
  규칙: 5분봉 빠른 구름 = EMA8~EMA9 사이, 느린 구름 = EMA34~EMA50 사이.
        상승 추세: 빠른 구름 아래쪽(min(EMA8,EMA9)) > 느린 구름 위쪽(max(EMA34,EMA50)). 그때 봉 저가가 빠른 구름 위쪽(max(EMA8,EMA9)) 이하로 내려와
        닿고 종가가 빠른 구름 위쪽 위에서 양봉으로 마감하면 롱. 하락 추세는 대칭(빠른 구름 위쪽 < 느린 구름 아래쪽, 고가가 빠른 구름 아래쪽 이상으로
        올라와 닿고 구름 아래서 음봉 마감 → 숏).
        손절 = 느린 구름 반대 끝(롱: min(EMA34,EMA50) / 숏: max), 익절 2R, 5분봉 종가가 빠른 구름을 반대로 이탈 마감하면 청산(지표 청산), 보유 120분.
        신호 봉 시작 10:00~15:00(m 30~330), 하루 최대 2회. 직전 3거래일 5분봉으로 예열.
  값의 출처: Ripster47 'EMA Clouds' (빠른 8/9, 느린 34/50) — 미국 데이트레이더 사이에 널리 알려진 설정.
  왜 통할 것 같은가: 추세 안에서 빠른 구름은 동적 지지선 역할, 느린 구름은 추세 유지 확인.
  왜 안 통할 것 같은가: 느린 구름 반대 끝 손절이 멀어 손절폭이 커지거나(4% 넘으면 패스) 2R 이 안 닿음. SOXL 은 구름을 자주 가로지름.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-EMA-CLOUD"
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
ONE = timedelta(minutes=1)


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    cl = [b["c"] for b in bs]
    e8, e9, e34, e50 = T.ema(cl, 8), T.ema(cl, 9), T.ema(cl, 34), T.ema(cl, 50)
    b5 = c["b5"]
    n = len(b5)
    fast_lo, fast_hi, slow_lo, slow_hi = {}, {}, {}, {}
    for k in range(n):
        j = i0 + k
        if None in (e8[j], e9[j], e34[j], e50[j]):
            continue
        fast_lo[k], fast_hi[k] = min(e8[j], e9[j]), max(e8[j], e9[j])
        slow_lo[k], slow_hi[k] = min(e34[j], e50[j]), max(e34[j], e50[j])
    out = []
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i not in fast_lo:
            continue
        side = 0
        if fast_lo[i] > slow_hi[i] and b["l"] <= fast_hi[i] and b["c"] > fast_hi[i] and b["c"] > b["o"]:
            side = 1
        elif fast_hi[i] < slow_lo[i] and b["h"] >= fast_lo[i] and b["c"] < fast_lo[i] and b["c"] < b["o"]:
            side = -1
        if not side:
            continue
        stop = slow_lo[i] if side > 0 else slow_hi[i]
        ends = {T.t_utc(d, b5[k]["m"] + 5) for k in range(i + 1, n) if k in fast_lo and
                ((side > 0 and b5[k]["c"] < fast_lo[k]) or (side < 0 and b5[k]["c"] > fast_hi[k]))}
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY,
                exit_fn=lambda k, x, ends=ends: (x[0] + ONE) in ends)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
