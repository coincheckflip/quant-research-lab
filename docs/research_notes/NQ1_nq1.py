"""NQ1 — 나스닥 손매매 후보 C1~C6 (작업서 claude/NQ1_작업서_나스닥손매매_20261105.md 그대로)
사용: python3 nq1.py count   → 신호 수만
      python3 nq1.py run     → 손익까지
"""
import sys, numpy as np, pandas as pd

COST_Q = 0.10   # QQQUSDT 왕복 %
COST_T = 0.04   # TQQQUSDT 같은 노출 %
FUND_LONG = 0.03

def day_arrays(df):
    out = {}
    for d, g in df.groupby('date', sort=True):
        t = g.tmin.values
        pm = g[(t >= 240) & (t < 570)]
        r = g[(t >= 570) & (t < 960)]
        if len(r) < 200:  # 반쪽 날도 210개라 남음
            continue
        out[d] = dict(t=r.tmin.values, o=r.open.values, h=r.high.values, l=r.low.values,
                      c=r.close.values, v=r.volume.values.astype(float),
                      pmh=pm.high.max() if len(pm) >= 5 else np.nan,
                      pml=pm.low.min() if len(pm) >= 5 else np.nan, npm=len(pm))
    return out

def vwap(a):
    tp = (a['h'] + a['l'] + a['c']) / 3
    cv = np.cumsum(a['v']); cv[cv == 0] = np.nan
    return np.cumsum(tp * a['v']) / cv

def idx_at(t, m):
    w = np.where(t >= m)[0]
    return w[0] if len(w) else None

# ---------- 신호: (신호 봉 index, 방향, 손절가 함수 또는 값, 익절 지정) ----------
# 손절 최소 거리는 진입가(다음 봉 시가)를 알아야 하므로 (kind, level) 로 넘김

def sig_C1(a, prev_close):
    t, h, l, c = a['t'], a['h'], a['l'], a['c']
    m = (t >= 570) & (t < 600)
    if m.sum() < 20: return None
    orh, orl = h[m].max(), l[m].min(); mid = (orh + orl) / 2
    for i in np.where((t >= 600) & (t < 720))[0]:
        if c[i] > orh: return (i, 1, ('fix', mid), None)
        if c[i] < orl: return (i, -1, ('fix', mid), None)
    return None

def sig_C2(a, prev_close):
    t, h, l, c = a['t'], a['h'], a['l'], a['c']; vw = vwap(a)
    below = c < vw; above = c > vw
    for i in np.where((t >= 630) & (t < 840))[0]:
        if i < 30: continue
        if above[i] and below[i-30:i].all():
            j = i - 1
            while j >= 0 and below[j]: j -= 1
            return (i, 1, ('min', l[j+1:i+1].min(), 0.25), None)
        if below[i] and above[i-30:i].all():
            j = i - 1
            while j >= 0 and above[j]: j -= 1
            return (i, -1, ('min', h[j+1:i+1].max(), 0.25), None)
    return None

def sig_C3(a, prev_close):
    t, o, h, l, c = a['t'], a['o'], a['h'], a['l'], a['c']; vw = vwap(a)
    m = (t >= 600) & (t < 630); k = np.where(t == 629)[0]
    if m.sum() < 25 or not len(k): return None
    k = k[0]; op = o[0]
    if (c[m] > vw[m]).all() and c[k] >= op * 1.003: d = 1
    elif (c[m] < vw[m]).all() and c[k] <= op * 0.997: d = -1
    else: return None
    win = np.where((t >= 630) & (t < 840))[0]
    touch = None
    for i in win:
        if (d == 1 and l[i] <= vw[i]) or (d == -1 and h[i] >= vw[i]):
            touch = i; break
    if touch is None: return None
    for j in win[win >= touch]:
        if (d == 1 and c[j] > vw[j]):
            return (j, 1, ('min', l[touch:j+1].min() * 0.999, 0.25), None)
        if (d == -1 and c[j] < vw[j]):
            return (j, -1, ('min', h[touch:j+1].max() * 1.001, 0.25), None)
    return None

def sig_C4(a, prev_close):
    t, h, l, c = a['t'], a['h'], a['l'], a['c']
    pmh, pml = a['pmh'], a['pml']
    if np.isnan(pmh): return None
    cands = []
    win = np.where((t >= 570) & (t < 690))[0]
    # 숏: PMH 쓸기
    ks = [i for i in win if h[i] > pmh]
    if ks:
        k = ks[0]
        for j in np.where((t >= t[k]) & (t <= t[k] + 30))[0]:
            if c[j] < pmh:
                cands.append((j, -1, ('min', h[k:j+1].max() * 1.0005, 0.25), None)); break
    ks = [i for i in win if l[i] < pml]
    if ks:
        k = ks[0]
        for j in np.where((t >= t[k]) & (t <= t[k] + 30))[0]:
            if c[j] > pml:
                cands.append((j, 1, ('min', l[k:j+1].min() * 0.9995, 0.25), None)); break
    if not cands: return None
    return min(cands, key=lambda x: x[0])

