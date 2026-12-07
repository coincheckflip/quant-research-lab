# -*- coding: utf-8 -*-
"""
engine/parts.py — 탐색 엔진 부품: 날 필터 · 방향 · 진입 신호 · 체결 · 손절 · 청산(+불타기)
새 부품은 각 사전(FILTERS, ENTRIES, EXECS, STOPS)에 함수를 더하거나 EXITS 에 이름을 더하고 sim() 에 계산을 넣는다.
모든 부품은 '그 시점까지 아는 정보'만 쓴다(data.py 머리말).
"""
import math

import numpy as np

import harness as H
from engine.data import EOD_M, LAST_ENTRY_M

M = H.M
COST = 0.0008          # 왕복 (메이커 진입 + 테이커 청산) — 사용자 실제 조건
SIG_A, SIG_B = 30, 330  # 신호 봉 시작 10:00 ~ 15:00 (10:00 이전 신호 없음 → 날 필터가 10:00 정보까지 쓸 수 있음)
TF = 5                  # 신호 봉 길이(분). search.py 가 1·3·15 로 바꿔 가며 D.b5 를 그 봉으로 바꿔 끼운다(그리드는 5 고정)

# ── 날 필터 (10:00 까지 아는 정보) ────────────────────────


def _vol30(D):
    return float(D.v[D.m < 30].sum()) / max(D.ctx["vol30_avg"], 1.0)


def _ib30(D):
    x = D.m < 30
    return (float(D.h[x].max()) - float(D.l[x].min())) / max(D.ctx["ib30_avg"], 1e-9)


def _mv30(D):
    x = np.where(D.m < 30)[0]
    return float(D.c[x[-1]]) / D.ctx["open"] - 1 if len(x) else 0.0


FILTERS = {
    "all": lambda D: True,
    "gap>=1%": lambda D: abs(D.ctx["gap"]) >= 0.01,
    "gap<1%": lambda D: abs(D.ctx["gap"]) < 0.01,
    "rvol30>=1.3": lambda D: _vol30(D) >= 1.3,
    "rvol30<1": lambda D: _vol30(D) < 1.0,
    "atr_hi": lambda D: D.ctx["atr_hi"],
    "atr_lo": lambda D: not D.ctx["atr_hi"],
    "prev_nr7": lambda D: D.ctx["nr7"],
    "move30>=1.5%": lambda D: abs(_mv30(D)) >= 0.015,
    "ib30_wide": lambda D: _ib30(D) >= 1.2,
    # v2 (전날까지 정보): 요일 · 전날 몸통 · 갭 위치 · 5일 수익률 (문턱 ±5% 미리 고정)
    "dow_tue_thu": lambda D: D.ctx["weekday"] in (1, 2, 3),
    "dow_ex_mon_fri": lambda D: D.ctx["weekday"] not in (0, 4),
    "prev_up": lambda D: bool(D.ctx["prev_up"]),
    "prev_down": lambda D: not D.ctx["prev_up"],
    "gap_in_range": lambda D: bool(D.ctx["gap_in"]),
    "gap_out_range": lambda D: not D.ctx["gap_in"],
    "ret5_hot": lambda D: D.ctx["ret5"] >= 0.05,
    "ret5_cold": lambda D: D.ctx["ret5"] <= -0.05,
    # v3 (전날 종가까지의 외부 일봉·실적일): VIX 가 20일 평균 위/아래 · VIX9D/VIX>1 · 실적 반응일
    "vix_hi": lambda D: D.ctx["vix_hi"],
    "vix_calm": lambda D: D.ctx["vix_calm"],
    "vix9_fear": lambda D: D.ctx["vix9_fear"],
    "earn_react": lambda D: D.ctx["earn_react"],
    "not_earn_react": lambda D: not D.ctx["earn_react"],
}

# ── 방향 ──────────────────────────────────────────────
DIRS = {
    "both": lambda D, s: True,
    "long": lambda D, s: s > 0,
    "regime50": lambda D, s: (s > 0) == D.ctx["sma50_up"],
}

# ── 진입 신호: 그날 방향별 첫 신호 (5분봉 위치 i, 손절 기준가 ref) ─────────


def _first(D, test):
    """test(i, s) -> ref 또는 None. 반환 {s: (i, ref)}"""
    b = D.b5
    out = {}
    for i in range(1, len(b["m"]) - 1):
        m = int(b["m"][i])
        if m < SIG_A or m > SIG_B:
            continue
        for s in (1, -1):
            if s in out:
                continue
            ref = test(i, s)
            if ref is not None:
                out[s] = (i, ref)
        if len(out) == 2:
            break
    return out


def _bar_ref(b, i, s):
    return float(b["l"][i]) if s > 0 else float(b["h"][i])


def e_pb2(D, t1=150, anchor=False):
    rule = dict(M.RULE, t0=SIG_A, t1=max(t1, SIG_A))
    rule_pc = dict(rule, anchor="pc", pc=D.ctx["pc"])
    vw = list(D.b5["vw"])

    def t(i, s):
        r = M.pull_at(D.b5list, vw, i, s, rule)
        if r is None and anchor:
            r = M.pull_at(D.b5list, vw, i, s, rule_pc)
        return r
    return _first(D, t)


