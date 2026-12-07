# -*- coding: utf-8 -*-
"""트랙 F 공용 보조 모듈 (판정 파일 아님). 후보 풀 = tests/e*.py 전부 + d001 + h012.
h012 는 오래된 파일이라 매매에 t_in·t_out 이 없다 → h012.run 이 부르는 H.track 의 청산 시각을 가로채 채워 넣는다
(매매 자체·R 은 그대로. 파일은 수정하지 않는다)."""
import hashlib
import pickle
from pathlib import Path

import harness as H
import lib_ta as T
import lib_wf as WF

RES = Path(__file__).resolve().parent


def pool_names():
    names = sorted(p.stem for p in (RES / "tests").glob("e[0-9]*.py"))
    return names + ["d001_pc_union_tp3", "h012_pc_union_tp2"]


pool = pool_names


def _h012_fixed(by, days):
    m = WF.load_module("h012_pc_union_tp2")
    txs = []
    orig = H.track

    def spy(*a, **k):
        r = orig(*a, **k)
        if r[0] == "closed":
            txs.append(r[3])
        return r
    H.track = spy
    try:
        tr = m.run(by, days)
    finally:
        H.track = orig
    assert len(tr) == len(txs), (len(tr), len(txs))
    for t, tx in zip(tr, txs):
        t["t_in"] = T.t_utc(t["date"], t["m"] + 5)
        t["t_out"] = tx
    return tr


def load_pool(verbose=False):
    names = [n for n in pool_names() if n != "h012_pc_union_tp2"]
    out = WF.load_candidates(names, verbose=verbose)
    by, days = WF.all_period_days()
    src = RES / "tests" / "h012_pc_union_tp2.py"
    key = hashlib.sha256(src.read_bytes() + str(days[-1]).encode() + b"fix1").hexdigest()[:16]
    cp = WF.CACHE / f"h012fix_{key}.pkl"
    if cp.exists():
        out["h012_pc_union_tp2"] = pickle.loads(cp.read_bytes())
    else:
        tr = [t for t in _h012_fixed(by, days) if "R" in t and "date" in t]
        cp.write_bytes(pickle.dumps(tr))
        out["h012_pc_union_tp2"] = tr
    return out
