# -*- coding: utf-8 -*-
"""
g015_oops — Larry Williams 'Oops!' : 전일 고저 밖 갭 시가가 전일 고저 안으로 되돌아오면 그 방향으로

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-OOPS
  규칙: 전일 정규장 고가 PH·저가 PL. 개장 시가 < PL(갭다운)이면 롱 대기: 5분봉 종가가 처음으로 PL 위로 올라오면(완성 봉) → 롱, 다음 봉 시가 진입, 손절 = 그날 지금까지 저가(진입 직전 봉까지),
        익절 없음, 15:55 강제 청산. 개장 시가 > PH(갭업)이면 숏 대기: 5분봉 종가가 처음으로 PH 아래로 내려오면 → 숏, 손절 = 그날 지금까지 고가. 신호는 m ≤ 330, 하루 1회, 갭이 아닌 날은 매매 없음.
        손절폭 0.5%~4% 밖이면(T.trade 기본) 그날 매매 없음.
  값의 출처: Larry Williams, 'Long-Term Secrets to Short-Term Trading'(1999) 의 Oops! 패턴(전일 저가 아래 갭다운 시가 → 전일 저가로 되돌아올 때 매수, 보호 손절 = 그날 저가, 종가 청산). 매수 스톱(체결 터치)을 '완성된 5분봉 종가가 전일 저가 위' 로 옮김(미래 정보 금지).
  왜 통할 것 같은가: 갭이 전일 범위 밖에서 시작했다가 안으로 돌아오면 '갭이 틀렸다' 는 신호라 그날 반대 방향 추세가 이어진다.
  왜 안 통할 것 같은가: SOXL 은 갭 날이 많아(전일 고저 밖 시가) 신호는 많지만, 되돌아와도 다시 갭 방향으로 가는 날이 많다. 손절이 그날 극값이라 손절폭이 4% 를 넘어 건너뛰어질 수 있다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-OOPS"
WIN_B = 330


def day_trades(by_day, d):
    pd_ = T.prev_ohlc(d)
    if pd_ is None:
        return []
    b1 = by_day[d]
    op = b1[0][1]
    if op < pd_["l"]:
        want = 1
    elif op > pd_["h"]:
        want = -1
    else:
        return []
    b5 = T.bars(b1, d, 5)
    for i in range(len(b5) - 1):
        b = b5[i]
        if b["m"] > WIN_B:
            break
        if want > 0 and b["c"] > pd_["l"]:
            stop = min(x["l"] for x in b5[:i + 1])
        elif want < 0 and b["c"] < pd_["h"]:
            stop = max(x["h"] for x in b5[:i + 1])
        else:
            continue
        t = T.trade(b1, d, b["m"] + 5, want, stop=stop, hold=400, tag=FAMILY)
        return [t] if t else []
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