def e_ema_pb(D):
    b = D.b5

    def t(i, s):
        e = b["ema20"]
        if i < 7 or np.isnan(e[i - 6]) or s * (b["c"][i] / D.ctx["open"] - 1) < 0.01:
            return None
        if not all(s * (b["c"][k] - e[k]) > 0 for k in range(i - 6, i)):
            return None
        touch = b["l"][i] <= e[i] * 1.002 if s > 0 else b["h"][i] >= e[i] * 0.998
        if touch and s * (b["c"][i] - e[i]) > 0 and s * (b["c"][i] - b["o"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_orb30(D):
    b = D.b5
    x = b["m"] < 30
    hi, lo = float(b["h"][x].max()), float(b["l"][x].min())

    def t(i, s):
        lvl = hi if s > 0 else lo
        if s * (b["c"][i] - lvl) > 0 and s * (b["c"][i - 1] - lvl) <= 0:
            return lo if s > 0 else hi
        return None
    return _first(D, t)


def e_hod(D):
    b = D.b5

    def t(i, s):
        if b["m"][i] < 90:
            return None
        ext = b["h"][:i].max() if s > 0 else b["l"][:i].min()
        if s * (b["c"][i] - ext) > 0 and s * (b["c"][i] - b["vw"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_vwap_reclaim(D):
    b = D.b5

    def t(i, s):
        if i < 3:
            return None
        if all(s * (b["c"][k] - b["vw"][k]) < 0 for k in (i - 2, i - 1)) and s * (b["c"][i] - b["vw"][i]) > 0 \
                and s * (b["c"][i] - b["o"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_noise(D):
    b = D.b5
    sig = D.ctx["noise"]
    up0, dn0 = max(D.ctx["open"], D.ctx["pc"]), min(D.ctx["open"], D.ctx["pc"])

    def t(i, s):
        m_end = int(b["m"][i]) + TF - 1
        if (m_end + 1) % 30 != 0 or np.isnan(sig[m_end]):
            return None
        bd = up0 * (1 + sig[m_end]) if s > 0 else dn0 * (1 - sig[m_end])
        if s * (b["c"][i] - bd) > 0:
            return min(bd, b["vw"][i]) if s > 0 else max(bd, b["vw"][i])
        return None
    return _first(D, t)


def e_mom60(D):
    b = D.b5

    def t(i, s):
        if int(b["m"][i]) != 60 - TF:
            return None
        mv = b["c"][i] / D.ctx["open"] - 1
        if s * mv >= 0.01:
            return float(b["l"][: i + 1].min()) if s > 0 else float(b["h"][: i + 1].max())
        return None
    return _first(D, t)


def e_gapgo(D):
    b = D.b5
    g = D.ctx["gap"]
    x = b["m"] < 15
    hi, lo = float(b["h"][x].max()), float(b["l"][x].min())

    def t(i, s):
        if s * g < 0.015:
            return None
        lvl = hi if s > 0 else lo
        if s * (b["c"][i] - lvl) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_vwap2sd_fade(D):
    b = D.b5
    tp = (b["h"] + b["l"] + b["c"]) / 3
    cv = np.cumsum(b["v"])
    vw = b["vw"]
    var = np.cumsum(tp * tp * b["v"]) / np.maximum(cv, 1) - vw ** 2
    sd = np.sqrt(np.clip(var, 0, None))

    def t(i, s):
        # s=+1 : 아래 −2σ 밖에서 마감 뒤 다시 안으로 → 롱
        band_prev = vw[i - 1] - s * 2 * sd[i - 1]
        band = vw[i] - s * 2 * sd[i]
        if s * (b["c"][i - 1] - band_prev) < 0 and s * (b["c"][i] - band) > 0:
            return float(min(b["l"][i - 1], b["l"][i])) if s > 0 else float(max(b["h"][i - 1], b["h"][i]))
        return None
    return _first(D, t)


def e_rsi_pb(D):
    b = D.b5

    def t(i, s):
        r = b["rsi"]
        if np.isnan(r[i - 1]) or s * (b["c"][i] / D.ctx["open"] - 1) < 0.015:
            return None
        lo_th, hi_th = (40, 45) if s > 0 else (60, 55)
        if s > 0 and r[i - 1] < lo_th and r[i] > hi_th:
            return float(b["l"][max(0, i - 3): i + 1].min())
        if s < 0 and r[i - 1] > lo_th and r[i] < hi_th:
            return float(b["h"][max(0, i - 3): i + 1].max())
        return None
    return _first(D, t)


def e_drive_pb(D):
    b = D.b5
    x = b["m"] < 15
    hi, lo = float(b["h"][x].max()), float(b["l"][x].min())
    mv = float(b["c"][x][-1]) / D.ctx["open"] - 1

    def t(i, s):
        if s * mv < 0.015:
            return None
        mid = (hi + lo) / 2
        touch = b["l"][i] <= mid if s > 0 else b["h"][i] >= mid
        if touch and s * (b["c"][i] - mid) > 0 and s * (b["c"][i] - b["o"][i]) > 0:
            return lo if s > 0 else hi
        return None
    return _first(D, t)



# ── v2 진입 7종 (2026-10-05 설정 세션) ──────────────────────
def e_pdh_retest(D):
    """전일 고가(저가)를 종가로 넘긴 뒤 되돌아와 닿고 다시 위에서 마감"""
    b = D.b5
    ph, pl = D.ctx["ph"], D.ctx["pl"]

    def t(i, s):
        lvl = ph if s > 0 else pl
        if not any(s * (b["c"][k] - lvl) > 0 for k in range(0, i)):
            return None
        touch = b["l"][i] <= lvl * 1.002 if s > 0 else b["h"][i] >= lvl * 0.998
        if touch and s * (b["c"][i] - lvl) > 0 and s * (b["c"][i] - b["o"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_or15_fail(D):
    """첫 15분 범위를 한쪽으로 종가 돌파했다가 다시 범위 안으로 마감 → 반대 방향 (s=+1: 아래 돌파 실패 → 롱)"""
    b = D.b5
    x = b["m"] < 15
    if not x.any():
        return {}
    hi, lo = float(b["h"][x].max()), float(b["l"][x].min())

    def t(i, s):
        lvl = lo if s > 0 else hi
        broke = [k for k in range(0, i) if b["m"][k] >= 15 and -s * (b["c"][k] - lvl) > 0]
        if not broke or s * (b["c"][i] - lvl) <= 0:
            return None
        k0 = broke[0]
        return float(b["l"][k0:i + 1].min()) if s > 0 else float(b["h"][k0:i + 1].max())
    return _first(D, t)


def e_volspike(D):
    """직전 20봉 평균의 3배 거래량 봉이 VWAP 같은 쪽에서 몸통 방향으로 마감 → 그 방향"""
    b = D.b5

    def t(i, s):
        if i < 6:
            return None
        avg = float(np.mean(b["v"][max(0, i - 20):i]))
        if avg <= 0 or b["v"][i] < 3 * avg:
            return None
        if s * (b["c"][i] - b["o"][i]) > 0 and s * (b["c"][i] - b["vw"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def _vw_sd(b):
    tp = (b["h"] + b["l"] + b["c"]) / 3
    cv = np.cumsum(b["v"])
    var = np.cumsum(tp * tp * b["v"]) / np.maximum(cv, 1) - b["vw"] ** 2
    return np.sqrt(np.clip(var, 0, None))


def e_vwap1sd_pb(D):
    """강한 추세(직전 3봉이 VWAP+1σ 밖)에서 +1σ 선까지 눌렸다가 몸통 방향 마감"""
    b = D.b5
    sd = _vw_sd(b)

    def t(i, s):
        if i < 4:
            return None
        band = b["vw"] + s * sd
        if not all(s * (b["c"][k] - band[k]) > 0 for k in range(i - 3, i)):
            return None
        touch = b["l"][i] <= band[i] if s > 0 else b["h"][i] >= band[i]
        if touch and s * (b["c"][i] - band[i]) > 0 and s * (b["c"][i] - b["o"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_first_bar(D):
    """첫 봉(개장 TF분) 방향으로, 10:00 이후 첫 봉 고가(저가) 종가 돌파"""
    b = D.b5
    if len(b["m"]) == 0 or b["m"][0] != 0:
        return {}
    d0 = np.sign(b["c"][0] - b["o"][0])
    hi, lo = float(b["h"][0]), float(b["l"][0])

    def t(i, s):
        if s != d0:
            return None
        lvl = hi if s > 0 else lo
        if s * (b["c"][i] - lvl) > 0:
            return lo if s > 0 else hi
        return None
    return _first(D, t)


def e_inside_break(D):
    """안쪽 봉(직전 봉 범위 안) 다음 봉이 그 범위를 VWAP 같은 쪽으로 종가 돌파"""
    b = D.b5

    def t(i, s):
        if i < 2:
            return None
        inside = b["h"][i - 1] <= b["h"][i - 2] and b["l"][i - 1] >= b["l"][i - 2]
        if not inside:
            return None
        lvl = b["h"][i - 1] if s > 0 else b["l"][i - 1]
        if s * (b["c"][i] - lvl) > 0 and s * (b["c"][i] - b["vw"][i]) > 0:
            return float(b["l"][i - 1]) if s > 0 else float(b["h"][i - 1])
        return None
    return _first(D, t)


def e_open_reclaim(D):
    """2봉 이상 시가 반대편에 있다가 시가를 몸통 방향으로 되찾아 마감"""
    b = D.b5
    op = D.ctx["open"]

    def t(i, s):
        if i < 3:
            return None
        if all(s * (b["c"][k] - op) < 0 for k in (i - 2, i - 1)) and s * (b["c"][i] - op) > 0 \
                and s * (b["c"][i] - b["o"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── 클라우드 v4 진입 (2026-10-05 루틴) — OR15_FAIL 은 설정 세션 정의와 겹쳐 OR15_FAIL2 로 이름 바꿈 ──
def e_vol_surge(D):
    """v4: 거래량 급증 봉(직전 20봉 평균의 3배 + 몸통 방향) 마감 뒤 같은 방향 추종. 손절 기준 = 급증 봉 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 21:
            return None
        base = float(np.mean(b["v"][i - 20:i]))
        if base <= 0 or b["v"][i] < 3 * base or s * (b["c"][i] - b["o"][i]) <= 0:
            return None
        return _bar_ref(b, i, s)
    return _first(D, t)


def e_or15_fail2(D):
    """v4: 개장 15분 범위 이탈 뒤 5분봉 종가가 다시 범위 안으로 복귀 → 반대 방향(실패 돌파 반전). s=+1: 하단 이탈 후 복귀."""
    b = D.b5
    x = b["m"] < 15
    hi, lo = float(b["h"][x].max()), float(b["l"][x].min())

    def t(i, s):
        if b["m"][i] < 15 or i < 4:
            return None
        lvl_out = lo if s > 0 else hi
        broke = any(s * (b["c"][k] - lvl_out) < 0 for k in range(3, i) if b["m"][k] >= 15)
        if broke and s * (b["c"][i] - lvl_out) > 0 and s * (b["c"][i - 1] - lvl_out) <= 0:
            return float(b["l"][max(0, i - 3): i + 1].min()) if s > 0 else float(b["h"][max(0, i - 3): i + 1].max())
        return None
    return _first(D, t)


def e_first5_dir(D):
    """v4: 개장 첫 5분봉 방향을 따라가되 되돌림 봉(역방향 마감) 다음 순방향 마감 봉(VWAP 위)에서 진입."""
    b = D.b5
    s0 = 1 if b["c"][0] >= b["o"][0] else -1

    def t(i, s):
        if s != s0 or i < 2:
            return None
        if s * (b["c"][i - 1] - b["o"][i - 1]) < 0 and s * (b["c"][i] - b["o"][i]) > 0 \
                and s * (b["c"][i] - b["vw"][i]) > 0:
            return float(b["l"][i - 1]) if s > 0 else float(b["h"][i - 1])
        return None
    return _first(D, t)


# ── 클라우드 v6 진입 (2026-10-05 13:52 루틴) — 출처: 알 브룩스 · 브라이트슈타인 · ICT · 존 카터 · 워리어 트레이딩 ──
def e_h2_l2(D):
    """v6 (알 브룩스 High 2 / Low 2): VWAP·EMA20 같은 쪽 추세에서, 직전 12봉 안의 스윙 끝 뒤 두 번째 눌림 다리가 끝나고
    이전 봉 고가(저가)를 몸통 방향으로 넘는 봉. 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 8 or np.isnan(b["ema20"][i]):
            return None
        if s * (b["c"][i] - b["vw"][i]) <= 0 or s * (b["c"][i] - b["ema20"][i]) <= 0 or s * (b["c"][i] - b["o"][i]) <= 0:
            return None
        lo_i = max(0, i - 12)
        ext = lo_i + int(np.argmax(b["h"][lo_i:i] if s > 0 else -b["l"][lo_i:i]))
        legs = 0
        down = False
        for k in range(max(ext, 1) + 1, i):
            weak = (b["h"][k] <= b["h"][k - 1]) if s > 0 else (b["l"][k] >= b["l"][k - 1])
            if weak and not down:
                legs += 1
            down = weak
        brk = (b["h"][i] > b["h"][i - 1]) if s > 0 else (b["l"][i] < b["l"][i - 1])
        if legs == 2 and brk:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_capitulation_fade(D):
    """v6 (브라이트슈타인): VWAP 에서 일봉 ATR(10일) 의 0.6배 이상 벌어지고 직전 20봉 평균의 3배 거래량(이 봉 또는 앞 봉) 뒤
    반전 봉 → 반대 방향. s=+1: VWAP 아래 투매 뒤 양봉. 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5
    atr_d = D.ctx["atr10p"] * D.ctx["pc"]

    def t(i, s):
        if i < 21:
            return None
        base = float(np.mean(b["v"][i - 20:i]))
        dist = (b["vw"][i] - b["l"][i]) if s > 0 else (b["h"][i] - b["vw"][i])
        if base <= 0 or (b["v"][i - 1] < 3 * base and b["v"][i] < 3 * base):
            return None
        if dist < 0.6 * atr_d or s * (b["c"][i] - b["o"][i]) <= 0:
            return None
        return _bar_ref(b, i, s)
    return _first(D, t)


def e_fvg_retrace(D):
    """v6 (ICT FVG): 직전 4~15봉 안에 3봉 공백(1번 봉 고가 < 3번 봉 저가)이 생기고, 신호 봉이 공백 안으로 되돌아와
    공백 아래끝(위끝) 위(아래)에서 몸통 방향 마감 → 원래 방향. 손절 기준 = 공백 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 6:
            return None
        for k in range(i - 4, max(i - 15, 0) - 1, -1):
            if s > 0:
                bot, top = b["h"][k], b["l"][k + 2]
                if top > bot and b["l"][i] <= top and b["c"][i] > bot and b["c"][i] > b["o"][i] \
                        and b["l"][k + 3:i].min() > bot:
                    return float(bot)
            else:
                top, bot = b["l"][k], b["h"][k + 2]
                if top > bot and b["h"][i] >= bot and b["c"][i] < top and b["c"][i] < b["o"][i] \
                        and b["h"][k + 3:i].max() < top:
                    return float(top)
        return None
    return _first(D, t)


def e_squeeze(D):
    """v6 (존 카터 TTM Squeeze): 볼린저(20,2) 가 켈트너(20, 1.5×ATR14) 안에 있다가(직전 봉) 밖으로 나온 봉 →
    종가가 20봉 평균 위면 롱, 아래면 숏. 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5
    c = b["c"]

    def on(j):
        if j < 20 or np.isnan(b["atr"][j]):
            return None
        w = c[j - 19:j + 1]
        return 2 * float(w.std()) < 1.5 * float(b["atr"][j]), float(w.mean())

    def t(i, s):
        a, cur = on(i - 1), on(i)
        if a is None or cur is None or not a[0] or cur[0]:
            return None
        if s * (c[i] - cur[1]) > 0 and s * (c[i] - b["o"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_red_to_green(D):
    """v6 (워리어 트레이딩 Red-to-Green): 시가가 전일 종가 아래(위)에서 출발해 5분봉 종가가 전일 종가를 처음 위(아래)로
    넘는 몸통 봉 → 롱(숏). 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5
    pc = D.ctx["pc"]

    def t(i, s):
        if s * (D.ctx["open"] - pc) >= 0:
            return None
        if s * (b["c"][i] - pc) > 0 and s * (b["c"][i - 1] - pc) <= 0 and s * (b["c"][i] - b["o"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── v7 사용자 차트 설정 (토스 1분봉): 세션 VWAP ± kσ 밴드 · 볼린저(200,2) 상한선 · 합류 ──
# VWAP 가격 = (고+저)/2, 정규장 시작부터 누적, σ = 같은 가중 표준편차. 밴드·볼린저는 1분봉 기준으로 계산하고
# 5분 신호 봉이 끝난 시점(그 봉 안의 1분봉까지)의 값만 쓴다. BB200 은 전날 마지막 200개 1분 종가로 예열.
def _lv(D):
    """1분 단위 밴드 배열 (그날 한 번만 계산). 키: vw, sd, bbu(볼린저 상한, 예열 부족이면 nan)"""
    c = D.ctx
    if "_lv" in c:
        return c["_lv"]
    p = (D.h + D.l) / 2
    v = D.v.astype(np.float64)
    s0 = np.cumsum(v)
    s1 = np.cumsum(v * p)
    s2 = np.cumsum(v * p * p)
    vw = np.where(s0 > 0, s1 / np.maximum(s0, 1), D.c)
    sd = np.sqrt(np.clip(np.where(s0 > 0, s2 / np.maximum(s0, 1) - vw * vw, 0), 0, None))
    allc = np.concatenate([c["prev_c1"], D.c])
    n0 = len(c["prev_c1"])
    cs = np.concatenate([[0], np.cumsum(allc)])
    cq = np.concatenate([[0], np.cumsum(allc * allc)])
    bbu = np.full(len(D.c), np.nan)
    for j in range(len(D.c)):
        e = n0 + j + 1
        if e >= 200:
            m_ = (cs[e] - cs[e - 200]) / 200
            var = (cq[e] - cq[e - 200]) / 200 - m_ * m_
            bbu[j] = m_ + 2 * math.sqrt(max(var, 0))
    c["_lv"] = dict(vw=vw, sd=sd, bbu=bbu)
    return c["_lv"]


def _span(D, i):
    """5분 봉 i 에 속한 1분 위치 [a, b) — 봉이 끝난 시점까지"""
    m0 = int(D.b5["m"][i])
    return int(np.searchsorted(D.m, m0)), int(np.searchsorted(D.m, m0 + TF))


def _touch(D, i, s, k, tol=0.001):
    """봉 i 안에서 s=-1: VWAP+kσ 상단에 닿음(고가≥밴드·(1−tol)), s=+1: 하단에 닿음. 밴드 값은 그 1분봉의 값"""
    L = _lv(D)
    a, b = _span(D, i)
    for j in range(a, b):
        if L["sd"][j] <= 0:
            continue
        if s < 0 and D.h[j] >= (L["vw"][j] + k * L["sd"][j]) * (1 - tol):
            return True
        if s > 0 and D.l[j] <= (L["vw"][j] - k * L["sd"][j]) * (1 + tol):
            return True
    return False


def _band_end(D, i, k, up):
    L = _lv(D)
    _, b = _span(D, i)
    j = b - 1
    return L["vw"][j] + (k if up else -k) * L["sd"][j]


def _mk_vwb_fade(k):
    def e(D):
        b5 = D.b5

        def t(i, s):
            # s=+1: 하단 밴드 터치 후 양봉 마감(밴드 위), s=-1: 상단 터치 후 음봉 마감(밴드 아래)
            if s * (b5["c"][i] - b5["o"][i]) <= 0 or not _touch(D, i, s, k):
                return None
            if s * (b5["c"][i] - _band_end(D, i, k, s < 0)) <= 0:
                return None
            return _bar_ref(b5, i, s)
        return _first(D, t)
    return e


def _mk_vwb_retest(k):
    def e(D):
        b5 = D.b5

        def t(i, s):
            # s=+1: 상단 밴드 종가 돌파 뒤(직전 2~6봉 안) 되돌아와 상단 밴드 위에서 지지 확인 양봉. s=-1 대칭(하단)
            if i < 4 or s * (b5["c"][i] - b5["o"][i]) <= 0:
                return None
            up = s > 0
            lvl_now = _band_end(D, i, k, up)
            if s * (b5["c"][i] - lvl_now) <= 0:
                return None
            lo = b5["l"][i] if s > 0 else b5["h"][i]
            if s * (lo - lvl_now) > 0.001 * lvl_now:
                return None
            if not any(s * (b5["c"][q] - _band_end(D, q, k, up)) > 0 for q in range(max(0, i - 6), i - 1)):
                return None
            return _bar_ref(b5, i, s)
        return _first(D, t)
    return e


def e_bb200_fade(D):
    """v7: 1분 볼린저(200,2) 상한선 터치 뒤 음봉 마감(상한선 아래) → 숏 (사용자 차트엔 상한선만 있음)"""
    b5, L = D.b5, _lv(D)

    def t(i, s):
        if s > 0 or b5["c"][i] >= b5["o"][i]:
            return None
        a, b = _span(D, i)
        up = L["bbu"][a:b]
        if np.isnan(up).any() or not (D.h[a:b] >= up).any() or b5["c"][i] >= L["bbu"][b - 1]:
            return None
        return _bar_ref(b5, i, s)
    return _first(D, t)


def e_bb200_walk(D):
    """v7: 5분봉 종가가 연속 2봉 1분 볼린저(200,2) 상한선 위, 마지막 봉 양봉 → 롱 (밴드 워크)"""
    b5, L = D.b5, _lv(D)

    def t(i, s):
        if s < 0 or i < 2 or b5["c"][i] <= b5["o"][i]:
            return None
        for q in (i - 1, i):
            j = _span(D, q)[1] - 1
            if np.isnan(L["bbu"][j]) or b5["c"][q] <= L["bbu"][j]:
                return None
        return _bar_ref(b5, i, s)
    return _first(D, t)


def e_confl_fade(D):
    """v7 합류: VWAP+2σ 와 볼린저(200,2) 상한이 0.2% 안에서 겹친 자리에 닿고(둘 중 높은 쪽) 음봉 마감 → 숏"""
    b5, L = D.b5, _lv(D)

    def t(i, s):
        if s > 0 or b5["c"][i] >= b5["o"][i]:
            return None
        a, b = _span(D, i)
        for j in range(a, b):
            if L["sd"][j] <= 0 or np.isnan(L["bbu"][j]):
                continue
            v2 = L["vw"][j] + 2 * L["sd"][j]
            if abs(v2 / L["bbu"][j] - 1) <= 0.002 and D.h[j] >= max(v2, L["bbu"][j]) * 0.999 \
                    and b5["c"][i] < min(v2, L["bbu"][j]):
                return _bar_ref(b5, i, s)
        return None
    return _first(D, t)



# ── v8 앵커 VWAP 밴드 (사용자 요청: 토스 '고정 VWAP, 고저 중 평균' 밴드) ──
# 앵커 = 전일 고점 봉(PDH) · 전일 저점 봉(PDL) · 이번 주 첫 봉(WK, 월요일이면 세션과 같음). 가격 = (고+저)/2, k σ 밴드.
def _lva(D, anchor):
    key = "_lva_" + anchor
    c = D.ctx
    if key in c:
        return c[key]
    hist = c["hist"]
    n = len(D.c)
    if anchor == "WK":
        wk = D.d.isocalendar()[1], D.d.isocalendar()[0]
        seg = [x for x in hist if (x[0].isocalendar()[1], x[0].isocalendar()[0]) == wk]
        hs = [x[1] for x in seg]
        ls = [x[2] for x in seg]
        vs = [x[3] for x in seg]
    else:
        pd_ = hist[-1]
        k0 = int(np.argmax(pd_[1])) if anchor == "PDH" else int(np.argmin(pd_[2]))
        hs, ls, vs = [pd_[1][k0:]], [pd_[2][k0:]], [pd_[3][k0:]]
    H_ = np.concatenate(hs + [D.h])
    L_ = np.concatenate(ls + [D.l])
    V_ = np.concatenate(vs + [D.v.astype(np.float64)])
    off = len(H_) - n
    p = (H_ + L_) / 2
    s0, s1, s2 = np.cumsum(V_), np.cumsum(V_ * p), np.cumsum(V_ * p * p)
    vw = np.where(s0 > 0, s1 / np.maximum(s0, 1), p)
    sd = np.sqrt(np.clip(np.where(s0 > 0, s2 / np.maximum(s0, 1) - vw * vw, 0), 0, None))
    c[key] = dict(vw=vw[off:], sd=sd[off:], bbu=np.full(n, np.nan))
    return c[key]


def _mk_avb(anchor, k, mode):
    def e(D):
        L = _lva(D, anchor)
        b5 = D.b5
        # _touch/_band_end 는 D.ctx["_lv"] 를 읽으므로 앵커 값을 잠시 꽂아 쓴다
        D.ctx["_lv"] = L

        def t(i, s):
            if mode == "F":
                if s * (b5["c"][i] - b5["o"][i]) <= 0 or not _touch(D, i, s, k):
                    return None
                if s * (b5["c"][i] - _band_end(D, i, k, s < 0)) <= 0:
                    return None
                return _bar_ref(b5, i, s)
            if i < 4 or s * (b5["c"][i] - b5["o"][i]) <= 0:
                return None
            up = s > 0
            lvl = _band_end(D, i, k, up)
            if s * (b5["c"][i] - lvl) <= 0:
                return None
            lo = b5["l"][i] if s > 0 else b5["h"][i]
            if s * (lo - lvl) > 0.001 * lvl:
                return None
            if not any(s * (b5["c"][q] - _band_end(D, q, k, up)) > 0 for q in range(max(0, i - 6), i - 1)):
                return None
            return _bar_ref(b5, i, s)
        try:
            return _first(D, t)
        finally:
            D.ctx.pop("_lv", None)
    return e



# ── v9 (대기열 '부품 출처 목록' + 유튜브 분석): 20일 종가 고저 재시험 · ICT 유동성 스윕 · 로스 캐머런 불 플래그 · 쌍바닥 · EMA9/20 교차 · RSI 다이버전스 ──
def e_lvl_break_retest(D):
    """v9 (유튜브 '돌파 후 눌림 매수'): 직전 20거래일(어제 제외) 최고 종가를 어제 또는 오늘 장중 5분 종가로 돌파한 뒤,
    그 가격(±0.3%)까지 되돌려 닿고 위에서 양봉 마감 → 롱. s=-1: 20일 최저 종가 대칭. 손절 기준 = 신호 봉 반대 끝."""
    b, c = D.b5, D.ctx
    lv = {1: c["hi20c"], -1: c["lo20c"]}

    def t(i, s):
        L = lv[s]
        if s * (b["c"][i] - b["o"][i]) <= 0 or s * (b["c"][i] - L) <= 0:
            return None
        lo = b["l"][i] if s > 0 else b["h"][i]
        if abs(lo / L - 1) > 0.003 and s * (lo - L) > 0:
            return None
        broke = s * (c["pc"] - L) > 0 or any(s * (b["c"][q] - L) > 0 for q in range(0, i - 1))
        if not broke:
            return None
        if s * (lo - L) > 0.003 * L:
            return None
        return _bar_ref(b, i, s)
    return _first(D, t)


def e_liq_sweep(D):
    """v9 (ICT 유동성 스윕): 신호 봉 또는 직전 봉이 전일 고가(저가)를 넘었다가 신호 봉이 다시 안쪽에서 반대 몸통으로 마감 →
    반대 방향. s=-1: 전일 고가 스윕 뒤 음봉(숏), s=+1: 전일 저가 스윕 뒤 양봉(롱). 손절 기준 = 스윕 봉 극단."""
    b, c = D.b5, D.ctx

    def t(i, s):
        if i < 2:
            return None
        if s < 0:
            if b["c"][i] >= b["o"][i] or b["c"][i] >= c["ph"]:
                return None
            ex = max(b["h"][i], b["h"][i - 1])
            return float(ex) if ex > c["ph"] else None
        if b["c"][i] <= b["o"][i] or b["c"][i] <= c["pl"]:
            return None
        ex = min(b["l"][i], b["l"][i - 1])
        return float(ex) if ex < c["pl"] else None
    return _first(D, t)


def e_bull_flag(D):
    """v9 (로스 캐머런 Bull/Bear Flag): 같은 방향 3봉 연속 장대(합계 1% 이상) 뒤 1~3봉 눌림이 깃대 절반 위(아래)에 머물고,
    신호 봉이 눌림 봉 최고(최저)를 몸통 방향으로 종가 돌파. 손절 기준 = 눌림 구간 반대 끝."""
    b = D.b5

    def t(i, s):
        if s * (b["c"][i] - b["o"][i]) <= 0 or i < 5:
            return None
        for f in (1, 2, 3):
            k = i - f                 # 눌림 마지막 봉 = i-1, 깃대 마지막 봉 = i-f-1
            q = i - f - 1
            if q < 2:
                continue
            if not all(s * (b["c"][x] - b["o"][x]) > 0 for x in (q, q - 1, q - 2)):
                continue
            pole = s * (b["c"][q] - b["o"][q - 2]) / b["o"][q - 2]
            if pole < 0.01:
                continue
            mid = (b["c"][q] + b["o"][q - 2]) / 2
            fl_h, fl_l = b["h"][k:i], b["l"][k:i]
            if s > 0 and fl_l.min() > mid and b["c"][i] > fl_h.max():
                return float(fl_l.min())
            if s < 0 and fl_h.max() < mid and b["c"][i] < fl_l.min():
                return float(fl_h.max())
        return None
    return _first(D, t)


def e_double_bot(D):
    """v9 (쌍바닥/쌍봉): 같은 날 저점 둘이 0.3% 안에서 만나고(사이 3봉 이상) 신호 봉이 사이 고점(목선)을 종가로 처음 돌파 → 롱. s=-1 쌍봉 대칭.
    손절 기준 = 두 저점 중 낮은 쪽."""
    b = D.b5

    def t(i, s):
        if i < 8 or s * (b["c"][i] - b["o"][i]) <= 0:
            return None
        lo_i = max(0, i - 36)
        ext = b["l"][lo_i:i] if s > 0 else b["h"][lo_i:i]
        oth = b["h"][lo_i:i] if s > 0 else b["l"][lo_i:i]
        if len(ext) < 8:
            return None
        j2 = int(np.argmin(ext) if s > 0 else np.argmax(ext))
        # 둘째 극단 = 첫째 극단과 3봉 이상 떨어진 곳에서 0.3% 안에 있는 가장 가까운 극단
        e1 = ext[j2]
        for j1 in range(len(ext) - 4, -1, -1):
            if abs(j1 - j2) >= 4 and abs(ext[j1] / e1 - 1) <= 0.003:
                a, z = sorted((j1, j2))
                neck = oth[a:z + 1].max() if s > 0 else oth[a:z + 1].min()
                if max(a, z) < len(ext) - 1 and s * (b["c"][i] - neck) > 0 \
                        and all(s * (b["c"][x] - neck) <= 0 for x in range(lo_i + z + 1, i)):
                    return float(e1)
                break
        return None
    return _first(D, t)


def e_ema9_20_cross(D):
    """v9: 5분봉 EMA9 가 EMA20(예열 포함)을 VWAP 같은 쪽에서 교차(이전 봉은 반대쪽) → 그 방향. 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5
    c = b["c"]
    e9 = np.empty(len(c))
    k = 2 / 10
    e9[0] = c[0]
    for x in range(1, len(c)):
        e9[x] = c[x] * k + e9[x - 1] * (1 - k)

    def t(i, s):
        if i < 12 or np.isnan(b["ema20"][i]) or np.isnan(b["ema20"][i - 1]):
            return None
        if s * (e9[i] - b["ema20"][i]) > 0 and s * (e9[i - 1] - b["ema20"][i - 1]) <= 0 and s * (c[i] - b["vw"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_rsi_div(D):
    """v9: 가격은 새 저점(고점)인데 RSI(14) 는 앞 저점(고점)보다 3 이상 높은(낮은) 다이버전스 + 반전 몸통 봉 → 반전 방향.
    앞 극단 = 신호 봉 3~15봉 전 구간의 극단, RSI 는 그 극단에서 40 아래(60 위). 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 16 or s * (b["c"][i] - b["o"][i]) <= 0 or np.isnan(b["rsi"][i]):
            return None
        a, z = i - 15, i - 2
        seg = b["l"][a:z] if s > 0 else b["h"][a:z]
        j = a + int(np.argmin(seg) if s > 0 else np.argmax(seg))
        new_ext = (b["l"][i] < b["l"][j]) if s > 0 else (b["h"][i] > b["h"][j])
        if not new_ext or np.isnan(b["rsi"][j]):
            return None
        if s > 0 and b["rsi"][j] < 40 and b["rsi"][i] > b["rsi"][j] + 3:
            return _bar_ref(b, i, s)
        if s < 0 and b["rsi"][j] > 60 and b["rsi"][i] < b["rsi"][j] - 3:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── v10: 마크 피셔 ACD · 알 브룩스 3푸시 웨지 · 구조 전환(MSB) · ABCD · 갭 페이드 ──
def _pivots(b, i, kind, k=2):
    """i 직전까지 확정된(좌우 k봉 확인) 피벗 위치 목록. kind 'h'/'l'. 피벗 p 는 p <= i-1-k 만."""
    arr = b[kind]
    out = []
    for p in range(k, i - k):
        w = arr[p - k:p + k + 1]
        if (kind == "h" and arr[p] == w.max() and (w == arr[p]).sum() == 1) or \
                (kind == "l" and arr[p] == w.min() and (w == arr[p]).sum() == 1):
            out.append(p)
    return out


def e_acd(D):
    """v10 (마크 피셔 ACD): 첫 15분 범위 ± 0.1×일봉ATR 을 A 선으로, 5분봉 종가 두 봉(10분) 연속 A 선 밖 유지 → 그 방향. 손절 기준 = 반대쪽 범위 끝."""
    b = D.b5
    x = b["m"] < 15
    hi, lo = float(b["h"][x].max()), float(b["l"][x].min())
    pad = 0.1 * D.ctx["atr10p"] * D.ctx["pc"]
    A = {1: hi + pad, -1: lo - pad}

    def t(i, s):
        if i < 3:
            return None
        a = A[s]
        if s * (b["c"][i] - a) > 0 and s * (b["c"][i - 1] - a) > 0 and s * (b["c"][i - 2] - a) <= 0:
            return lo if s > 0 else hi
        return None
    return _first(D, t)


def e_wedge_3push(D):
    """v10 (알 브룩스 3푸시 웨지): 확정 피벗 고점 3개가 오르되 밀어 올린 폭이 줄어듦(h2−h1 > h3−h2) → 마지막 피벗 뒤 6봉 안
    음봉이 직전 봉 저가 아래 마감 → 숏. s=+1 은 저점 3개 대칭. 손절 기준 = 3번째 피벗."""
    b = D.b5

    def t(i, s):
        kind = "h" if s < 0 else "l"
        pv = _pivots(b, i, kind)
        if len(pv) < 3 or i - pv[-1] > 8:
            return None
        v = [b[kind][q] for q in pv[-3:]]
        sg = -s    # s=-1(숏): 고점이 오름(+)
        if not (sg * v[1] > sg * v[0] and sg * v[2] > sg * v[1] and sg * (v[1] - v[0]) > sg * (v[2] - v[1]) > 0):
            return None
        if s < 0 and b["c"][i] < b["o"][i] and b["c"][i] < b["l"][i - 1]:
            return float(v[2])
        if s > 0 and b["c"][i] > b["o"][i] and b["c"][i] > b["h"][i - 1]:
            return float(v[2])
        return None
    return _first(D, t)


def e_msb(D):
    """v10 (구조 전환 MSB): 확정 저점 둘이 높아지고(pl1<pl2) 그 사이 최고점을 종가로 처음 돌파 → 롱. s=-1 대칭. 손절 기준 = 둘째 저점(고점)."""
    b = D.b5

    def t(i, s):
        kind = "l" if s > 0 else "h"
        pv = _pivots(b, i, kind)
        if len(pv) < 2:
            return None
        p1, p2 = pv[-2], pv[-1]
        if not (s * (b[kind][p2] - b[kind][p1]) > 0):
            return None
        neck = b["h"][p1:p2 + 1].max() if s > 0 else b["l"][p1:p2 + 1].min()
        if s * (b["c"][i] - neck) > 0 and s * (b["c"][i - 1] - neck) <= 0 and s * (b["c"][i] - b["o"][i]) > 0:
            return float(b[kind][p2])
        return None
    return _first(D, t)


def e_abcd(D):
    """v10 (ABCD): A(피벗 저점)→B(피벗 고점) 상승, C(피벗 저점)가 AB 의 38~62% 되돌림 + A 위, 5분봉 종가가 B 를 처음 돌파 → 롱. s=-1 대칭.
    손절 기준 = C."""
    b = D.b5

    def t(i, s):
        lo_k, hi_k = ("l", "h") if s > 0 else ("h", "l")
        pl, ph = _pivots(b, i, lo_k), _pivots(b, i, hi_k)
        if len(pl) < 2 or not ph:
            return None
        c_ = pl[-1]
        bs = [q for q in ph if q < c_]
        if not bs:
            return None
        b_ = bs[-1]
        as_ = [q for q in pl if q < b_]
        if not as_:
            return None
        a_ = as_[-1]
        A_, B_, C_ = b[lo_k][a_], b[hi_k][b_], b[lo_k][c_]
        ab = s * (B_ - A_)
        if ab <= 0:
            return None
        ret = s * (B_ - C_) / ab
        if 0.38 <= ret <= 0.62 and s * (b["c"][i] - B_) > 0 and s * (b["c"][i - 1] - B_) <= 0 and s * (b["c"][i] - b["o"][i]) > 0:
            return float(C_)
        return None
    return _first(D, t)


def e_gap_fade(D):
    """v10 (GAP_FILL): 갭 0.5~2% 출발 후 첫 15분이 갭 반대 방향 마감(상승 갭이면 15분 음봉) 이고 아직 전일 종가를 안 넘었으면
    10:00 이후 첫 봉에서 전일 종가 쪽으로 진입. 손절 기준 = 신호 봉 반대 끝."""
    b, c = D.b5, D.ctx
    g = c["gap"]
    if not (0.005 <= abs(g) <= 0.02):
        return {}
    x = b["m"] < 15
    d15 = float(b["c"][x][-1]) - float(b["o"][x][0])
    sg = -1 if g > 0 else 1
    if d15 * sg <= 0:
        return {}

    def t(i, s):
        if s != sg or s * (c["pc"] - b["c"][i]) <= 0:
            return None
        return _bar_ref(b, i, s)
    return _first(D, t)



# ── v11: 린다 라쉬케 Turtle Soup · 프라이스액션 핀바 · 와이코프 스프링 · 래리 윌리엄스 아웃사이드 반전 ──
def e_turtle_soup(D):
    """v11 (린다 라쉬케 Turtle Soup): 직전 20거래일(어제 포함) 최저가(최고가)를 장중 5분봉이 깼다가 그 봉이 레벨 위(아래)에서 양봉(음봉)
    마감 → 롱(숏). 손절 기준 = 신호 봉 반대 끝."""
    b, c = D.b5, D.ctx
    lv = {1: c["lo20l"], -1: c["hi20h"]}

    def t(i, s):
        L = lv[s]
        if s > 0 and b["l"][i] < L and b["c"][i] > L and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and b["h"][i] > L and b["c"][i] < L and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_pin_bar(D):
    """v11 (프라이스액션 핀바/해머): 최근 12봉 최저(최고)를 낸 봉이 아래(위) 꼬리 ≥ 범위의 60%, 몸통이 반대쪽 1/3 안, 종가가 시가 이상(이하)
    → 롱(숏). 손절 기준 = 꼬리 끝."""
    b = D.b5

    def t(i, s):
        if i < 12:
            return None
        rng = b["h"][i] - b["l"][i]
        if rng <= 0:
            return None
        if s > 0:
            ext = b["l"][i] <= b["l"][i - 12:i].min()
            tail = (min(b["o"][i], b["c"][i]) - b["l"][i]) / rng
            ok = ext and tail >= 0.6 and b["c"][i] >= b["o"][i] and (b["c"][i] - b["l"][i]) / rng >= 0.66
        else:
            ext = b["h"][i] >= b["h"][i - 12:i].max()
            tail = (b["h"][i] - max(b["o"][i], b["c"][i])) / rng
            ok = ext and tail >= 0.6 and b["c"][i] <= b["o"][i] and (b["h"][i] - b["c"][i]) / rng >= 0.66
        return _bar_ref(b, i, s) if ok else None
    return _first(D, t)


def e_spring(D):
    """v11 (와이코프 스프링/업스러스트): 직전 3~14봉 범위(폭 ≤ 1.5%)의 저점(고점)을 신호 봉이 깼다가 같은 봉에서 범위 안으로 양봉(음봉) 마감
    → 롱(숏). 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 14:
            return None
        h_, l_ = b["h"][i - 14:i - 2], b["l"][i - 14:i - 2]
        lo, hi = float(l_.min()), float(h_.max())
        if hi / lo - 1 > 0.015:
            return None
        if s > 0 and b["l"][i] < lo and b["c"][i] > lo and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and b["h"][i] > hi and b["c"][i] < hi and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_outside_rev(D):
    """v11 (래리 윌리엄스 아웃사이드 반전): 직전 3봉이 하락(상승) 중에 신호 봉이 직전 봉을 감싸고(고가↑·저가↓) 직전 봉 고가(저가)
    위(아래)에서 마감 → 롱(숏). 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 4:
            return None
        if not (b["h"][i] > b["h"][i - 1] and b["l"][i] < b["l"][i - 1]):
            return None
        if s > 0 and all(b["c"][q] < b["c"][q - 1] for q in (i - 1, i - 2, i - 3)) and b["c"][i] > b["h"][i - 1]:
            return _bar_ref(b, i, s)
        if s < 0 and all(b["c"][q] > b["c"][q - 1] for q in (i - 1, i - 2, i - 3)) and b["c"][i] < b["l"][i - 1]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── v12: 래리 코너스 RSI(2) · 토비 크레이블 NR4/ID · 켈트너 돌파 · 리처드 데니스 도치안 20 ──
def _rsi2(c):
    out = np.full(len(c), np.nan)
    if len(c) < 3:
        return out
    d = np.diff(c)
    g, l = np.clip(d, 0, None), np.clip(-d, 0, None)
    ag, al = g[:2].mean(), l[:2].mean()
    out[2] = 100 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(3, len(c)):
        ag = (ag + g[i - 1]) / 2
        al = (al + l[i - 1]) / 2
        out[i] = 100 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def e_connors_rsi2(D):
    """v12 (래리 코너스 RSI(2)): 5분 RSI(2, 그날 봉만) < 5 이고 50일선 위 날이면 롱, > 95 이고 50일선 아래 날이면 숏 (평균 회귀).
    손절 기준 = 신호 봉 반대 끝."""
    b = D.b5
    r2 = _rsi2(b["c"])
    up = D.ctx["sma50_up"]

    def t(i, s):
        if i < 6 or np.isnan(r2[i]):
            return None
        if s > 0 and up and r2[i] < 5:
            return _bar_ref(b, i, s)
        if s < 0 and (not up) and r2[i] > 95:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_nr4_break(D):
    """v12 (토비 크레이블 NR4/ID): 직전 봉이 최근 4봉 중 가장 좁고(NR4) 그 앞 봉 안쪽(인사이드)일 때, 신호 봉이 그 봉 고가(저가)를 종가로 돌파 →
    그 방향. 손절 기준 = 좁은 봉 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 5:
            return None
        n = i - 1
        rng = [b["h"][q] - b["l"][q] for q in range(n - 3, n + 1)]
        if rng[-1] != min(rng) or not (b["h"][n] <= b["h"][n - 1] and b["l"][n] >= b["l"][n - 1]):
            return None
        if s > 0 and b["c"][i] > b["h"][n]:
            return float(b["l"][n])
        if s < 0 and b["c"][i] < b["l"][n]:
            return float(b["h"][n])
        return None
    return _first(D, t)


def e_keltner_break(D):
    """v12 (체스터 켈트너 채널 돌파): 5분 종가가 EMA20 ± 2×ATR14 밖으로 처음 마감(직전 봉은 안) → 그 방향(모멘텀). 손절 기준 = 신호 봉 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 2 or np.isnan(b["ema20"][i]) or np.isnan(b["atr"][i]) or np.isnan(b["atr"][i - 1]) or np.isnan(b["ema20"][i - 1]):
            return None
        if s * (b["c"][i] - (b["ema20"][i] + s * 2 * b["atr"][i])) > 0 \
                and s * (b["c"][i - 1] - (b["ema20"][i - 1] + s * 2 * b["atr"][i - 1])) <= 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_donchian20(D):
    """v12 (리처드 데니스 터틀 20봉 돌파): 5분 종가가 직전 20봉(그날 봉) 최고(최저)를 처음 넘음 → 그 방향. 손절 기준 = 직전 20봉 반대 끝."""
    b = D.b5

    def t(i, s):
        if i < 21:
            return None
        hi, lo = float(b["h"][i - 20:i].max()), float(b["l"][i - 20:i].min())
        if s > 0 and b["c"][i] > hi and b["c"][i - 1] <= float(b["h"][i - 21:i - 1].max()):
            return lo
        if s < 0 and b["c"][i] < lo and b["c"][i - 1] >= float(b["l"][i - 21:i - 1].min()):
            return hi
        return None
    return _first(D, t)


# ── v13 새 부품 (다양성: 가격행동·레벨 / 오실레이터 2 / 이동평균 / 추세 / 거래량) ──


def e_open_break_fail(D):
    """v13 (가격 행동 · 실패한 돌파 반전): 5분 종가가 그날 시가 ∓0.3% 밖으로 마감했다가 다시 시가 안쪽(반대편)으로 양(음)봉 마감 →
    롱(숏). 손절 기준 = 이탈 구간 극값."""
    b = D.b5
    op = float(D.o[0])

    def t(i, s):
        # s>0: 시가 아래 0.3% 밖 마감이 먼저 있었고, 지금 시가 위로 양봉 마감
        brk = [k for k in range(0, i) if s * (b["c"][k] - op * (1 - s * 0.003)) < 0]
        if not brk or s * (b["c"][i] - op) <= 0 or s * (b["c"][i] - b["o"][i]) <= 0:
            return None
        k0 = brk[0]
        return float(b["l"][k0:i + 1].min()) if s > 0 else float(b["h"][k0:i + 1].max())
    return _first(D, t)


def e_pdc_reclaim_fail(D):
    """v13 (레벨 · 전일 종가 실패 돌파 반전): 전일 종가 ∓0.5% 밖에서 5분 종가 마감 후 다시 전일 종가 위(아래)로 양(음)봉 마감 → 롱(숏)."""
    b = D.b5
    pc = float(D.ctx["pc"])

    def t(i, s):
        brk = [k for k in range(0, i) if s * (b["c"][k] - pc * (1 - s * 0.005)) < 0]
        if not brk or s * (b["c"][i] - pc) <= 0 or s * (b["c"][i] - b["o"][i]) <= 0:
            return None
        k0 = brk[0]
        return float(b["l"][k0:i + 1].min()) if s > 0 else float(b["h"][k0:i + 1].max())
    return _first(D, t)


def _stoch(b, n=14, k_s=3, d_s=3):
    h, l, c = b["h"], b["l"], b["c"]
    raw = np.full(len(c), np.nan)
    for i in range(n - 1, len(c)):
        hh, ll = h[i - n + 1:i + 1].max(), l[i - n + 1:i + 1].min()
        raw[i] = 50.0 if hh == ll else 100 * (c[i] - ll) / (hh - ll)
    k = np.full(len(c), np.nan)
    for i in range(n - 1 + k_s - 1, len(c)):
        k[i] = raw[i - k_s + 1:i + 1].mean()
    d = np.full(len(c), np.nan)
    for i in range(n - 1 + k_s - 1 + d_s - 1, len(c)):
        d[i] = k[i - d_s + 1:i + 1].mean()
    return k, d


def e_stoch_cross(D):
    """v13 (오실레이터 · 스토캐스틱 슬로우 14,3,3 · 조지 레인): 직전 봉 %K<20 이고 %K 가 %D 를 위로 교차 → 롱 (>80 에서 아래로 교차 → 숏).
    손절 기준 = 신호 봉 반대 끝."""
    b = D.b5
    k, d = _stoch(b)

    def t(i, s):
        if i < 1 or np.isnan(d[i]) or np.isnan(d[i - 1]):
            return None
        if s > 0 and k[i - 1] < 20 and k[i - 1] <= d[i - 1] and k[i] > d[i]:
            return _bar_ref(b, i, s)
        if s < 0 and k[i - 1] > 80 and k[i - 1] >= d[i - 1] and k[i] < d[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_cci_rev(D):
    """v13 (오실레이터 · CCI(20) 램버트): 직전 봉 CCI < -100 이고 이번 봉 CCI ≥ -100(과매도 탈출) → 롱 (+100 대칭 → 숏). 그날 봉만 사용."""
    b = D.b5
    tp = (b["h"] + b["l"] + b["c"]) / 3
    cci = np.full(len(tp), np.nan)
    for i in range(19, len(tp)):
        w = tp[i - 19:i + 1]
        md = float(np.abs(w - w.mean()).mean())
        cci[i] = 0.0 if md == 0 else (tp[i] - w.mean()) / (0.015 * md)

    def t(i, s):
        if i < 1 or np.isnan(cci[i]) or np.isnan(cci[i - 1]):
            return None
        if s > 0 and cci[i - 1] < -100 and cci[i] >= -100:
            return _bar_ref(b, i, s)
        if s < 0 and cci[i - 1] > 100 and cci[i] <= 100:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_ema_stretch_fade(D):
    """v13 (이동평균 · 이격 과열 반전): 직전 봉 종가가 EMA20 에서 2.5×ATR14 이상 벌어졌고(위 → 숏, 아래 → 롱) 이번 봉이 반대 몸통으로 마감 →
    평균 회귀. 손절 기준 = 신호 봉·직전 봉의 극값."""
    b = D.b5

    def t(i, s):
        if i < 2 or np.isnan(b["ema20"][i - 1]) or np.isnan(b["atr"][i - 1]):
            return None
        gap = (b["c"][i - 1] - b["ema20"][i - 1]) / b["atr"][i - 1]
        if s > 0 and gap <= -2.5 and b["c"][i] > b["o"][i]:
            return float(min(b["l"][i], b["l"][i - 1]))
        if s < 0 and gap >= 2.5 and b["c"][i] < b["o"][i]:
            return float(max(b["h"][i], b["h"][i - 1]))
        return None
    return _first(D, t)


def e_supertrend_flip(D):
    """v13 (추세 · 슈퍼트렌드 ATR14×3, 올리비에 세반): 종가가 슈퍼트렌드 선을 위로(아래로) 돌파해 방향이 뒤집힌 봉 → 그 방향.
    그날 봉 + 예열 ATR. 손절 기준 = 슈퍼트렌드 선."""
    b = D.b5
    n = len(b["c"])
    st = np.full(n, np.nan)
    dr = np.zeros(n, int)
    fu = fl = None
    for i in range(n):
        a = b["atr"][i]
        if np.isnan(a):
            continue
        mid = (b["h"][i] + b["l"][i]) / 2
        u, l = mid + 3 * a, mid - 3 * a
        if fu is None:
            fu, fl, dr[i] = u, l, 1
            st[i] = fl
            continue
        pcl = b["c"][i - 1]
        fu = u if (u < fu or pcl > fu) else fu
        fl = l if (l > fl or pcl < fl) else fl
        if dr[i - 1] > 0:
            dr[i] = -1 if b["c"][i] < fl else 1
        else:
            dr[i] = 1 if b["c"][i] > fu else -1
        st[i] = fl if dr[i] > 0 else fu

    def t(i, s):
        if i < 2 or dr[i - 1] == 0 or dr[i] == 0:
            return None
        if dr[i] == s and dr[i - 1] == -s:
            return float(st[i])
        return None
    return _first(D, t)


def e_mfi_rev(D):
    """v13 (거래량 · MFI(14) 자금흐름지수, 퀏 아이트 & 쿠던): 직전 봉 MFI < 20 이고 이번 봉 MFI 상승 + 양봉 → 롱 (>80 대칭 → 숏). 그날 봉만."""
    b = D.b5
    tp = (b["h"] + b["l"] + b["c"]) / 3
    rm = tp * b["v"]
    n = len(tp)
    mfi = np.full(n, np.nan)
    for i in range(14, n):
        up = sum(rm[k] for k in range(i - 13, i + 1) if tp[k] > tp[k - 1])
        dn = sum(rm[k] for k in range(i - 13, i + 1) if tp[k] < tp[k - 1])
        mfi[i] = 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)

    def t(i, s):
        if i < 1 or np.isnan(mfi[i]) or np.isnan(mfi[i - 1]):
            return None
        if s > 0 and mfi[i - 1] < 20 and mfi[i] > mfi[i - 1] and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and mfi[i - 1] > 80 and mfi[i] < mfi[i - 1] and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


# ── v14 (2026-10-06): 다른 종목 선행 2 · 논문 1 · 거래량 1 · 추세 1 · 레벨 1 · 변동성 1 ────────
_OTH = {}


def _other_day(sym, d):
    """다른 종목 그날 1분봉 (m 분, 시가, 종가) — 없으면 None. 봉 시각 보정 여부가 불확실해 쓸 때 2분 여유를 둔다."""
    if sym not in _OTH:
        try:
            by, _ = H.all_days(sym)
        except Exception:
            by = {}
        _OTH[sym] = by
    bx = _OTH[sym].get(d)
    if not bx:
        return None
    mm = np.array([M.et_min(x[0])[1] - M.OPEN_M for x in bx], dtype=np.int16)
    return mm, np.array([x[1] for x in bx]), np.array([x[4] for x in bx])


def _oth_ret(od, m_end):
    """다른 종목의 시가 대비 수익률 — m_end-2 분까지 완성된 봉만"""
    if od is None:
        return None
    mm, o, c = od
    k = int(np.searchsorted(mm, m_end - 2)) - 1
    if k < 0 or mm[0] > 5:
        return None
    return float(c[k] / o[0] - 1)


def _mk_lead(sym, thr, mode):
    """mode 'LAG': 다른 종목이 시가 대비 thr 이상 움직였는데 SOXL 은 그 방향으로 1.5배도 못 따라감 → 따라잡기(양봉 확인).
    mode 'DIV': 다른 종목은 thr 이상 움직였는데 SOXL 은 반대 방향 → 따라잡기."""
    def f(D):
        b = D.b5
        od = _other_day(sym, D.d)
        if od is None:
            return {}
        o0 = float(D.o[0])
        tfm = int(b["m"][1] - b["m"][0]) if len(b["m"]) > 1 else TF

        def t(i, s):
            r = _oth_ret(od, int(b["m"][i]) + tfm)
            if r is None or s * r < thr:
                return None
            rs = float(b["c"][i] / o0 - 1)
            ok = (s * rs < 1.5 * s * r) if mode == "LAG" else (s * rs < 0)
            if ok and s * (b["c"][i] - b["o"][i]) > 0:
                return _bar_ref(b, i, s)
            return None
        return _first(D, t)
    return f


def e_lev_rebal_late(D):
    """v14 (논문 · 레버리지 ETF 장 마감 재조정, Cheng·Madhavan 2009): 시가 대비 |수익률| ≥ 전날까지 10일 평균 일변동폭(atr10p) 인 날
    15:00 봉(마지막 신호 봉)에서 그 방향 → 마감까지."""
    b = D.b5
    o0 = float(D.o[0])
    thr = D.ctx["atr10p"]

    def t(i, s):
        if int(b["m"][i]) < SIG_B:
            return None
        if s * float(b["c"][i] / o0 - 1) >= thr:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_obv_accum(D):
    """v14 (거래량 · OBV 매집, 그랜빌): OBV 가 직전 20봉 최고(최저)를 새로 넘었는데 가격은 아직 20봉 고점(저점)을 못 넘음 + 양봉(음봉) → 그 방향."""
    b = D.b5
    c, v = b["c"], b["v"].astype(np.float64)
    obv = np.concatenate([[0.0], np.cumsum(np.sign(np.diff(c)) * v[1:])])

    def t(i, s):
        if i < 21:
            return None
        w = slice(i - 20, i)
        if s > 0 and obv[i] > obv[w].max() and c[i] < c[w].max() and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and obv[i] < obv[w].min() and c[i] > c[w].min() and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_psar_flip(D):
    """v14 (추세 · 파라볼릭 SAR 0.02/0.2, 와일더): SAR 이 뒤집힌 봉(가격이 SAR 을 넘음) → 그 방향. 그날 봉만. 손절 기준 = 직전 SAR(극값)."""
    b = D.b5
    h, l = b["h"], b["l"]
    n = len(h)
    if n < 3:
        return {}
    up = True
    sar, ep, af = float(l[0]), float(h[0]), 0.02
    dr = np.zeros(n, int)
    dr[0] = 1
    sars = np.full(n, np.nan)
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar:
                up, sar, ep, af = False, ep, float(l[i]), 0.02
            elif h[i] > ep:
                ep, af = float(h[i]), min(af + 0.02, 0.2)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar:
                up, sar, ep, af = True, ep, float(h[i]), 0.02
            elif l[i] < ep:
                ep, af = float(l[i]), min(af + 0.02, 0.2)
        dr[i] = 1 if up else -1
        sars[i] = sar

    def t(i, s):
        if i < 3 or dr[i] != s or dr[i - 1] != -s:
            return None
        return float(sars[i])
    return _first(D, t)


def e_pivot_fade(D):
    """v14 (레벨 · 전일 플로어 피벗 S1/R1, 전날까지): 신호 봉이 S1 을 (저가로) 건드리고 S1 위 양봉 마감 → 롱, R1 대칭 → 숏. 손절 기준 = 신호 봉 끝."""
    b = D.b5
    ph, pl, pc = D.ctx["ph"], D.ctx["pl"], D.ctx["pc"]
    pv = (ph + pl + pc) / 3
    r1, s1 = 2 * pv - pl, 2 * pv - ph

    def t(i, s):
        if s > 0 and b["l"][i] <= s1 < b["c"][i] and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and b["h"][i] >= r1 > b["c"][i] and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_bb20_reentry(D):
    """v14 (변동성 · 볼린저(20,2) 재진입, 볼린저): 직전 봉 종가가 밴드 밖, 이번 봉 종가가 밴드 안으로 복귀 → 반대 방향(평균 회귀). 그날 봉만."""
    b = D.b5
    c = b["c"]

    def band(i):
        w = c[i - 19:i + 1]
        mu, sd = float(w.mean()), float(w.std())
        return mu - 2 * sd, mu + 2 * sd

    def t(i, s):
        if i < 20:
            return None
        lo1, hi1 = band(i - 1)
        lo, hi = band(i)
        if s > 0 and c[i - 1] < lo1 and c[i] >= lo:
            return float(min(b["l"][i], b["l"][i - 1]))
        if s < 0 and c[i - 1] > hi1 and c[i] <= hi:
            return float(max(b["h"][i], b["h"][i - 1]))
        return None
    return _first(D, t)


def e_adx_di_cross(D):
    """v15 (추세 · ADX/DMI, 와일더): +DI 가 -DI 를 위로 교차(숏은 반대)하고 ADX(14) ≥ 20 → 그 방향. 그날 5분봉만(14봉 예열)."""
    b = D.b5
    h, l, c = b["h"].astype(float), b["l"].astype(float), b["c"].astype(float)
    n = len(c)
    if n < 30:
        return {}
    up, dn = h[1:] - h[:-1], l[:-1] - l[1:]
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
    a = 1 / 14

    def wil(x):
        o = np.zeros(len(x))
        o[0] = x[0]
        for k in range(1, len(x)):
            o[k] = o[k - 1] * (1 - a) + x[k] * a
        return o
    trs, ps, ms = wil(tr), wil(pdm), wil(mdm)
    pdi = 100 * ps / np.maximum(trs, 1e-9)
    mdi = 100 * ms / np.maximum(trs, 1e-9)
    dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9)
    adx = wil(dx)
    # 위 배열 인덱스 k 는 봉 k+1 에 해당

    def t(i, s):
        k = i - 1
        if k < 14:
            return None
        if adx[k] < 20:
            return None
        if s > 0 and pdi[k - 1] <= mdi[k - 1] and pdi[k] > mdi[k]:
            return _bar_ref(b, i, s)
        if s < 0 and mdi[k - 1] <= pdi[k - 1] and mdi[k] > pdi[k]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_hma_turn(D):
    """v15 (이동평균 · 헐 이동평균 HMA(16), 앨런 헐): HMA 기울기가 음→양(숏은 양→음)으로 바뀌는 봉 → 그 방향. 그날 5분봉만."""
    b = D.b5
    c = b["c"].astype(float)

    def wma(x, n):
        w = np.arange(1, n + 1, dtype=float)
        o = np.full(len(x), np.nan)
        for k in range(n - 1, len(x)):
            o[k] = (x[k - n + 1:k + 1] * w).sum() / w.sum()
        return o
    w1, w2 = wma(c, 8), wma(c, 16)
    raw = 2 * w1 - w2
    hma = wma(np.where(np.isnan(raw), 0.0, raw), 4)
    hma[:16 + 3] = np.nan

    def t(i, s):
        if i < 22 or np.isnan(hma[i]) or np.isnan(hma[i - 1]) or np.isnan(hma[i - 2]):
            return None
        d1, d0 = hma[i] - hma[i - 1], hma[i - 1] - hma[i - 2]
        if s > 0 and d0 <= 0 < d1 and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and d0 >= 0 > d1 and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_force_pb(D):
    """v15 (거래량 · 엘더 포스 인덱스, 알렉산더 엘더): EMA13 이 오르는 중(내리는 중)인데 포스(종가변화×거래량)의 2봉 EMA 가 0 아래(위)로 눌렸다가
    이번 봉에 0 을 되넘음 → 추세 방향 눌림 진입."""
    b = D.b5
    c, v = b["c"].astype(float), b["v"].astype(float)
    n = len(c)
    if n < 20:
        return {}
    f = np.concatenate([[0.0], np.diff(c) * v[1:]])

    def ema(x, k):
        a = 2 / (k + 1)
        o = np.zeros(len(x))
        o[0] = x[0]
        for j in range(1, len(x)):
            o[j] = o[j - 1] + a * (x[j] - o[j - 1])
        return o
    f2, e13 = ema(f, 2), ema(c, 13)

    def t(i, s):
        if i < 15:
            return None
        if s > 0 and e13[i] > e13[i - 3] and f2[i - 1] < 0 <= f2[i]:
            return _bar_ref(b, i, s)
        if s < 0 and e13[i] < e13[i - 3] and f2[i - 1] > 0 >= f2[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_willr_rev(D):
    """v15 (오실레이터 · 윌리엄스 %R(14), 래리 윌리엄스): %R 이 -100 부근(≤ -95)을 찍은 뒤 이번 봉 -80 을 위로 넘고 양봉 → 롱
    (0 부근 ≥ -5 → -20 아래로 + 음봉 → 숏). 스토캐스틱·CCI 보다 극단 문턱."""
    b = D.b5
    h, l, c = b["h"].astype(float), b["l"].astype(float), b["c"].astype(float)
    n = len(c)
    wr = np.full(n, np.nan)
    for k in range(13, n):
        hh, ll = h[k - 13:k + 1].max(), l[k - 13:k + 1].min()
        wr[k] = -100 * (hh - c[k]) / (hh - ll) if hh > ll else -50.0

    def t(i, s):
        if i < 15 or np.isnan(wr[i - 1]):
            return None
        if s > 0 and np.nanmin(wr[i - 3:i]) <= -95 and wr[i - 1] < -80 <= wr[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and np.nanmax(wr[i - 3:i]) >= -5 and wr[i - 1] > -20 >= wr[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_atr_expand(D):
    """v15 (변동성 · 범위 확장 봉, 토비 크라벨 'Expansion'): 봉 범위(고-저) ≥ 직전 14봉 평균 범위 × 2 이고 종가가 범위 상단 25%(하단 25%)에 마감
    + 직전 10봉 고점(저점) 돌파 → 그 방향 추종."""
    b = D.b5
    h, l, c = b["h"].astype(float), b["l"].astype(float), b["c"].astype(float)

    def t(i, s):
        if i < 15:
            return None
        rng = h[i] - l[i]
        avg = float((h[i - 14:i] - l[i - 14:i]).mean())
        if rng < 2 * avg or rng <= 0:
            return None
        pos = (c[i] - l[i]) / rng
        if s > 0 and pos >= 0.75 and c[i] > h[i - 10:i].max():
            return _bar_ref(b, i, s)
        if s < 0 and pos <= 0.25 and c[i] < l[i - 10:i].min():
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_ichi_tk(D):
    """v16 (추세 · 일목균형표 전환선(9)/기준선(26) 교차, 호소다): 전환선이 기준선을 위로(숏은 아래로) 교차하고 종가가 기준선 쪽(롱: 위) → 그 방향.
    그날 5분봉만(직전 3일 예열 포함 아님 — 26봉 이후 신호)."""
    b = D.b5
    h, l, c = b["h"].astype(float), b["l"].astype(float), b["c"].astype(float)
    n = len(c)
    ten = np.full(n, np.nan)
    kij = np.full(n, np.nan)
    for k in range(25, n):
        ten[k] = (h[k - 8:k + 1].max() + l[k - 8:k + 1].min()) / 2
        kij[k] = (h[k - 25:k + 1].max() + l[k - 25:k + 1].min()) / 2

    def t(i, s):
        if i < 27 or np.isnan(kij[i - 1]):
            return None
        if s > 0 and ten[i - 1] <= kij[i - 1] and ten[i] > kij[i] and c[i] > kij[i]:
            return _bar_ref(b, i, s)
        if s < 0 and ten[i - 1] >= kij[i - 1] and ten[i] < kij[i] and c[i] < kij[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_macd_hist_flip(D):
    """v16 (오실레이터 · MACD(12,26,9) 히스토그램 0선 교차, 제럴드 아펠): 히스토그램이 음→양(숏은 양→음)으로 바뀌는 봉 + 몸통 방향 일치 → 그 방향."""
    b = D.b5
    c = b["c"].astype(float)

    def ema(x, k):
        a = 2 / (k + 1)
        o = np.zeros(len(x))
        o[0] = x[0]
        for j in range(1, len(x)):
            o[j] = o[j - 1] + a * (x[j] - o[j - 1])
        return o
    macd = ema(c, 12) - ema(c, 26)
    hist = macd - ema(macd, 9)

    def t(i, s):
        if i < 30:
            return None
        if s > 0 and hist[i - 1] <= 0 < hist[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and hist[i - 1] >= 0 > hist[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_cmf_cross(D):
    """v16 (거래량 · 차이킨 자금흐름 CMF(20), 마크 차이킨): CMF 가 0 을 위로(숏은 아래로) 교차하고 종가가 EMA20 의 같은 쪽 → 그 방향."""
    b = D.b5
    h, l, c, v = (b[k].astype(float) for k in ("h", "l", "c", "v"))
    n = len(c)
    rng = np.maximum(h - l, 1e-9)
    mfv = ((c - l) - (h - c)) / rng * v
    cmf = np.full(n, np.nan)
    for k in range(19, n):
        sv = v[k - 19:k + 1].sum()
        cmf[k] = mfv[k - 19:k + 1].sum() / sv if sv > 0 else 0.0
    a = 2 / 21
    e20 = np.zeros(n)
    e20[0] = c[0]
    for j in range(1, n):
        e20[j] = e20[j - 1] + a * (c[j] - e20[j - 1])

    def t(i, s):
        if i < 21 or np.isnan(cmf[i - 1]):
            return None
        if s > 0 and cmf[i - 1] <= 0 < cmf[i] and c[i] > e20[i]:
            return _bar_ref(b, i, s)
        if s < 0 and cmf[i - 1] >= 0 > cmf[i] and c[i] < e20[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_nvda_newhigh(D):
    """v16 (다른 종목 · NVDA 신고가 확인): NVDA 가 시가 대비 +0.8% 이상이면서 그날 최고 종가를 새로 쓰는 중(숏은 -0.8% 이하·최저)인데
    SOXL 은 당일 고점(저점)에서 0.3% 이상 떨어져(올라) 있고 양봉(음봉) → SOXL 이 NVDA 를 따라감."""
    b = D.b5
    od = _other_day("NVDA", D.d)
    if od is None:
        return {}
    mm, o, c = od
    tfm = int(b["m"][1] - b["m"][0]) if len(b["m"]) > 1 else TF
    hi, lo = np.maximum.accumulate(b["h"]), np.minimum.accumulate(b["l"])

    def t(i, s):
        k = int(np.searchsorted(mm, int(b["m"][i]) + tfm - 2)) - 1
        if k < 6 or mm[0] > 5:
            return None
        r = float(c[k] / o[0] - 1)
        if s > 0 and r >= 0.008 and c[k] >= c[:k + 1].max() and b["c"][i] <= hi[i] * 0.997 and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and r <= -0.008 and c[k] <= c[:k + 1].min() and b["c"][i] >= lo[i] * 1.003 and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_pdmid_reject(D):
    """v16 (레벨 · 전일 범위 중간선(전일 고저 평균, 전날까지)): 신호 봉 저가가 중간선을 건드리고 그 위 양봉 마감 → 롱, 고가가 건드리고 그 아래
    음봉 마감 → 숏. 피벗 S1·R1 반등(PIVOT_FADE)과 다른 레벨."""
    b = D.b5
    mid = (D.ctx["ph"] + D.ctx["pl"]) / 2

    def t(i, s):
        if s > 0 and b["l"][i] <= mid < b["c"][i] and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and b["h"][i] >= mid > b["c"][i] and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_ema_ribbon_flip(D):
    """v17 (이동평균 · EMA 리본 정렬, 윌리엄스 앨리게이터 계열): EMA5 > EMA10 > EMA20 이 이번 봉에 처음 정렬(직전 봉은 아님) + 종가가 EMA5 위 → 롱 (역정렬 → 숏)."""
    b = D.b5
    c = b["c"].astype(float)

    def ema(x, k):
        a = 2 / (k + 1)
        o = np.zeros(len(x))
        o[0] = x[0]
        for j in range(1, len(x)):
            o[j] = o[j - 1] + a * (x[j] - o[j - 1])
        return o
    e5, e10, e20 = ema(c, 5), ema(c, 10), ema(c, 20)
    up = (e5 > e10) & (e10 > e20)
    dn = (e5 < e10) & (e10 < e20)

    def t(i, s):
        if i < 22:
            return None
        if s > 0 and up[i] and not up[i - 1] and c[i] > e5[i]:
            return _bar_ref(b, i, s)
        if s < 0 and dn[i] and not dn[i - 1] and c[i] < e5[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_stochrsi_cross(D):
    """v17 (오실레이터 · 스토캐스틱 RSI(14,14,3,3), 트레이딩뷰 인기): %K 가 %D 를 위로 교차하고 둘 다 20 아래에서 출발(숏: 80 위) → 그 방향."""
    b = D.b5
    c = b["c"].astype(float)
    n = len(c)
    if n < 40:
        return {}
    d = np.diff(c, prepend=c[0])
    up, dn = np.maximum(d, 0), np.maximum(-d, 0)
    a = 1 / 14
    au, ad = np.zeros(n), np.zeros(n)
    for j in range(1, n):
        au[j] = au[j - 1] * (1 - a) + up[j] * a
        ad[j] = ad[j - 1] * (1 - a) + dn[j] * a
    rsi = 100 - 100 / (1 + au / np.maximum(ad, 1e-9))
    st = np.full(n, np.nan)
    for j in range(13, n):
        w = rsi[j - 13:j + 1]
        st[j] = 100 * (rsi[j] - w.min()) / (w.max() - w.min()) if w.max() > w.min() else 50.0
    k = np.full(n, np.nan)
    dd = np.full(n, np.nan)
    for j in range(15, n):
        k[j] = st[j - 2:j + 1].mean()
    for j in range(17, n):
        dd[j] = k[j - 2:j + 1].mean()

    def t(i, s):
        if i < 18 or np.isnan(dd[i - 1]):
            return None
        if s > 0 and k[i - 1] <= dd[i - 1] and k[i] > dd[i] and k[i - 1] < 20:
            return _bar_ref(b, i, s)
        if s < 0 and k[i - 1] >= dd[i - 1] and k[i] < dd[i] and k[i - 1] > 80:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_bb20_walk(D):
    """v17 (변동성 · 볼린저(20,2) 밴드 타기, 볼린저 'Bollinger on Bollinger'): 종가가 상단 밴드 위에서 마감하고 밴드폭이 직전 봉보다 확대 중 → 롱 (하단 → 숏).
    BB20_REENTRY(평균 회귀)의 반대 해석."""
    b = D.b5
    c = b["c"].astype(float)

    def band(i):
        w = c[i - 19:i + 1]
        mu, sd = float(w.mean()), float(w.std())
        return mu - 2 * sd, mu + 2 * sd

    def t(i, s):
        if i < 21:
            return None
        lo1, hi1 = band(i - 1)
        lo, hi = band(i)
        if hi - lo <= hi1 - lo1:
            return None
        if s > 0 and c[i] > hi and c[i - 1] <= hi1:
            return _bar_ref(b, i, s)
        if s < 0 and c[i] < lo and c[i - 1] >= lo1:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_vol_dryup_break(D):
    """v17 (거래량 · 거래량 고갈 후 돌파, 와이코프 '노 서플라이' 변형): 직전 2봉 거래량이 모두 그 앞 20봉 평균의 70% 미만이다가 이번 봉 거래량 ≥ 1.5배 + 몸통 방향 → 그 방향."""
    b = D.b5
    v = b["v"].astype(float)

    def t(i, s):
        if i < 24:
            return None
        avg = float(v[i - 22:i - 2].mean())
        if avg <= 0 or not (v[i - 2:i] < 0.7 * avg).all() or v[i] < 1.5 * avg:
            return None
        if s > 0 and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_engulf_after_drop(D):
    """v17 (가격 행동 · 장악형 반전, 불코프스키 캔들 통계): 직전 3봉이 연속 하락(종가 기준)한 뒤 이번 양봉이 직전 음봉 몸통을 완전히 감쌈 → 롱 (상승 3봉 뒤 하락 장악 → 숏)."""
    b = D.b5
    o, c = b["o"].astype(float), b["c"].astype(float)

    def t(i, s):
        if i < 5:
            return None
        if s > 0 and c[i - 3] > c[i - 2] > c[i - 1] and c[i - 1] < o[i - 1] and c[i] > o[i] and o[i] <= c[i - 1] and c[i] >= o[i - 1]:
            return float(min(b["l"][i], b["l"][i - 1]))
        if s < 0 and c[i - 3] < c[i - 2] < c[i - 1] and c[i - 1] > o[i - 1] and c[i] < o[i] and o[i] >= c[i - 1] and c[i] <= o[i - 1]:
            return float(max(b["h"][i], b["h"][i - 1]))
        return None
    return _first(D, t)


def _ema_arr(x, k):
    a = 2 / (k + 1)
    o = np.zeros(len(x))
    o[0] = x[0]
    for j in range(1, len(x)):
        o[j] = o[j - 1] + a * (x[j] - o[j - 1])
    return o


def e_ao_cross(D):
    """v18 (오실레이터 · 어썸 오실레이터, 빌 윌리엄스): AO = SMA5(중간가) − SMA34(중간가) 가 0선을 아래→위(숏: 위→아래)로 교차한 봉 + 몸통 방향 일치 → 그 방향."""
    b = D.b5
    mp = (b["h"].astype(float) + b["l"].astype(float)) / 2
    cs = np.concatenate([[0.0], np.cumsum(mp)])
    n = len(mp)
    ao = np.full(n, np.nan)
    for i in range(33, n):
        ao[i] = (cs[i + 1] - cs[i - 4]) / 5 - (cs[i + 1] - cs[i - 33]) / 34

    def t(i, s):
        if i < 35:
            return None
        if s > 0 and ao[i - 1] <= 0 < ao[i] and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and ao[i - 1] >= 0 > ao[i] and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_trix_cross(D):
    """v18 (이동평균 · TRIX(15) 신호선 교차, 잭 허트슨): 종가 EMA 를 3번 겹친 값의 1봉 변화율(TRIX)이 EMA9 신호선을 위로(숏: 아래로) 교차 → 그 방향."""
    b = D.b5
    c = b["c"].astype(float)
    e3 = _ema_arr(_ema_arr(_ema_arr(c, 15), 15), 15)
    trix = np.zeros(len(c))
    trix[1:] = (e3[1:] / e3[:-1] - 1) * 1e4
    sig = _ema_arr(trix, 9)

    def t(i, s):
        if i < 50:
            return None
        if s > 0 and trix[i - 1] <= sig[i - 1] and trix[i] > sig[i]:
            return _bar_ref(b, i, s)
        if s < 0 and trix[i - 1] >= sig[i - 1] and trix[i] < sig[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_aroon_cross(D):
    """v18 (추세 · 아룬 지표, 투샤르 샨데): 25봉 기준 Aroon Up 이 Aroon Down 을 위로(숏: 아래로) 교차하고 Up ≥ 70(숏: Down ≥ 70) → 그 방향."""
    b = D.b5
    h, l = b["h"].astype(float), b["l"].astype(float)
    n = len(h)
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    for i in range(25, n):
        wh, wl = h[i - 25:i + 1], l[i - 25:i + 1]
        up[i] = 100 * (25 - (25 - int(np.argmax(wh)))) / 25
        dn[i] = 100 * (25 - (25 - int(np.argmin(wl)))) / 25

    def t(i, s):
        if i < 27:
            return None
        if s > 0 and up[i - 1] <= dn[i - 1] and up[i] > dn[i] and up[i] >= 70:
            return _bar_ref(b, i, s)
        if s < 0 and dn[i - 1] <= up[i - 1] and dn[i] > up[i] and dn[i] >= 70:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_vwma_cross(D):
    """v18 (거래량 · VWMA(20) vs SMA(20), 거래량 가중 이동평균): 종가가 VWMA 를 아래→위로 넘고 VWMA ≥ SMA(거래량이 오르는 쪽에 실림) → 롱, 반대 → 숏."""
    b = D.b5
    c = b["c"].astype(float)
    v = b["v"].astype(float)
    n = len(c)
    cv = np.concatenate([[0.0], np.cumsum(c * v)])
    vv = np.concatenate([[0.0], np.cumsum(v)])
    cc = np.concatenate([[0.0], np.cumsum(c)])
    vw = np.full(n, np.nan)
    sm = np.full(n, np.nan)
    for i in range(19, n):
        den = vv[i + 1] - vv[i - 19]
        if den > 0:
            vw[i] = (cv[i + 1] - cv[i - 19]) / den
        sm[i] = (cc[i + 1] - cc[i - 19]) / 20

    def t(i, s):
        if i < 21 or np.isnan(vw[i]) or np.isnan(vw[i - 1]):
            return None
        if s > 0 and c[i - 1] <= vw[i - 1] and c[i] > vw[i] and vw[i] >= sm[i]:
            return _bar_ref(b, i, s)
        if s < 0 and c[i - 1] >= vw[i - 1] and c[i] < vw[i] and vw[i] <= sm[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_three_soldiers(D):
    """v18 (가격 행동 · 적삼병/흑삼병, 일본 캔들): 같은 방향 몸통 3봉 연속, 각 봉 종가가 직전 봉 종가보다 앞서고 몸통이 봉 범위의 60% 이상 → 그 방향(추세 지속)."""
    b = D.b5
    o, c, h, l = (b[k].astype(float) for k in ("o", "c", "h", "l"))

    def full(j, s):
        rng = h[j] - l[j]
        return rng > 0 and (c[j] - o[j]) * s >= 0.6 * rng
    def t(i, s):
        if i < 4:
            return None
        if all(full(j, s) for j in (i - 2, i - 1, i)) and (c[i] - c[i - 1]) * s > 0 and (c[i - 1] - c[i - 2]) * s > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_kama_turn(D):
    """v19 (이동평균 · 카우프만 적응형 이동평균 KAMA(10,2,30)): KAMA 가 3봉 연속 오르다가(숏: 내리다가) 종가가 KAMA 를 아래→위로 넘는 봉 → 그 방향."""
    b = D.b5
    c = b["c"].astype(float)
    n = len(c)
    k = np.zeros(n)
    k[:10] = c[:10]
    fast, slow = 2 / 3, 2 / 31
    for i in range(10, n):
        ch = abs(c[i] - c[i - 10])
        vol = float(np.abs(np.diff(c[i - 10:i + 1])).sum())
        er = ch / vol if vol > 0 else 0.0
        sc = (er * (fast - slow) + slow) ** 2
        k[i] = k[i - 1] + sc * (c[i] - k[i - 1])

    def t(i, s):
        if i < 14:
            return None
        if s > 0 and c[i - 1] <= k[i - 1] < c[i] and k[i] > k[i - 1] > k[i - 2]:
            return _bar_ref(b, i, s)
        if s < 0 and c[i - 1] >= k[i - 1] > c[i] and k[i] < k[i - 1] < k[i - 2]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_uo_rev(D):
    """v19 (오실레이터 · 얼티밋 오실레이터(7,14,28), 래리 윌리엄스): UO < 30 에서 올라서는 봉(직전 봉보다 높음) + 양봉 → 롱, UO > 70 에서 꺾이는 음봉 → 숏."""
    b = D.b5
    h, l, c = b["h"].astype(float), b["l"].astype(float), b["c"].astype(float)
    n = len(c)
    pc = np.concatenate([[c[0]], c[:-1]])
    bp = c - np.minimum(l, pc)
    tr = np.maximum(h, pc) - np.minimum(l, pc)
    cb, ct = np.concatenate([[0.0], np.cumsum(bp)]), np.concatenate([[0.0], np.cumsum(tr)])
    uo = np.full(n, np.nan)

    def avg(i, w):
        d = ct[i + 1] - ct[i + 1 - w]
        return (cb[i + 1] - cb[i + 1 - w]) / d if d > 0 else 0.5
    for i in range(28, n):
        uo[i] = 100 * (4 * avg(i, 7) + 2 * avg(i, 14) + avg(i, 28)) / 7

    def t(i, s):
        if i < 30:
            return None
        if s > 0 and uo[i - 1] < 30 and uo[i] > uo[i - 1] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and uo[i - 1] > 70 and uo[i] < uo[i - 1] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_range_contract_break(D):
    """v19 (변동성 · 수축 후 돌파, 크라벨 'NR 패턴'의 장중판): 직전 6봉 전체 범위(최고-최저)가 직전 30봉 평균 봉 범위의 2.5배 미만으로 좁아졌다가 이번 봉이 그 6봉 고점(저점)을 종가로 돌파 → 그 방향."""
    b = D.b5
    h, l, c = b["h"].astype(float), b["l"].astype(float), b["c"].astype(float)

    def t(i, s):
        if i < 36:
            return None
        hh, ll = float(h[i - 6:i].max()), float(l[i - 6:i].min())
        avg = float((h[i - 36:i - 6] - l[i - 36:i - 6]).mean())
        if avg <= 0 or hh - ll >= 2.5 * avg:
            return None
        if s > 0 and c[i] > hh:
            return _bar_ref(b, i, s)
        if s < 0 and c[i] < ll:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_vpt_cross(D):
    """v19 (거래량 · 가격-거래량 추세 VPT, 윌리엄 블라이): VPT(누적 거래량×수익률)가 EMA20 신호선을 위로(숏: 아래로) 교차하고 몸통 방향 일치 → 그 방향."""
    b = D.b5
    c = b["c"].astype(float)
    v = b["v"].astype(float)
    ret = np.zeros(len(c))
    ret[1:] = c[1:] / np.where(c[:-1] > 0, c[:-1], 1) - 1
    vpt = np.cumsum(v * ret)
    sig = _ema_arr(vpt, 20)

    def t(i, s):
        if i < 25:
            return None
        if s > 0 and vpt[i - 1] <= sig[i - 1] and vpt[i] > sig[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and vpt[i - 1] >= sig[i - 1] and vpt[i] < sig[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_dema_cross(D):
    """v20 (이동평균 · DEMA(20), 패트릭 멀로이): 종가가 DEMA = 2·EMA − EMA(EMA) 를 아래→위로(숏: 위→아래) 넘고 몸통 방향 일치 → 그 방향."""
    b = D.b5
    c = b["c"].astype(float)
    e1 = _ema_arr(c, 20)
    dm = 2 * e1 - _ema_arr(e1, 20)

    def t(i, s):
        if i < 45:
            return None
        if s > 0 and c[i - 1] <= dm[i - 1] < c[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and c[i - 1] >= dm[i - 1] > c[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_tsi_cross(D):
    """v20 (오실레이터 · 참 강도 지수 TSI(25,13), 윌리엄 블라우): TSI 가 EMA7 신호선을 위로 교차하는 봉이 TSI<0 영역이면 롱(반등), 아래로 교차하는 봉이 TSI>0 영역이면 숏."""
    b = D.b5
    c = b["c"].astype(float)
    m = np.zeros(len(c))
    m[1:] = np.diff(c)
    num = _ema_arr(_ema_arr(m, 25), 13)
    den = _ema_arr(_ema_arr(np.abs(m), 25), 13)
    tsi = 100 * num / np.where(den > 0, den, 1)
    sig = _ema_arr(tsi, 7)

    def t(i, s):
        if i < 60:
            return None
        if s > 0 and tsi[i - 1] <= sig[i - 1] and tsi[i] > sig[i] and tsi[i] < 0:
            return _bar_ref(b, i, s)
        if s < 0 and tsi[i - 1] >= sig[i - 1] and tsi[i] < sig[i] and tsi[i] > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_vortex_cross(D):
    """v20 (추세 · 보텍스 지표 VI(14), 보트만·세이퍼트): VI+ 가 VI− 를 위로(숏: 아래로) 교차하고 VI+(롱)·VI−(숏) ≥ 1.0 → 그 방향."""
    b = D.b5
    h, l, c = b["h"].astype(float), b["l"].astype(float), b["c"].astype(float)
    n = len(c)
    vmp = np.zeros(n)
    vmm = np.zeros(n)
    tr = np.zeros(n)
    vmp[1:] = np.abs(h[1:] - l[:-1])
    vmm[1:] = np.abs(l[1:] - h[:-1])
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])])
    cp, cm, ct = (np.concatenate([[0.0], np.cumsum(x)]) for x in (vmp, vmm, tr))
    vip = np.full(n, np.nan)
    vim = np.full(n, np.nan)
    for i in range(15, n):
        d = ct[i + 1] - ct[i - 13]
        if d > 0:
            vip[i] = (cp[i + 1] - cp[i - 13]) / d
            vim[i] = (cm[i + 1] - cm[i - 13]) / d

    def t(i, s):
        if i < 17 or np.isnan(vip[i]) or np.isnan(vip[i - 1]):
            return None
        if s > 0 and vip[i - 1] <= vim[i - 1] and vip[i] > vim[i] and vip[i] >= 1.0:
            return _bar_ref(b, i, s)
        if s < 0 and vim[i - 1] <= vip[i - 1] and vim[i] > vip[i] and vim[i] >= 1.0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_harami_break(D):
    """v20 (가격 행동 · 잉태형 돌파, 불코프스키): 직전 봉이 큰 봉(범위 ≥ 그 앞 14봉 평균 1.5배)이고 이번 봉이 그 몸통 안에 완전히 들어간 작은 봉일 때, 다음 봉이 아니라 이번 봉 마감이 큰 봉 방향 쪽 → 큰 봉 방향 추종(큰 봉 양봉이면 롱)."""
    b = D.b5
    o, c, h, l = (b[k].astype(float) for k in ("o", "c", "h", "l"))

    def t(i, s):
        if i < 16:
            return None
        j = i - 1
        avg = float((h[j - 14:j] - l[j - 14:j]).mean())
        if avg <= 0 or h[j] - l[j] < 1.5 * avg:
            return None
        top, bot = max(o[j], c[j]), min(o[j], c[j])
        if not (max(o[i], c[i]) <= top and min(o[i], c[i]) >= bot):
            return None
        if s > 0 and c[j] > o[j] and c[i] >= o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and c[j] < o[j] and c[i] <= o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── v22: 새 진입 5개 (이동평균 엔벨로프 · 오실레이터 CMO · 추세 엘더레이 · 거래량 차이킨 · 가격행동 프랙탈) ──
def e_envelope_reentry(D):
    """v22 (이동평균·변동성 · SMA(20) 엔벨로프 ±0.8%): 종가가 하단 밴드(SMA×0.992) 아래였다가 다시 안으로 마감하는 양봉 → 롱, 상단 밴드 위였다가 안으로 마감하는 음봉 → 숏(되돌림)."""
    b = D.b5
    c = b["c"].astype(float)
    cs = np.concatenate([[0.0], np.cumsum(c)])

    def sma(i):
        return (cs[i + 1] - cs[i - 19]) / 20

    def t(i, s):
        if i < 22:
            return None
        m0, m1 = sma(i - 1), sma(i)
        if s > 0 and c[i - 1] < m0 * 0.992 and c[i] >= m1 * 0.992 and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and c[i - 1] > m0 * 1.008 and c[i] <= m1 * 1.008 and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_cmo_rev(D):
    """v22 (오실레이터 · 챈드 모멘텀 오실레이터 CMO(14), 투샤르 챈드): CMO 가 −50 아래에서 올라서는 봉 → 롱, +50 위에서 꺾이는 봉 → 숏 (몸통 방향 일치)."""
    b = D.b5
    c = b["c"].astype(float)
    n = len(c)
    d = np.zeros(n)
    d[1:] = np.diff(c)
    up = np.concatenate([[0.0], np.cumsum(np.maximum(d, 0))])
    dn = np.concatenate([[0.0], np.cumsum(np.maximum(-d, 0))])
    cmo = np.full(n, np.nan)
    for i in range(14, n):
        u, w = up[i + 1] - up[i - 13], dn[i + 1] - dn[i - 13]
        if u + w > 0:
            cmo[i] = 100 * (u - w) / (u + w)

    def t(i, s):
        if i < 20 or np.isnan(cmo[i]) or np.isnan(cmo[i - 1]):
            return None
        if s > 0 and cmo[i - 1] < -50 and cmo[i] > cmo[i - 1] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and cmo[i - 1] > 50 and cmo[i] < cmo[i - 1] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_elder_ray(D):
    """v22 (추세 · 엘더 레이, 알렉산더 엘더): EMA13 상승 중(3봉 전보다 높음)에 Bear Power(저가−EMA13) < 0 이면서 직전 봉보다 올라온 양봉 → 롱, EMA13 하락 중 Bull Power(고가−EMA13) > 0 이면서 직전 봉보다 내려온 음봉 → 숏."""
    b = D.b5
    h, l, c = (b[k].astype(float) for k in ("h", "l", "c"))
    e = _ema_arr(c, 13)
    bear, bull = l - e, h - e

    def t(i, s):
        if i < 20:
            return None
        if s > 0 and e[i] > e[i - 3] and bear[i] < 0 and bear[i] > bear[i - 1] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and e[i] < e[i - 3] and bull[i] > 0 and bull[i] < bull[i - 1] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_chaikin_cross(D):
    """v22 (거래량 · 차이킨 오실레이터(3,10), 마크 차이킨): 누적/분배선 ADL 의 EMA3−EMA10 이 0 을 위로(숏: 아래로) 넘고 몸통 방향 일치 → 그 방향."""
    b = D.b5
    h, l, c, v = (b[k].astype(float) for k in ("h", "l", "c", "v"))
    rng = np.where(h - l > 0, h - l, 1)
    adl = np.cumsum(((c - l) - (h - c)) / rng * v)
    co = _ema_arr(adl, 3) - _ema_arr(adl, 10)

    def t(i, s):
        if i < 15:
            return None
        if s > 0 and co[i - 1] <= 0 < co[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and co[i - 1] >= 0 > co[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_fractal_break(D):
    """v22 (가격 행동 · 빌 윌리엄스 프랙탈 돌파): 가장 최근에 확정된 5봉 프랙탈 고점(가운데 봉 고가가 좌우 2봉보다 높음, 확정은 2봉 뒤)을 종가가 위로 돌파한 양봉 → 롱, 가장 최근 프랙탈 저점 아래로 돌파한 음봉 → 숏."""
    b = D.b5
    h, l, c = (b[k].astype(float) for k in ("h", "l", "c"))

    def t(i, s):
        if i < 12:
            return None
        for k in range(i - 3, max(i - 25, 2), -1):      # k+2 <= i-1: 확정된 프랙탈만
            if s > 0 and h[k] > max(h[k - 2], h[k - 1], h[k + 1], h[k + 2]):
                if c[i - 1] <= h[k] < c[i] and c[i] > b["o"][i]:
                    return _bar_ref(b, i, s)
                break
            if s < 0 and l[k] < min(l[k - 2], l[k - 1], l[k + 1], l[k + 2]):
                if c[i - 1] >= l[k] > c[i] and c[i] < b["o"][i]:
                    return _bar_ref(b, i, s)
                break
        return None
    return _first(D, t)



# ── v23: 새 진입 5개 (오실레이터 RVI · 거래량 EOM · 추세 선형회귀 기울기 · 가격행동 키 리버설 · 채널 돈치안 중간선) ──
def e_rvi_cross(D):
    """v23 (오실레이터 · 상대 활력 지수 RVI(10), 존 앤더슨): (종가−시가)/(고가−저가) 의 4봉 가중 평균의 10봉 평균이 신호선(4봉 가중)을 위로(숏: 아래로) 교차, RVI<0 영역의 상향 교차만 롱 / RVI>0 영역의 하향 교차만 숏."""
    b = D.b5
    o, h, l, c = (b[k].astype(float) for k in ("o", "h", "l", "c"))
    n = len(c)
    rng = np.where(h - l > 0, h - l, 1e-9)
    x = (c - o) / rng

    def sw(a):
        r = np.zeros(n)
        r[3:] = (a[3:] + 2 * a[2:-1] + 2 * a[1:-2] + a[:-3]) / 6
        return r
    nu, de = sw(x), sw(np.ones(n))
    cn, cd = np.concatenate([[0.0], np.cumsum(nu)]), np.concatenate([[0.0], np.cumsum(de)])
    rvi = np.zeros(n)
    for i in range(12, n):
        rvi[i] = (cn[i + 1] - cn[i - 9]) / max(cd[i + 1] - cd[i - 9], 1e-9)
    sg = sw(rvi)

    def t(i, s):
        if i < 20:
            return None
        if s > 0 and rvi[i - 1] <= sg[i - 1] and rvi[i] > sg[i] and rvi[i] < 0:
            return _bar_ref(b, i, s)
        if s < 0 and rvi[i - 1] >= sg[i - 1] and rvi[i] < sg[i] and rvi[i] > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_eom_cross(D):
    """v23 (거래량 · 움직임의 용이성 EOM(14), 리처드 암스): EOM = ((H+L)/2 변화) / (거래량/(H−L)) 의 14봉 이동평균이 0 을 위로(숏: 아래로) 넘고 몸통 방향 일치 → 그 방향."""
    b = D.b5
    h, l, c, v = (b[k].astype(float) for k in ("h", "l", "c", "v"))
    n = len(c)
    mid = (h + l) / 2
    dm = np.zeros(n)
    dm[1:] = np.diff(mid)
    box = np.where(h - l > 0, v / np.where(h - l > 0, h - l, 1), 1e9)
    raw = dm / np.where(box > 0, box, 1e9) * 1e6
    cs = np.concatenate([[0.0], np.cumsum(raw)])
    eom = np.zeros(n)
    for i in range(14, n):
        eom[i] = (cs[i + 1] - cs[i - 13]) / 14

    def t(i, s):
        if i < 20:
            return None
        if s > 0 and eom[i - 1] <= 0 < eom[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and eom[i - 1] >= 0 > eom[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_linreg_flip(D):
    """v23 (추세 · 선형회귀 기울기, 20봉): 최근 20봉 종가 회귀 기울기(봉당 %)가 음→양으로(숏: 양→음) 바뀐 봉이고 몸통 방향 일치 → 그 방향."""
    b = D.b5
    c = b["c"].astype(float)
    n = len(c)
    xs = np.arange(20) - 9.5
    den = float((xs ** 2).sum())
    sl = np.zeros(n)
    for i in range(19, n):
        w = c[i - 19:i + 1]
        sl[i] = float((xs * (w - w.mean())).sum()) / den / max(w.mean(), 1e-9)

    def t(i, s):
        if i < 25:
            return None
        if s > 0 and sl[i - 1] <= 0 < sl[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and sl[i - 1] >= 0 > sl[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_key_reversal(D):
    """v23 (가격 행동 · 키 리버설 바, 고전): 직전 12봉 최저가를 새로 깬 봉이 직전 봉 종가 위에서 마감 → 롱, 직전 12봉 최고가를 새로 넘은 봉이 직전 봉 종가 아래서 마감 → 숏."""
    b = D.b5
    h, l, c = (b[k].astype(float) for k in ("h", "l", "c"))

    def t(i, s):
        if i < 14:
            return None
        if s > 0 and l[i] < l[i - 12:i].min() and c[i] > c[i - 1] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and h[i] > h[i - 12:i].max() and c[i] < c[i - 1] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_donchian_mid_pb(D):
    """v23 (변동성·채널 · 돈치안 20 중간선 눌림): 20봉 채널 중간선이 3봉 전보다 오르는 중이고 저가가 중간선을 건드린 뒤 중간선 위에서 마감한 양봉 → 롱(숏 대칭: 중간선 하락 중 고가가 닿고 아래서 마감한 음봉)."""
    b = D.b5
    h, l, c = (b[k].astype(float) for k in ("h", "l", "c"))

    def mid(i):
        return (h[i - 19:i + 1].max() + l[i - 19:i + 1].min()) / 2

    def t(i, s):
        if i < 26:
            return None
        m, m3 = mid(i), mid(i - 3)
        if s > 0 and m > m3 and l[i] <= m < c[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and m < m3 and h[i] >= m > c[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── v24: 새 진입 4개 (이동평균 SMA 정렬 눌림 · 오실레이터 RSI50 교차 · 추세 앨리게이터 · 거래량 클라이맥스 반전) ──
def _smma_arr(x, k):
    o = np.zeros(len(x))
    o[0] = x[0]
    for j in range(1, len(x)):
        o[j] = (o[j - 1] * (k - 1) + x[j]) / k
    return o


def e_sma_stack_pb(D):
    """v24 (이동평균 · SMA 10/20/50 정렬 눌림): SMA10>SMA20>SMA50 정렬 중 저가가 SMA20 을 건드리고 SMA20 위에서 마감한 양봉 → 롱(숏: 역정렬, 고가가 SMA20 에 닿고 아래서 마감한 음봉)."""
    b = D.b5
    c, h, l = (b[k].astype(float) for k in ("c", "h", "l"))
    cs = np.concatenate([[0.0], np.cumsum(c)])

    def sm(i, k):
        return (cs[i + 1] - cs[i + 1 - k]) / k

    def t(i, s):
        if i < 52:
            return None
        a, m, z = sm(i, 10), sm(i, 20), sm(i, 50)
        if s > 0 and a > m > z and l[i] <= m < c[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and a < m < z and h[i] >= m > c[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_rsi50_cross(D):
    """v24 (오실레이터 · RSI(14) 중심선 50 교차, 와일더): RSI 가 50 을 위로(숏: 아래로) 넘고 몸통 방향 일치 → 그 방향(추세 전환 확인)."""
    b = D.b5
    c = b["c"].astype(float)
    n = len(c)
    d = np.zeros(n)
    d[1:] = np.diff(c)
    au, ad = _smma_arr(np.maximum(d, 0), 14), _smma_arr(np.maximum(-d, 0), 14)
    rsi = 100 - 100 / (1 + au / np.where(ad > 0, ad, 1e-9))

    def t(i, s):
        if i < 30:
            return None
        if s > 0 and rsi[i - 1] <= 50 < rsi[i] and c[i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and rsi[i - 1] >= 50 > rsi[i] and c[i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_alligator_wake(D):
    """v24 (추세 · 빌 윌리엄스 앨리게이터 13/8/5 SMMA 중간가): 입(5)>이빨(8)>턱(13) 으로 처음 정렬(숏: 반대)되는 봉 + 몸통 방향 일치 → 그 방향(잠에서 깸)."""
    b = D.b5
    h, l = b["h"].astype(float), b["l"].astype(float)
    mp = (h + l) / 2
    jaw, teeth, lips = _smma_arr(mp, 13), _smma_arr(mp, 8), _smma_arr(mp, 5)

    def up(i):
        return lips[i] > teeth[i] > jaw[i]

    def dn(i):
        return lips[i] < teeth[i] < jaw[i]

    def t(i, s):
        if i < 30:
            return None
        if s > 0 and up(i) and not up(i - 1) and b["c"][i] > b["o"][i]:
            return _bar_ref(b, i, s)
        if s < 0 and dn(i) and not dn(i - 1) and b["c"][i] < b["o"][i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_vol_climax_rev(D):
    """v24 (거래량 · 클라이맥스 반전, 와이코프식): 거래량 ≥ 직전 20봉 평균 3배인 봉이 직전 12봉 최저(최고)를 새로 갱신하고 긴 꼬리(아래꼬리 ≥ 범위 50%, 숏은 위꼬리)로 마감 → 롱(숏)."""
    b = D.b5
    o, h, l, c, v = (b[k].astype(float) for k in ("o", "h", "l", "c", "v"))

    def t(i, s):
        if i < 22:
            return None
        av = v[i - 20:i].mean()
        rg = h[i] - l[i]
        if av <= 0 or rg <= 0 or v[i] < 3 * av:
            return None
        if s > 0 and l[i] < l[i - 12:i].min() and (min(o[i], c[i]) - l[i]) >= 0.5 * rg:
            return _bar_ref(b, i, s)
        if s < 0 and h[i] > h[i - 12:i].max() and (h[i] - max(o[i], c[i])) >= 0.5 * rg:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── v25: 새 진입 5개 (다른 종목 반도체 5종 폭 · 논문 Gao 첫30분→마지막 · 피보나치 0.618 · 캔들 샛별/석별 · 하이킨아시 무꼬리) ──
def e_semi_breadth(D):
    """v25 (다른 종목 lead-lag · 반도체 5종 폭): NVDA·AMD·AVGO·MU·TSM 중 4개 이상이 시가 대비 +0.7%(숏: −0.7%) 넘게 움직였고 SOXL 은 그 평균의 1.5배도 못 따라간 날, 양봉(음봉) 마감 봉 → 따라잡기."""
    b = D.b5
    ods = [_other_day(sy, D.d) for sy in ("NVDA", "AMD", "AVGO", "MU", "TSM")]
    if sum(od is not None for od in ods) < 4:
        return {}
    o0 = float(D.o[0])
    tfm = int(b["m"][1] - b["m"][0]) if len(b["m"]) > 1 else TF

    def t(i, s):
        rs_ = [_oth_ret(od, int(b["m"][i]) + tfm) for od in ods]
        rs_ = [r for r in rs_ if r is not None]
        if len(rs_) < 4 or sum(s * r >= 0.007 for r in rs_) < 4:
            return None
        avg = sum(rs_) / len(rs_)
        rs = float(b["c"][i] / o0 - 1)
        if s * rs < 1.5 * s * avg and s * (b["c"][i] - b["o"][i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_first30_last(D):
    """v25 (논문 · 장중 모멘텀, Gao·Han·Li·Zhou 2018): 개장 첫 30분(시가→5분봉 m<30 마지막 종가) 수익률이 ±0.5% 이상이면 그 방향으로, 마지막 신호 봉(15:00)에서 진입 → 마감까지. 단 그 시각 가격이 시가 기준 같은 방향에 있을 때만(되돌려진 날 제외)."""
    b = D.b5
    mm = b["m"]
    k = int(np.searchsorted(mm, 30)) - 1
    if k < 0:
        return {}
    o0 = float(D.o[0])
    r30 = float(b["c"][k] / o0 - 1)
    if abs(r30) < 0.005:
        return {}
    s0 = 1 if r30 > 0 else -1

    def t(i, s):
        if s != s0 or int(mm[i]) < SIG_B:
            return None
        if s * float(b["c"][i] / o0 - 1) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_fib618_pb(D):
    """v25 (레벨 · 피보나치 되돌림, 트레이딩뷰 인기): 그날 지금까지 저점→고점 상승폭(고점 시점이 저점 뒤)이 1.5% 이상일 때, 고점−0.618×폭 선을 저가가 건드리고 그 위에서 양봉 마감(저점은 안 깸) → 롱. 숏 대칭(하락폭 후 0.618 되돌림 터치, 음봉)."""
    b = D.b5
    h, l, c, o = b["h"], b["l"], b["c"], b["o"]

    def t(i, s):
        if i < 6:
            return None
        if s > 0:
            ih = int(np.argmax(h[:i]))
            if ih < 2:
                return None
            lo = float(l[:ih].min())
            hi = float(h[ih])
            if (hi - lo) / lo < 0.015:
                return None
            lvl = hi - 0.618 * (hi - lo)
            if l[i] <= lvl < c[i] and c[i] > o[i] and l[i] > lo:
                return _bar_ref(b, i, s)
        else:
            il = int(np.argmin(l[:i]))
            if il < 2:
                return None
            hi = float(h[:il].max())
            lo = float(l[il])
            if (hi - lo) / hi < 0.015:
                return None
            lvl = lo + 0.618 * (hi - lo)
            if h[i] >= lvl > c[i] and c[i] < o[i] and h[i] < hi:
                return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_morning_star(D):
    """v25 (캔들 패턴 · 샛별/석별, 불코프스키): 3봉 전 큰 음봉(몸통 ≥ 봉 범위 60%) · 2봉 전 작은 몸통(앞 몸통의 30% 이하) · 마지막 양봉이 큰 음봉 몸통 중간 위로 마감 → 롱(대칭 석별 → 숏). 신호 봉 = 마지막 봉."""
    b = D.b5
    o, h, l, c = (b[k].astype(float) for k in ("o", "h", "l", "c"))

    def t(i, s):
        if i < 3:
            return None
        a, m_, z = i - 2, i - 1, i
        ba = s * (c[a] - o[a]) * -1          # 롱이면 음봉 몸통 크기(+)
        rg = h[a] - l[a]
        if rg <= 0 or ba < 0.6 * rg:
            return None
        if abs(c[m_] - o[m_]) > 0.3 * ba:
            return None
        mid = (o[a] + c[a]) / 2
        if s * (c[z] - o[z]) <= 0 or s * (c[z] - mid) <= 0:
            return None
        return _bar_ref(b, i, s)
    return _first(D, t)


def e_ha_nowick(D):
    """v25 (캔들 · 하이킨아시 무꼬리 전환): 하이킨아시 봉이 음→양으로 바뀐 첫 봉이 아래꼬리 없음(HA 시가 = HA 저가) → 롱(대칭: 양→음, 위꼬리 없음 → 숏). 추세 전환 확인형."""
    b = D.b5
    o, h, l, c = (b[k].astype(float) for k in ("o", "h", "l", "c"))
    n = len(c)
    hc = (o + h + l + c) / 4
    ho = np.zeros(n)
    ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    hh = np.maximum.reduce([h, ho, hc])
    hl = np.minimum.reduce([l, ho, hc])

    def t(i, s):
        if i < 3:
            return None
        if s > 0 and hc[i - 1] < ho[i - 1] and hc[i] > ho[i] and abs(ho[i] - hl[i]) <= 1e-6 * c[i]:
            return _bar_ref(b, i, s)
        if s < 0 and hc[i - 1] > ho[i - 1] and hc[i] < ho[i] and abs(hh[i] - ho[i]) <= 1e-6 * c[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


# ── v26: 새 진입 5개 (다른 종목 SOXX·TSM 선행 · 이동평균 SMA50 눌림 · 오실레이터 ROC · 거래량 동반 돌파) ──
def e_sma50_pb(D):
    """v26 (이동평균 · SMA50 눌림): 5분봉 SMA50(전날 봉 포함)이 5봉 전보다 오르는 중이고 저가가 SMA50 을 건드린 뒤 그 위에서 양봉 마감 → 롱(숏 대칭). 전날 데이터 없이 그날 봉만 쓰므로 50봉이 쌓인 뒤(약 13:40)부터."""
    b = D.b5
    o, c, h, l = (b[k].astype(float) for k in ("o", "c", "h", "l"))
    n = len(c)
    cs = np.concatenate([[0.0], np.cumsum(c)])

    def sm(i):
        return (cs[i + 1] - cs[i - 49]) / 50

    def t(i, s):
        if i < 55:
            return None
        m, m5 = sm(i), sm(i - 5)
        if s > 0 and m > m5 and l[i] <= m < c[i] and c[i] > o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and m < m5 and h[i] >= m > c[i] and c[i] < o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_roc12_zero(D):
    """v26 (오실레이터 · ROC(12) 0선 교차): 12봉 전 대비 수익률이 음→양(숏: 양→음)으로 바뀌고 그 봉이 같은 방향 몸통 → 그 방향."""
    b = D.b5
    o, c = b["o"].astype(float), b["c"].astype(float)

    def t(i, s):
        if i < 14:
            return None
        r1, r0 = c[i] - c[i - 12], c[i - 1] - c[i - 13]
        if s > 0 and r0 <= 0 < r1 and c[i] > o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and r0 >= 0 > r1 and c[i] < o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_vol_break(D):
    """v26 (거래량 · 거래량 동반 돌파): 종가가 직전 12봉 최고(최저)를 넘고 그 봉 거래량이 직전 20봉 평균의 2배 이상 + 몸통 방향 일치 → 그 방향 추종."""
    b = D.b5
    o, h, l, c, v = (b[k].astype(float) for k in ("o", "h", "l", "c", "v"))

    def t(i, s):
        if i < 22:
            return None
        av = v[i - 20:i].mean()
        if av <= 0 or v[i] < 2 * av:
            return None
        if s > 0 and c[i] > h[i - 12:i].max() and c[i] > o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and c[i] < l[i - 12:i].min() and c[i] < o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── v27: 새 진입 5개 (다른 종목 MU · 오실레이터 피셔 · 추세/레짐 CHOP · 거래량 A/D선 · 캔들 족집게) ──
def e_fisher_cross(D):
    """v27 (오실레이터 · 피셔 변환 9): 피셔 값이 한 봉 전 피셔 값(신호선)을 아래→위(숏: 위→아래)로 교차하고 몸통 방향 일치 → 그 방향."""
    b = D.b5
    o, h, l, c = (b[k].astype(float) for k in ("o", "h", "l", "c"))
    n = len(c)
    hl2 = (h + l) / 2
    fi = np.zeros(n)
    v = 0.0
    for i in range(n):
        if i < 9:
            continue
        hi, lo = h[i - 8:i + 1].max(), l[i - 8:i + 1].min()
        x = 0.66 * ((hl2[i] - lo) / (hi - lo) - 0.5) + 0.67 * v if hi > lo else 0.0
        v = min(max(x, -0.999), 0.999)
        fi[i] = 0.5 * np.log((1 + v) / (1 - v)) + 0.5 * fi[i - 1]

    def t(i, s):
        if i < 12:
            return None
        if s > 0 and fi[i - 1] <= fi[i - 2] and fi[i] > fi[i - 1] and fi[i - 1] < 0 and c[i] > o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and fi[i - 1] >= fi[i - 2] and fi[i] < fi[i - 1] and fi[i - 1] > 0 and c[i] < o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_chop_trend(D):
    """v27 (추세 · 횡보 지수 CHOP 14): CHOP 가 직전 봉에서 55 이상(횡보)이었다가 이번 봉 45 아래(추세 시작)로 내려가고, 12봉 전 대비 방향으로 몸통 마감 → 그 방향 추종."""
    b = D.b5
    o, h, l, c = (b[k].astype(float) for k in ("o", "h", "l", "c"))
    n = len(c)
    pc_ = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum.reduce([h - l, np.abs(h - pc_), np.abs(l - pc_)])
    ch = np.full(n, 50.0)
    for i in range(14, n):
        rg = h[i - 13:i + 1].max() - l[i - 13:i + 1].min()
        if rg > 0:
            ch[i] = 100 * np.log10(tr[i - 13:i + 1].sum() / rg) / np.log10(14)

    def t(i, s):
        if i < 16 or not (ch[i - 1] >= 55 and ch[i] < 45):
            return None
        d = c[i] - c[i - 6]
        if s > 0 and d > 0 and c[i] > o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and d < 0 and c[i] < o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_adl_cross(D):
    """v27 (거래량 · 누적/분산선 A/D): A/D 선(당일 누적)이 자기 10봉 평균을 아래→위(숏: 위→아래)로 교차 + 종가가 그 방향 몸통 → 그 방향."""
    b = D.b5
    o, h, l, c, v = (b[k].astype(float) for k in ("o", "h", "l", "c", "v"))
    rg = np.where(h > l, h - l, np.nan)
    mf = np.nan_to_num(((c - l) - (h - c)) / rg) * v
    ad = np.cumsum(mf)
    cs = np.concatenate([[0.0], np.cumsum(ad)])

    def sm(i):
        return (cs[i + 1] - cs[i - 9]) / 10

    def t(i, s):
        if i < 12:
            return None
        a1, a0, m1, m0 = ad[i], ad[i - 1], sm(i), sm(i - 1)
        if s > 0 and a0 <= m0 and a1 > m1 and c[i] > o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and a0 >= m0 and a1 < m1 and c[i] < o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_tweezer(D):
    """v27 (캔들 · 족집게 반전): 직전 두 봉이 하락 후 저가 차이 0.05% 이내(저점 쌍) + 첫째 음봉·둘째 양봉 → 롱(고점 쌍: 첫째 양봉·둘째 음봉 → 숏). 다음 봉 시작 진입."""
    b = D.b5
    o, h, l, c = (b[k].astype(float) for k in ("o", "h", "l", "c"))

    def t(i, s):
        if i < 5:
            return None
        if s > 0 and c[i - 1] < o[i - 1] and c[i] > o[i] and abs(l[i] - l[i - 1]) <= 0.0005 * c[i] \
                and c[i - 1] < c[i - 4]:
            return _bar_ref(b, i, s)
        if s < 0 and c[i - 1] > o[i - 1] and c[i] < o[i] and abs(h[i] - h[i - 1]) <= 0.0005 * c[i] \
                and c[i - 1] > c[i - 4]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)



# ── v28: 새 진입 5개 (다른 종목 AVGO · 오실레이터 BOP · 추세 엘더 임펄스 · 변동성 STARC · 레벨 첫 1시간 돌파) ──
def e_bop_cross(D):
    """v28 (오실레이터 · 힘의 균형 BOP): BOP=(종가−시가)/(고가−저가) 의 5봉 평균이 0 을 아래→위(숏: 위→아래)로 교차 + 몸통 방향 일치 → 그 방향."""
    b = D.b5
    o, h, l, c = (b[k].astype(float) for k in ("o", "h", "l", "c"))
    rg = np.where(h > l, h - l, np.nan)
    bop = np.nan_to_num((c - o) / rg)
    cs = np.concatenate([[0.0], np.cumsum(bop)])

    def sm(i):
        return (cs[i + 1] - cs[i - 4]) / 5

    def t(i, s):
        if i < 8:
            return None
        a1, a0 = sm(i), sm(i - 1)
        if s > 0 and a0 <= 0 < a1 and c[i] > o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and a0 >= 0 > a1 and c[i] < o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_elder_impulse(D):
    """v28 (추세 · 엘더 임펄스): EMA13 이 오르고 MACD(12,26,9) 히스토그램도 오르면 '녹색'(내리고 내리면 '적색'). 직전 봉이 녹색이 아니었다가 이번 봉 녹색이 되고 양봉 → 롱(적색 대칭 → 숏)."""
    b = D.b5
    o, c = b["o"].astype(float), b["c"].astype(float)
    n = len(c)

    def ema(x, k):
        a = 2 / (k + 1)
        out = np.empty(n)
        out[0] = x[0]
        for i in range(1, n):
            out[i] = a * x[i] + (1 - a) * out[i - 1]
        return out
    e13 = ema(c, 13)
    macd = ema(c, 12) - ema(c, 26)
    hist = macd - ema(macd, 9)
    col = np.zeros(n, dtype=int)
    for i in range(1, n):
        if e13[i] > e13[i - 1] and hist[i] > hist[i - 1]:
            col[i] = 1
        elif e13[i] < e13[i - 1] and hist[i] < hist[i - 1]:
            col[i] = -1

    def t(i, s):
        if i < 30:
            return None
        if col[i] == s and col[i - 1] != s and s * (c[i] - o[i]) > 0:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_starc_reentry(D):
    """v28 (변동성 · STARC 밴드): SMA6 ± 2×ATR15 밴드 밖으로 마감한 봉 다음 봉이 밴드 안으로 다시 마감 + 몸통이 안쪽 방향 → 되돌림(아래 밖→롱, 위 밖→숏)."""
    b = D.b5
    o, h, l, c = (b[k].astype(float) for k in ("o", "h", "l", "c"))
    n = len(c)
    pc_ = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum.reduce([h - l, np.abs(h - pc_), np.abs(l - pc_)])
    cs, ts = np.concatenate([[0.0], np.cumsum(c)]), np.concatenate([[0.0], np.cumsum(tr)])

    def band(i):
        m = (cs[i + 1] - cs[i - 5]) / 6
        a = (ts[i + 1] - ts[i - 14]) / 15
        return m - 2 * a, m + 2 * a

    def t(i, s):
        if i < 18:
            return None
        lo0, hi0 = band(i - 1)
        lo1, hi1 = band(i)
        if s > 0 and c[i - 1] < lo0 and c[i] >= lo1 and c[i] > o[i]:
            return _bar_ref(b, i, s)
        if s < 0 and c[i - 1] > hi0 and c[i] <= hi1 and c[i] < o[i]:
            return _bar_ref(b, i, s)
        return None
    return _first(D, t)


def e_ib60_break(D):
    """v28 (레벨 · 첫 1시간 범위 IB60 돌파): 10:30 이후 5분봉 종가가 첫 60분 고가(저가)를 처음 넘으면(직전 봉은 안쪽) 그 방향. 손절 기준 = 반대쪽 끝."""
    b = D.b5
    x = b["m"] < 60
    if not x.any():
        return {}
    hi, lo = float(b["h"][x].max()), float(b["l"][x].min())

    def t(i, s):
        if b["m"][i] < 60:
            return None
        lvl = hi if s > 0 else lo
        if s * (b["c"][i] - lvl) > 0 and s * (b["c"][i - 1] - lvl) <= 0:
            return lo if s > 0 else hi
        return None
    return _first(D, t)


# ── v21: 장중 유가·금리·달러 (USO·TLT·UUP 1분봉, 직전 30분 변화 · 2분 여유로 완성된 봉만) ──
def _macro_chg(sym, d, T, win=30):
    od = _other_day(sym, d)
    if od is None:
        return None
    mm, o, c = od
    if mm[0] > 5:
        return None
    j1 = int(np.searchsorted(mm, T - 2)) - 1
    j0 = int(np.searchsorted(mm, T - 2 - win)) - 1
    if j1 < 0 or j0 < 0 or c[j0] <= 0:
        return None
    return float(c[j1] / c[j0] - 1)


def _tbar(D, i):
    b = D.b5
    tfm = int(b["m"][1] - b["m"][0]) if len(b["m"]) > 1 else TF
    return int(b["m"][i]) + tfm


def _macro_sig(D, i):
    """(oil, rate, dxy) 각각 SOXL 에 대한 방향 신호 +1/-1/0. 유가↑=숏, TLT↑(금리↓)=롱, 달러↑=숏"""
    T = _tbar(D, i)
    u, t, d = _macro_chg("USO", D.d, T), _macro_chg("TLT", D.d, T), _macro_chg("UUP", D.d, T)
    oil = 0 if u is None else (-1 if u > 0.004 else (1 if u < -0.004 else 0))
    rate = 0 if t is None else (1 if t > 0.003 else (-1 if t < -0.003 else 0))
    dxy = 0 if d is None else (-1 if d > 0.0015 else (1 if d < -0.0015 else 0))
    return oil, rate, dxy, u, t, d


def _macro_gate(base, kind):
    """기존 진입(base)의 신호 봉 시각에 거시 방향이 그 방향을 허용할 때만. kind: OIL·RATE·DXY·VOTE(2표 이상)·QUIET(급변 직후 아님)"""
    def f(D):
        out = {}
        for s, (i, ref) in base(D).items():
            oil, rate, dxy, u, t, d = _macro_sig(D, i)
            if kind == "OIL":
                ok = oil == s
            elif kind == "RATE":
                ok = rate == s
            elif kind == "DXY":
                ok = dxy == s
            elif kind == "VOTE":
                ok = (oil + rate + dxy) * s >= 2
            else:   # QUIET: 직전 30분 USO ±1.5% 또는 TLT ±0.7% 급변이면 진입 금지
                ok = not ((u is not None and abs(u) >= 0.015) or (t is not None and abs(t) >= 0.007))
            if ok:
                out[s] = (i, ref)
        return out
    return f


def _mk_macro_entry(kind):
    """거시 급변 자체를 진입으로: OIL 30분 ±1% (오르면 숏) · RATE TLT 30분 ±0.5% (오르면 롱) · DXY UUP ±0.3% (오르면 숏) · VOTE 3개 중 3개 일치"""
    def f(D):
        def t(i, s):
            oil, rate, dxy, u, tl, d = _macro_sig(D, i)
            if kind == "OIL":
                ok = u is not None and -s * u >= 0.01
            elif kind == "RATE":
                ok = tl is not None and s * tl >= 0.005
            elif kind == "DXY":
                ok = d is not None and -s * d >= 0.003
            else:
                ok = (oil + rate + dxy) * s >= 3
            return _bar_ref(D.b5, i, s) if ok else None
        return _first(D, t)
    return f

# 버전별 새 진입 (성적표 표시용)
NEW_BY_VERSION = {
    "v28": ("AVGO_LAG", "BOP_CROSS", "ELDER_IMPULSE", "STARC_REENTRY", "IB60_BREAK"),
    "v27": ("MU_LAG", "FISHER_CROSS", "CHOP_TREND", "ADL_CROSS", "TWEEZER"),
    "v26": ("SOXX_LAG", "TSM_LAG", "SMA50_PB", "ROC12_ZERO", "VOL_BREAK"),
    "v25": ("SEMI_BREADTH", "FIRST30_LAST", "FIB618_PB", "MORNING_STAR", "HA_NOWICK"),
    "v24": ("SMA_STACK_PB", "RSI50_CROSS", "ALLIGATOR_WAKE", "VOL_CLIMAX_REV"),
    "v23": ("RVI_CROSS", "EOM_CROSS", "LINREG_FLIP", "KEY_REVERSAL", "DONCHIAN_MID_PB"),
    "v22": ("ENVELOPE_REENTRY", "CMO_REV", "ELDER_RAY", "CHAIKIN_CROSS", "FRACTAL_BREAK"),
    "v21": ("OIL_SHOCK", "RATE_SHOCK", "DXY_SHOCK", "MACRO_VOTE3", "PB2_OIL", "PB2_RATE", "PB2_DXY", "PB2_VOTE", "PB2_QUIET", "WEDGE_OIL", "WEDGE_RATE", "WEDGE_DXY", "WEDGE_VOTE"),
    "v20": ("DEMA_CROSS", "TSI_CROSS", "VORTEX_CROSS", "HARAMI_BREAK"),
    "v19": ("KAMA_TURN", "UO_REV", "RANGE_CONTRACT_BREAK", "VPT_CROSS"),
    "v18": ("AO_CROSS", "TRIX_CROSS", "AROON_CROSS", "VWMA_CROSS", "THREE_SOLDIERS"),
    "v17": ("EMA_RIBBON_FLIP", "STOCHRSI_CROSS", "BB20_WALK", "VOL_DRYUP_BREAK", "ENGULF_AFTER_DROP"),
    "v16": ("ICHI_TK", "MACD_HIST_FLIP", "CMF_CROSS", "NVDA_NEWHIGH", "PDMID_REJECT"),
    "v15": ("ADX_DI_CROSS", "HMA_TURN", "FORCE_PB", "WILLR_REV", "ATR_EXPAND"),
    "v14": ("NVDA_LAG", "QQQ_DIV", "LEV_REBAL_LATE", "OBV_ACCUM", "PSAR_FLIP", "PIVOT_FADE", "BB20_REENTRY"),
    "v13": ("OPEN_BREAK_FAIL", "PDC_RECLAIM_FAIL", "STOCH_CROSS", "CCI_REV", "EMA_STRETCH_FADE", "SUPERTREND_FLIP", "MFI_REV"),
    "v6": ("H2_L2", "CAPIT_FADE", "FVG_RETRACE", "SQUEEZE", "RED_TO_GREEN"),
    "v12": ("CONNORS_RSI2", "NR4_BREAK", "KELTNER_BREAK", "DONCHIAN20"),
    "v11": ("TURTLE_SOUP", "PIN_BAR", "SPRING", "OUTSIDE_REV"),
    "v10": ("ACD", "WEDGE_3PUSH", "MSB", "ABCD", "GAP_FADE"),
    "v9": ("LVL_BREAK_RETEST", "LIQ_SWEEP", "BULL_FLAG", "DOUBLE_BOT", "EMA9_20_CROSS", "RSI_DIV"),
    "v8": ("AVBF_PDH15", "AVBF_PDL15", "AVBF_WK15", "AVBF_PDH2", "AVBF_WK2", "AVBR_PDH15", "AVBR_WK15"),
    "v7": ("VWBF1", "VWBF15", "VWBF2", "VWBF25", "VWBR15", "VWBR2", "BB200_FADE", "BB200_WALK", "CONFL_FADE"),
}

ENTRIES = {
    "PB2": lambda D: e_pb2(D, 150, False),
    "PB2_ALLDAY": lambda D: e_pb2(D, 330, False),
    "D001": lambda D: e_pb2(D, 150, True),
    "EMA_PB": e_ema_pb,
    "ORB30": e_orb30,
    "HOD": e_hod,
    "VWAP_RECLAIM": e_vwap_reclaim,
    "NOISE": e_noise,
    "MOM60": e_mom60,
    "GAPGO": e_gapgo,
    "VWAP2SD_FADE": e_vwap2sd_fade,
    "RSI_PB": e_rsi_pb,
    "DRIVE_PB": e_drive_pb,
    # v2
    "PDH_RETEST": e_pdh_retest,
    "OR15_FAIL": e_or15_fail,
    "VOLSPIKE": e_volspike,
    "VWAP1SD_PB": e_vwap1sd_pb,
    "FIRST_BAR": e_first_bar,
    "INSIDE_BREAK": e_inside_break,
    "OPEN_RECLAIM": e_open_reclaim,
    # 클라우드 v4
    "VOL_SURGE": e_vol_surge,
    "OR15_FAIL2": e_or15_fail2,
    "FIRST5_DIR": e_first5_dir,
    # 클라우드 v6
    "H2_L2": e_h2_l2,
    "CAPIT_FADE": e_capitulation_fade,
    "FVG_RETRACE": e_fvg_retrace,
    "SQUEEZE": e_squeeze,
    "RED_TO_GREEN": e_red_to_green,
    # v7 사용자 차트(VWAP 밴드·BB200·합류)
    "VWBF1": _mk_vwb_fade(1.0),
    "VWBF15": _mk_vwb_fade(1.5),
    "VWBF2": _mk_vwb_fade(2.0),
    "VWBF25": _mk_vwb_fade(2.5),
    "VWBR15": _mk_vwb_retest(1.5),
    "VWBR2": _mk_vwb_retest(2.0),
    "BB200_FADE": e_bb200_fade,
    "BB200_WALK": e_bb200_walk,
    "CONFL_FADE": e_confl_fade,
    # v8 앵커 VWAP 밴드
    "AVBF_PDH15": _mk_avb("PDH", 1.5, "F"),
    "AVBF_PDL15": _mk_avb("PDL", 1.5, "F"),
    "AVBF_WK15": _mk_avb("WK", 1.5, "F"),
    "AVBF_PDH2": _mk_avb("PDH", 2.0, "F"),
    "AVBF_WK2": _mk_avb("WK", 2.0, "F"),
    "AVBR_PDH15": _mk_avb("PDH", 1.5, "R"),
    "AVBR_WK15": _mk_avb("WK", 1.5, "R"),
    # v9
    "LVL_BREAK_RETEST": e_lvl_break_retest,
    "LIQ_SWEEP": e_liq_sweep,
    "BULL_FLAG": e_bull_flag,
    "DOUBLE_BOT": e_double_bot,
    "EMA9_20_CROSS": e_ema9_20_cross,
    "RSI_DIV": e_rsi_div,
    # v10
    "ACD": e_acd,
    "WEDGE_3PUSH": e_wedge_3push,
    "MSB": e_msb,
    "ABCD": e_abcd,
    "GAP_FADE": e_gap_fade,
    # v11
    "TURTLE_SOUP": e_turtle_soup,
    "PIN_BAR": e_pin_bar,
    "SPRING": e_spring,
    "OUTSIDE_REV": e_outside_rev,
    # v12
    "CONNORS_RSI2": e_connors_rsi2,
    "NR4_BREAK": e_nr4_break,
    "KELTNER_BREAK": e_keltner_break,
    "DONCHIAN20": e_donchian20,
    # v13
    "OPEN_BREAK_FAIL": e_open_break_fail,
    "PDC_RECLAIM_FAIL": e_pdc_reclaim_fail,
    "STOCH_CROSS": e_stoch_cross,
    "CCI_REV": e_cci_rev,
    "EMA_STRETCH_FADE": e_ema_stretch_fade,
    "SUPERTREND_FLIP": e_supertrend_flip,
    "MFI_REV": e_mfi_rev,
    # v14
    "NVDA_LAG": _mk_lead("NVDA", 0.01, "LAG"),
    "QQQ_DIV": _mk_lead("QQQ", 0.004, "DIV"),
    "LEV_REBAL_LATE": e_lev_rebal_late,
    "OBV_ACCUM": e_obv_accum,
    "PSAR_FLIP": e_psar_flip,
    "PIVOT_FADE": e_pivot_fade,
    "BB20_REENTRY": e_bb20_reentry,
    # v15
    "ADX_DI_CROSS": e_adx_di_cross,
    "HMA_TURN": e_hma_turn,
    "FORCE_PB": e_force_pb,
    "WILLR_REV": e_willr_rev,
    "ATR_EXPAND": e_atr_expand,
    # v16
    "ICHI_TK": e_ichi_tk,
    "MACD_HIST_FLIP": e_macd_hist_flip,
    "CMF_CROSS": e_cmf_cross,
    "NVDA_NEWHIGH": e_nvda_newhigh,
    # v21 장중 유가·금리·달러
    "OIL_SHOCK": _mk_macro_entry("OIL"),
    "RATE_SHOCK": _mk_macro_entry("RATE"),
    "DXY_SHOCK": _mk_macro_entry("DXY"),
    "MACRO_VOTE3": _mk_macro_entry("VOTE"),
    "PB2_OIL": _macro_gate(lambda D: e_pb2(D, 150, False), "OIL"),
    "PB2_RATE": _macro_gate(lambda D: e_pb2(D, 150, False), "RATE"),
    "PB2_DXY": _macro_gate(lambda D: e_pb2(D, 150, False), "DXY"),
    "PB2_VOTE": _macro_gate(lambda D: e_pb2(D, 150, False), "VOTE"),
    "PB2_QUIET": _macro_gate(lambda D: e_pb2(D, 150, False), "QUIET"),
    "WEDGE_OIL": _macro_gate(e_wedge_3push, "OIL"),
    "WEDGE_RATE": _macro_gate(e_wedge_3push, "RATE"),
    "WEDGE_DXY": _macro_gate(e_wedge_3push, "DXY"),
    "WEDGE_VOTE": _macro_gate(e_wedge_3push, "VOTE"),
    "PDMID_REJECT": e_pdmid_reject,
    # v17
    "EMA_RIBBON_FLIP": e_ema_ribbon_flip,
    "STOCHRSI_CROSS": e_stochrsi_cross,
    "BB20_WALK": e_bb20_walk,
    "VOL_DRYUP_BREAK": e_vol_dryup_break,
    "ENGULF_AFTER_DROP": e_engulf_after_drop,
    # v18
    "AO_CROSS": e_ao_cross,
    "TRIX_CROSS": e_trix_cross,
    "AROON_CROSS": e_aroon_cross,
    "VWMA_CROSS": e_vwma_cross,
    "THREE_SOLDIERS": e_three_soldiers,
    # v19
    "KAMA_TURN": e_kama_turn,
    "UO_REV": e_uo_rev,
    "RANGE_CONTRACT_BREAK": e_range_contract_break,
    "VPT_CROSS": e_vpt_cross,
    # v20
    "DEMA_CROSS": e_dema_cross,
    "TSI_CROSS": e_tsi_cross,
    "VORTEX_CROSS": e_vortex_cross,
    "HARAMI_BREAK": e_harami_break,
    # v22
    "ENVELOPE_REENTRY": e_envelope_reentry,
    "CMO_REV": e_cmo_rev,
    "ELDER_RAY": e_elder_ray,
    "CHAIKIN_CROSS": e_chaikin_cross,
    "FRACTAL_BREAK": e_fractal_break,
    # v23
    "RVI_CROSS": e_rvi_cross,
    "EOM_CROSS": e_eom_cross,
    "LINREG_FLIP": e_linreg_flip,
    "KEY_REVERSAL": e_key_reversal,
    "DONCHIAN_MID_PB": e_donchian_mid_pb,
    # v24
    "SMA_STACK_PB": e_sma_stack_pb,
    "RSI50_CROSS": e_rsi50_cross,
    "ALLIGATOR_WAKE": e_alligator_wake,
    "VOL_CLIMAX_REV": e_vol_climax_rev,
    # v25
    "SEMI_BREADTH": e_semi_breadth,
    "FIRST30_LAST": e_first30_last,
    "FIB618_PB": e_fib618_pb,
    "MORNING_STAR": e_morning_star,
    "HA_NOWICK": e_ha_nowick,
    # v26
    "SOXX_LAG": _mk_lead("SOXX", 0.01, "LAG"),
    "TSM_LAG": _mk_lead("TSM", 0.01, "LAG"),
    "SMA50_PB": e_sma50_pb,
    "ROC12_ZERO": e_roc12_zero,
    "VOL_BREAK": e_vol_break,
    # v27
    "MU_LAG": _mk_lead("MU", 0.01, "LAG"),
    "FISHER_CROSS": e_fisher_cross,
    "CHOP_TREND": e_chop_trend,
    "ADL_CROSS": e_adl_cross,
    "TWEEZER": e_tweezer,
    # v28
    "AVGO_LAG": _mk_lead("AVGO", 0.01, "LAG"),
    "BOP_CROSS": e_bop_cross,
    "ELDER_IMPULSE": e_elder_impulse,
    "STARC_REENTRY": e_starc_reentry,
    "IB60_BREAK": e_ib60_break,
}







# ── 체결 ──────────────────────────────────────────────
EXECS = ("MKT", "LIM-0.1%", "LIM_VWAP")
STOPS = ("BAR", "BAR2", "BAR3", "FIX1.5", "FIX2.5", "ATR0.4")
EXITS = ("TP2_120", "TP3_120", "TP5_EOD", "EOD", "TRAIL_ATR", "TRAIL_VWAP", "HALF2_BE", "BE3", "T60",
         "PYR_EOD", "PYR_TRAIL", "T30", "T90")


def fill(D, i5, s, ex):
    """신호 5분봉 i5 가 끝난 다음 분부터 체결. 반환 (1분 위치, 체결가) 또는 None"""
    b = D.b5
    m0 = int(b["m"][i5]) + TF
    if m0 > LAST_ENTRY_M:
        return None
    j = int(np.searchsorted(D.m, m0))
    if j >= len(D.m):
        return None
    if ex == "MKT":
        return j, float(D.o[j])
    if ex == "LIM-0.1%":
        lim, valid = float(b["c"][i5]) * (1 - s * 0.001), 15
    else:
        lim, valid = float(b["vw"][i5]) * (1 + s * 0.0005), 30
    k = j
    while k < len(D.m) and D.m[k] < min(m0 + valid, LAST_ENTRY_M):
        if (s > 0 and D.l[k] <= lim) or (s < 0 and D.h[k] >= lim):
            return k, (min(float(D.o[k]), lim) if s > 0 else max(float(D.o[k]), lim))
        k += 1
    return None


def stop_sd(D, i5, s, e, ref, st):
    if st == "BAR":
        r = ref * (1 - s * 0.001)
        sd = s * (e - r) / e
    elif st in ("BAR2", "BAR3"):          # ② 와 같은 손절: 신호 봉 끝, 최소 1.5%, 최대 2.5%(BAR2)/3%(BAR3) 넘으면 패스
        sd = s * (e - ref) / e
        if sd <= 0 or sd > (0.025 if st == "BAR2" else 0.03):
            return None
        return max(sd, 0.015)
    elif st == "FIX1.5":
        sd = 0.015
    elif st == "FIX2.5":
        sd = 0.025
    else:
        sd = 0.4 * D.ctx["atr10p"]
    if not np.isfinite(sd) or sd <= 0 or sd > 0.04:
        return None
    return max(sd, 0.005)


def _first_idx(mask, start=0):
    w = np.flatnonzero(mask[start:])
    return int(w[0]) + start if len(w) else None


def sim(D, j, e, s, sd, i5):
    """체결 위치 j·가격 e·방향 s·손절폭 sd 에서 모든 청산 방식의 R 을 한 번에. 반환 {청산: (R, 청산 분)}"""
    end = int(np.searchsorted(D.m, EOD_M))         # 15:55 이전 마지막 봉까지
    if end <= j:
        return {}
    o, h, l, c, mm = D.o[j:end], D.h[j:end], D.l[j:end], D.c[j:end], D.m[j:end]
    vw = D.vw1[j:end]
    fav = s * ((h if s > 0 else l) / e - 1)
    adv = s * ((l if s > 0 else h) / e - 1)
    ro = s * (o / e - 1)
    cr = s * (c / e - 1)
    n = len(c)
    last = n - 1
    out = {}

    def stop_exit(k, lvl):
        return min(lvl, ro[k]) if k > 0 else lvl

    kS = _first_idx(adv <= -sd)

    def tp_time(tp, tmin):
        kE = last if tmin is None else min(last, max(0, int(np.searchsorted(mm, mm[0] + tmin)) - 1))
        kT = _first_idx(fav >= tp) if tp is not None else None
        if kS is not None and kS <= kE and (kT is None or kS <= kT):
            return stop_exit(kS, -sd), kS
        if kT is not None and kT <= kE:
            return tp, kT
        return cr[kE], kE

    for name, tp, tmin in (("TP2_120", 0.02, 120), ("TP3_120", 0.03, 120), ("TP5_EOD", 0.05, None),
                           ("EOD", None, None), ("T60", None, 60), ("T30", None, 30), ("T90", None, 90)):
        r, k = tp_time(tp, tmin)
        out[name] = (r, k)
    # 추적 손절 (5분 ATR 1.5 배, 종가 최고에서)
    atr = D.b5["atr"][i5]
    ktr = 1.5 * atr / e if np.isfinite(atr) else 2 * sd
    best = np.maximum.accumulate(cr)
    trail = np.concatenate([[-sd], np.maximum(-sd, best[:-1] - ktr)])
    kT = _first_idx(adv <= trail)
    out["TRAIL_ATR"] = (stop_exit(kT, trail[kT]), kT) if kT is not None else (cr[last], last)
    # VWAP 반대 마감 청산
    wrong = s * (c - vw) < 0
    wrong[0] = False
    kW = _first_idx(wrong)
    if kS is not None and (kW is None or kS <= kW):
        out["TRAIL_VWAP"] = (stop_exit(kS, -sd), kS)
    else:
        out["TRAIL_VWAP"] = (cr[kW], kW) if kW is not None else (cr[last], last)
    # 절반 +2% 익절, 나머지 본전 손절 · 마감
    kA = _first_idx(fav >= 0.02)
    if kS is not None and (kA is None or kS <= kA):
        out["HALF2_BE"] = (stop_exit(kS, -sd), kS)
    elif kA is None:
        out["HALF2_BE"] = (cr[last], last)
    else:
        kB = _first_idx(adv <= 0, kA + 1)
        rB = stop_exit(kB, 0.0) if kB is not None else cr[last]
        out["HALF2_BE"] = (0.5 * 0.02 + 0.5 * rB, kB if kB is not None else last)
    # +1.5% 뒤 본전 손절, 익절 3%, 마감
    k15 = _first_idx(fav >= 0.015)
    kT3 = _first_idx(fav >= 0.03)
    if kS is not None and (k15 is None or kS <= k15) and (kT3 is None or kS <= kT3):
        out["BE3"] = (stop_exit(kS, -sd), kS)
    elif k15 is None:
        out["BE3"] = (cr[last], last)
    else:
        kB = _first_idx(adv <= 0, k15 + 1)
        if kT3 is not None and (kB is None or kT3 <= kB):
            out["BE3"] = (0.03, kT3)
        else:
            out["BE3"] = (stop_exit(kB, 0.0), kB) if kB is not None else (cr[last], last)
    # 불타기: +1.5% 에서 같은 크기 추가, 이후 둘 다 손절 = 첫 진입가(본전) (PYR_EOD) / max(본전, 추적) (PYR_TRAIL)
    for name, use_trail in (("PYR_EOD", False), ("PYR_TRAIL", True)):
        if kS is not None and (k15 is None or kS <= k15):
            out[name] = (stop_exit(kS, -sd), kS, 1)
            continue
        if k15 is None:
            out[name] = (cr[last], last, 1)
            continue
        lvl = np.zeros(n)
        if use_trail:
            lvl = np.maximum(0.0, trail)
        kX = _first_idx(adv <= lvl, k15 + 1)
        r1 = stop_exit(kX, lvl[kX]) if kX is not None else cr[last]
        out[name] = (r1 + (r1 - 0.015), kX if kX is not None else last, 2)
    res = {}
    for k_, v in out.items():
        legs = v[2] if len(v) == 3 else 1
        R = (v[0] - legs * COST) / sd
        res[k_] = (float(R), int(mm[v[1]]) if v[1] is not None else int(mm[last]))
    return res

# ── v22 (2026-10-07 사용자 요청): 칼만 이동평균선 진입 4개 — engine/parts_kalman.py (눌림 KF_PB_S/F · 교차 KF_X_S/F) ──
from engine import parts_kalman as _PK  # noqa: E402
_PK.register(globals())

# ── v91 (2026-10-11 트랙 Q 사용자 근거): 개장 털기 뒤 방향 · 말아올린 아랫꼬리 롱 — engine/parts_qa.py ──
from engine import parts_qa as _PQ  # noqa: E402
_PQ.register(globals())
