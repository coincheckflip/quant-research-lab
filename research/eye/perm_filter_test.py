# -*- coding: utf-8 -*-
"""
research/eye/perm_filter_test.py — '필터를 얹으니 좋아졌다' 가 우연인지 순열 검정 (2026-10-15)
  python research/eye/perm_filter_test.py <기준 가설 이름> <부품> <문턱>      예) y022_f12d_pb_window_plain s_bad_wick 0.10
  1) 기준 가설의 매매를 이기고 진 것으로 나눠, 부품 23종 각각의 승패 평균 차이 t 의 최대값이 무작위로 섞은 결과보다 큰가 (여러 부품 중 최고를 고른 효과 보정)
  2) 필터(부품 ≤ 문턱)를 통과한 부분집합의 평균 R 이 같은 크기 무작위 부분집합보다 얼마나 드문가
"""
import importlib, math, random, statistics as st, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests")); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import eye_lib as E  # noqa: E402

KEYS = ['s_open_move', 's_vwap_dist', 's_vwap_run', 's_color_6', 'body_avg6', 's_body', 's_rej_wick', 's_bad_wick', 'vol6', 'vol_day', 's_aroon',
        's_kal_slope', 's_ema_gap', 's_room', 's_wall', 'retrace', 'rsi14', 'atr14', 'box12', 'pos_in_range', 'from_low', 'from_high', 't_min']


def tdiff(vals, R):
    W = [v for v, r in zip(vals, R) if r > 0 and v == v]
    L = [v for v, r in zip(vals, R) if r <= 0 and v == v]
    if len(W) < 5 or len(L) < 5:
        return 0
    sp = math.sqrt(st.pvariance(W) / len(W) + st.pvariance(L) / len(L))
    return (st.mean(W) - st.mean(L)) / sp if sp > 0 else 0


def main():
    name, key, thr = sys.argv[1], sys.argv[2], float(sys.argv[3])
    m = importlib.import_module(name)
    by_day, days = H.data("full")
    days_all = H.all_days("SOXL")[1]
    tr, *_ = m.run(by_day, days, days_all)
    F = []
    for t in tr:
        ctx = E.DayCtx(by_day, days_all, t["date"])
        F.append(E.feats(ctx, t["m"] // 5, t["side"]))
    R = [t["R"] for t in tr]
    cols = {k: [f.get(k, float("nan")) for f in F] for k in KEYS}
    obs = {k: tdiff(cols[k], R) for k in KEYS}
    top = sorted(((abs(v), k) for k, v in obs.items()), reverse=True)[:3]
    random.seed(1)
    mx = []
    for _ in range(2000):
        Rs = R[:]; random.shuffle(Rs)
        mx.append(max(abs(tdiff(cols[k], Rs)) for k in KEYS))
    obs_max = top[0][0]
    print(f"{name} {len(tr)}회 · 부품 {len(KEYS)}종 승패 t 상위: " + ", ".join(f"{k} {v:.2f}" for v, k in top))
    print(f"  무작위 섞기 최대|t| 중앙 {sorted(mx)[1000]:.2f} · 95% {sorted(mx)[1900]:.2f} · 관측 최대 {obs_max:.2f} 이상인 비율 {100 * sum(x >= obs_max for x in mx) / len(mx):.0f}% (큰 비율 = 우연으로 충분히 나옴)")
    sub = [r for r, f in zip(R, F) if f.get(key, float('nan')) <= thr]
    N, cnt = 5000, 0
    for _ in range(N):
        if st.mean(random.sample(R, len(sub))) >= st.mean(sub):
            cnt += 1
    print(f"  {key} ≤ {thr}: {len(sub)}회 평균 R {st.mean(sub):+.3f} (전체 {st.mean(R):+.3f}) · 같은 크기 무작위 부분집합이 이보다 높을 확률 {100 * cnt / N:.1f}%")


if __name__ == "__main__":
    main()