def sig_C5(a, prev_close):
    if prev_close is None: return None
    t, o = a['t'], a['o']
    if t[0] != 570 or len(t) < 2 or t[1] != 571: return None
    gap = o[0] / prev_close - 1
    if not (0.003 <= abs(gap) <= 0.015): return None
    d = -1 if gap > 0 else 1
    return (0, d, ('gap', prev_close), ('fixed', prev_close))   # 신호 봉 = 09:30, 진입 09:31 시가

def sig_C6(a, prev_close):
    t, o, h, l, c = a['t'], a['o'], a['h'], a['l'], a['c']
    m = (t >= 570) & (t < 630); k = np.where(t == 629)[0]
    if m.sum() < 50 or not len(k): return None
    k = k[0]; H, L = h[m].max(), l[m].min(); ret = c[k] / o[0] - 1; mid = (H + L) / 2
    if ret >= 0.005 and c[k] >= L + 0.75 * (H - L): return (k, 1, ('fix', mid), None)
    if ret <= -0.005 and c[k] <= H - 0.75 * (H - L): return (k, -1, ('fix', mid), None)
    return None

SIGS = dict(C1=(sig_C1, 'X1'), C2=(sig_C2, 'X2'), C3=(sig_C3, 'X1'), C4=(sig_C4, 'X2'),
            C5=(sig_C5, 'GAP'), C6=(sig_C6, 'X1'))

def funding_min(d):
    ts = pd.Timestamp(d.isoformat() + ' 16:00', tz='UTC').tz_convert('America/New_York')
    return ts.hour * 60 + ts.minute

def simulate(a, sig, mode, d):
    i, dr, sk, tk = sig
    t, o, h, l, c = a['t'], a['o'], a['h'], a['l'], a['c']
    e = i + 1
    if e >= len(t): return None
    ent = o[e]
    if sk[0] == 'fix': stop = sk[1]
    elif sk[0] == 'min':
        lvl, md = sk[1], sk[2] / 100
        stop = min(lvl, ent * (1 - md)) if dr == 1 else max(lvl, ent * (1 + md))
    elif sk[0] == 'gap':
        R = abs(ent - sk[1])
        if (dr == 1 and ent >= sk[1]) or (dr == -1 and ent <= sk[1]):
            return None   # 이미 메워짐
        stop = ent - R if dr == 1 else ent + R
    R = (ent - stop) * dr
    if mode == 'X2': tgt = ent + 2 * R * dr if R > 0 else None
    elif mode == 'GAP': tgt = tk[1]
    else: tgt = None
    last = np.where(t <= 954)[0]; last = last[-1] if len(last) else len(t) - 1
    if R <= 0:   # 진입가가 이미 손절 밖 → 곧바로 정리
        xi, xp, why = e, ent, 'S0'
    else:
        xi, xp, why = last, c[last], 'T'
        for k in range(e, last + 1):
            if dr == 1:
                if l[k] <= stop: xi, xp, why = k, (min(o[k], stop) if k > e else stop), 'S'; break
                if tgt is not None and h[k] >= tgt: xi, xp, why = k, tgt, 'P'; break
            else:
                if h[k] >= stop: xi, xp, why = k, (max(o[k], stop) if k > e else stop), 'S'; break
                if tgt is not None and l[k] <= tgt: xi, xp, why = k, tgt, 'P'; break
    g = dr * (xp / ent - 1) * 100
    fm = funding_min(d)
    fund = FUND_LONG if (dr == 1 and t[e] < fm <= t[xi]) else 0.0
    return dict(date=d, side=dr, t_sig=t[i], t_ent=t[e], t_exit=t[xi], ent=ent, stop=stop,
                Rpct=R / ent * 100, exit=xp, why=why, gross=g, fund=fund)

def run(sym, names, do_pnl):
    df = pd.read_pickle(f'data/{sym}.pkl')
    days = day_arrays(df)
    keys = sorted(days)
    rows = []
    for n in names:
        fn, mode0 = SIGS[n]
        modes = [mode0] if mode0 == 'GAP' else ['X1', 'X2']
        prev = None
        for d in keys:
            a = days[d]
            s = fn(a, prev)
            prev = a['c'][-1]
            if s is None: continue
            if not do_pnl:
                rows.append(dict(cand=n, date=d, side=s[1], mode='-', main=True)); continue
            for m in modes:
                r = simulate(a, s, m, d)
                if r is None: continue
                r.update(cand=n, mode=m, main=(m == mode0)); rows.append(r)
    return pd.DataFrame(rows)

def period(d):
    d = pd.Timestamp(d)
    if d < pd.Timestamp('2022-01-01'): return 'P1'
    if d < pd.Timestamp('2024-10-01'): return 'P2'
    return 'P3'

if __name__ == '__main__':
    what = sys.argv[1]
    names = list(SIGS)
    for sym in ['QQQx', 'SPY', 'IWM']:
        r = run(sym, names, what == 'run')
        r['sym'] = sym
        r.to_pickle(f'out_{what}_{sym}.pkl')
        print(sym, len(r))
