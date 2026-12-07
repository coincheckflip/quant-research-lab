# -*- coding: utf-8 -*-
"""
engine/parts_qa.py — 트랙 Q(저녁 문답) 사용자 근거를 엔진 진입 부품으로 (2026-10-11 사용자 요청:
"숫자 바꿔서 돌려보는 건 … 초당 250개 정도의 경우의 수를 막 조합해서 하루에 1000만 개씩 계산해 보던 작업, 그걸 말한 거였어")
→ research/tools/own_lab_qa.py 의 Q 수식을 엔진 부품으로 옮겨, search.py 무작위 탐색(체결·손절·청산·필터·봉 길이·시간대·방향 조합)에 넣는다.
엔진 규칙대로 숫자는 부품마다 대표값 하나로 고정(숫자가 다르면 다른 부품). 판정은 엔진 워크포워드 그대로.

Q1_SHAKE15  출처 answers.csv 2026-10-09 22:40 — "장시작하고 한쪽으로 방향이 나오기 전에 이미 위아래로 크게 털고나서 움직이는걸 너무 많이봤어"
            해석: 신호 봉 전까지 당일 고가 ≥ 시가+1.5% 그리고 저가 ≤ 시가−1.5% (위아래 털기), 신호 봉 종가가 그 고가 위(롱)/저가 아래(숏).
            손절 기준 = 털기 레인지 중간값.
Q2B_W2T25   출처 answers.csv 2026-10-09 23:15 — "완전 다 말아올린 꼬리라면 롱 진입을 고려했겠지만" + 사용자 결정 "몸통줄어듦은 빼도 돼"
            해석: 직전 3봉 연속 음봉, 신호 봉 아랫꼬리 ≥ 몸통×2, 종가가 봉 범위 위 25% 안 → 롱만. 손절 기준 = 신호 봉 저가.
Q2B_W3T10   같은 근거, '완전히 다 말아올린' 쪽 숫자: 아랫꼬리 ≥ 몸통×3, 종가 위 10% 안. 롱만.
"""
import numpy as np


def make(first, bar_ref):
    def q1(shake):
        def e(D):
            b = D.b5
            o0 = float(D.ctx["open"])

            def t(i, s):
                if i < 1:
                    return None
                hi, lo = float(b["h"][:i].max()), float(b["l"][:i].min())
                if hi < o0 * (1 + shake) or lo > o0 * (1 - shake):
                    return None
                c = float(b["c"][i])
                if (s > 0 and c > hi) or (s < 0 and c < lo):
                    return (hi + lo) / 2
                return None
            return first(D, t)
        return e

    def q2b(wick_x, top):
        def e(D):
            b = D.b5

            def t(i, s):
                if s < 0 or i < 3:
                    return None
                if not all(b["c"][k] < b["o"][k] for k in (i - 3, i - 2, i - 1)):
                    return None
                h, l, o, c = (float(b[k][i]) for k in ("h", "l", "o", "c"))
                rng = h - l
                if rng <= 0:
                    return None
                body = max(abs(c - o), 1e-9)
                if (min(o, c) - l) >= wick_x * body and (h - c) <= top * rng:
                    return bar_ref(b, i, s)
                return None
            return first(D, t)
        return e

    return {"Q1_SHAKE15": q1(0.015), "Q2B_W2T25": q2b(2.0, 0.25), "Q2B_W3T10": q2b(3.0, 0.10)}


def register(g):
    """parts.py 끝에서 register(globals()) 로 부른다: ENTRIES 에 더하고 NEW_BY_VERSION 에 'v91' 로 기록(루틴 버전 번호와 안 겹치게)."""
    new = make(g["_first"], g["_bar_ref"])
    g["ENTRIES"].update(new)
    g["NEW_BY_VERSION"]["v91"] = tuple(new)
