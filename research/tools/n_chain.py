# -*- coding: utf-8 -*-
"""n_chain.py — N-search v4: '1%씩 반복 익절' (사용자: 장 후반에 자동으로 1프로씩 막 버텨서 익절) 연속 진입 청산 시험.

[결과 보기 전에 고정 — 2026-10-12]
진입 시각 T = 12:00 / 13:30 ET, 방향은 T 에 정한 부호(방향 규칙 v2 와 같은 56개)를 그날 끝까지 유지.
한 번 청산되면 다음 1분 시가에 같은 방향으로 다시 진입(15:00 이후 새 진입 없음, 15:55 강제 청산). 하루 여러 번.
익절 {0.75, 1.0, 1.5}% × 손절 {2, 3}% × 손절 뒤 처리 {tp_only: 그날 끝 / both: 같은 방향 재진입 / flip: 반대 방향으로 재진입}.
비용 0.08% 매 매매. 같은 1분 손절·익절 동시면 손절. 필터 없음 + 이벤트일 제외.
평가: 앞·뒤 매매당 순수익(매매 단위), 하루 합계도. 판정은 v3 와 같은 기준(표 상위 고르기 금지) — 여기서는 '둘 다 > 0 조합 비율'을 무작위 방향 기준선과 비교.
"""
import sys, pickle
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n_search as N

CFG = [(tp, sl, mode) for tp in (0.0075, 0.01, 0.015) for sl in (0.02, 0.03) for mode in ("tp_only", "both", "flip")]
TT = [150, 240]
LAST_ENTRY = 330


def chain(x, j, s, tp, sl, mode):
    m = x["m"]; kE = min(int(np.searchsorted(m, N.EOD)), len(m) - 1)
    rets = []
    while j < kE and m[j] <= LAST_ENTRY:
        e = x["o"][j]; h, l = x["h"][j:kE], x["l"][j:kE]
        if s > 0: fav = h / e - 1; adv = 1 - l / e
        else: fav = 1 - l / e; adv = h / e - 1
        cF = np.maximum.accumulate(fav); cA = np.maximum.accumulate(adv)
        iT = int(np.searchsorted(cF, tp)); iS = int(np.searchsorted(cA, sl)); n = len(fav)
        if iS < n and iS <= iT:
            rets.append(-sl - N.COST); j = j + iS + 1
            if mode == "tp_only": break
            if mode == "flip": s = -s
        elif iT < n:
            rets.append(tp - N.COST); j = j + iT + 1
        else:
            px = x["o"][kE]; rets.append(s * (px / e - 1) - N.COST); break
    return rets


def main(outp):
    days = N.L0.load()
    from n_search_run import prep_for_chain
    F, vch, ev = prep_for_chain(days)
    nd = len(days); SUM = {}; CNT = {}
    for T in TT:
        for ci, cfg in enumerate(CFG):
            for s in (1, -1):
                S = np.full(nd, np.nan); C = np.zeros(nd)
                for i, x in enumerate(days):
                    j = int(np.searchsorted(x["m"], T))
                    if j >= len(x["m"]) or x["m"][j] - T > 2 or j < 100: continue
                    r = chain(x, j, s, *cfg)
                    S[i] = sum(r); C[i] = len(r)
                SUM[(T, ci, s)] = S; CNT[(T, ci, s)] = C
    pickle.dump(dict(SUM=SUM, CNT=CNT, days=[x["d"] for x in days]), open(outp, "wb"))


if __name__ == "__main__":
    main(sys.argv[1])
