# -*- coding: utf-8 -*-
"""
engine/parts_kalman.py — 칼만 이동평균선 진입 부품 (2026-10-07 사용자 요청: '눌림 진입' · '교차 신호')

[결과 보기 전에 고정한 값]  ← 이 파일은 결과를 본 뒤 숫자를 고치지 않는다
칼만선 = 5분봉 종가(로그 가격)에 '수준 + 기울기(속도)' 2상태 칼만 필터. 그날 첫 5분봉에서 시작(수준 = 첫 종가, 기울기 0, 큰 불확실성).
  측정 잡음 r = (0.10%)²   과정 잡음 q: 느린 선 S = (0.01%)², 빠른 선 F = (0.03%)²  (흔히 쓰는 값 두 개만, 숫자 놀이 안 함)
  봉 i 의 칼만선 값은 봉 i 종가까지 반영(봉이 끝난 뒤 계산) — 미래 정보 없음.
  보통 이평선과 다른 점: 기울기를 따로 추정해서 추세가 이어질 때 늦음(lag)이 작다.

KF_PB_S / KF_PB_F (눌림 진입, 롱 기준 · 숏 거울)
  ① 직전 3봉 종가가 모두 칼만선 위  ② 칼만 기울기가 직전 3봉 연속 + (상승 추세)
  ③ 신호 봉 저가가 칼만선 +0.1% 안까지 내려와 닿음  ④ 신호 봉이 칼만선 위에서 양봉 마감 → 롱. 손절 기준 = 신호 봉 저가.
KF_X_S / KF_X_F (교차 신호)
  직전 봉 종가가 칼만선 아래 → 신호 봉 종가가 칼만선 위로 마감 + 칼만 기울기 + → 롱. 손절 기준 = 신호 봉 저가.
공통: 엔진 규칙 그대로(신호 봉 시작 10:00~15:00, 그날 첫 신호 하나, 체결·손절·청산·필터는 엔진 부품과 조합).
"""
import numpy as np

R_MEAS = 0.0010 ** 2
Q = {"S": 0.0001 ** 2, "F": 0.0003 ** 2}


def kalman_line(close, q, r=R_MEAS):
    """로그 가격에 [수준, 기울기] 칼만. 반환 (선 가격 배열, 기울기 배열)."""
    z = np.log(np.asarray(close, float))
    n = len(z)
    lvl, slp = np.full(n, np.nan), np.full(n, np.nan)
    if n == 0:
        return lvl, slp
    x = np.array([z[0], 0.0])
    P = np.eye(2) * 1e-2
    F = np.array([[1.0, 1.0], [0.0, 1.0]])
    Qm = q * np.array([[0.25, 0.5], [0.5, 1.0]])
    H = np.array([1.0, 0.0])
    for i in range(n):
        if i > 0:
            x = F @ x
            P = F @ P @ F.T + Qm
        y = z[i] - x[0]
        S = P[0, 0] + r
        K = P[:, 0] / S
        x = x + K * y
        P = P - np.outer(K, H @ P)
        lvl[i], slp[i] = x[0], x[1]
    return np.exp(lvl), slp


def _kf(D, key):
    c = D.b5["c"]
    step = int(D.b5["m"][1] - D.b5["m"][0]) if len(c) > 1 else 0
    k = f"_kf_{key}_{len(c)}_{step}"     # search.py 가 봉 길이(1·3·5·15분)를 바꿔 끼우므로 봉 길이별로 따로 저장
    if k not in D.ctx:
        D.ctx[k] = kalman_line(D.b5["c"], Q[key])
    return D.ctx[k]


def make(first, bar_ref):
    def pb(key):
        def e(D):
            b = D.b5
            kl, ks = _kf(D, key)

            def t(i, s):
                if i < 4:
                    return None
                if not all(s * (b["c"][k] - kl[k]) > 0 for k in range(i - 3, i)):
                    return None
                if not all(s * ks[k] > 0 for k in range(i - 3, i)):
                    return None
                touch = b["l"][i] <= kl[i] * 1.001 if s > 0 else b["h"][i] >= kl[i] * 0.999
                if touch and s * (b["c"][i] - kl[i]) > 0 and s * (b["c"][i] - b["o"][i]) > 0:
                    return bar_ref(b, i, s)
                return None
            return first(D, t)
        return e

    def cross(key):
        def e(D):
            b = D.b5
            kl, ks = _kf(D, key)

            def t(i, s):
                if i < 2:
                    return None
                if s * (b["c"][i - 1] - kl[i - 1]) < 0 and s * (b["c"][i] - kl[i]) > 0 and s * ks[i] > 0:
                    return bar_ref(b, i, s)
                return None
            return first(D, t)
        return e

    return {"KF_PB_S": pb("S"), "KF_PB_F": pb("F"), "KF_X_S": cross("S"), "KF_X_F": cross("F")}


def register(g):
    """parts.py 끝에서 register(globals()) 로 부른다: ENTRIES 에 더하고 NEW_BY_VERSION 에 'v90' 으로 기록."""
    new = make(g["_first"], g["_bar_ref"])
    g["ENTRIES"].update(new)
    g["NEW_BY_VERSION"]["v90"] = tuple(new)   # 루틴 버전 번호(v22~)와 겹치지 않게 v90 으로 고정 — 입장 심사 대상에 들어감
