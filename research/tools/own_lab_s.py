# -*- coding: utf-8 -*-
"""own_lab_s.py — 트랙 S (SOXX 기준 재시험) 실행 래퍼. 2026-10-13. 기존 도구·판정 파일은 한 줄도 고치지 않는다.

방식: 규칙 코드는 그대로 두고 '읽는 SOXL_1m.csv' 만 합성 파일로 바꿔 끼운다.
  합성 SOXX×3 = SOXX 1분봉의 직전 종가 대비 수익률을 ×3 해서 이어 붙인 가격(프리·애프터·밤사이 갭 포함, 복리, 하루 리셋 아님 → 장중 SOXL 과 같은 모양).
  거래량 = SOXX 거래량. 이러면 '문턱 % 를 SOXX 기준(SOXL % ÷3)으로 적는다' 와 같은 말이다: SOXL 2% 문턱 = SOXX 0.667%, 매매 결과 = SOXX 수익 ×3 − 0.08%.
  (장중 합성 vs 실제 SOXL 괴리는 m067 에서 30분 평균 0.07%.)
사용:
  python3 research/tools/own_lab_s.py soxx research/tools/n_r1.py [인자…]   # 합성 SOXX×3 로 실행
  python3 research/tools/own_lab_s.py soxxv research/tools/n_r1.py [인자…]  # 가격=SOXX×3, 거래량=SOXL (VWAP 가중치 효과 분리용)
  python3 research/tools/own_lab_s.py soxl research/tools/n_r1.py [인자…]   # 같은 날짜까지의 실제 SOXL 로 실행(기준선)
  출력(stdout)은 research/s_out/<soxx|soxl>_<스크립트>.txt 에도 저장. 도구가 research/ 아래에 쓰는 파일(보고서·dd·jsonl)은 전부
  research/s_out/files/ 로 돌려 쓰기 때문에 기존 SOXL 보고서를 덮어쓰지 않는다.
합성 CSV 는 저장소 밖(임시 폴더, 환경변수 S_DATA_DIR 로 바꿈)에 만든다.
SOXX 가 SOXL 과 다른 곳(보고서에 적을 것): SOXX 프리마켓 분봉 수가 적음(SOXL 의 약 60%), 일부 분 비어 있음, 시작 2024-10-04.
"""
import builtins, io, os, runpy, sys, tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "toss_data" / "soxl_lab"
OUT = ROOT / "research" / "s_out"
DATA_DIR = Path(os.environ.get("S_DATA_DIR", tempfile.gettempdir()))
SYNTH = DATA_DIR / "SOXXx3_1m.csv"
SYNTH_V = DATA_DIR / "SOXXx3_soxlvol_1m.csv"      # 가격=SOXX×3, 거래량=SOXL (VWAP 가중치만 SOXL)


def make_synth(path=SYNTH, k=3.0, force=False, vol="soxx"):
    if Path(path).exists() and not force:
        return Path(path)
    df = pd.read_csv(SRC / "SOXX_1m.csv", encoding="utf-8-sig")
    df = df.sort_values("ts_utc").drop_duplicates("ts_utc").reset_index(drop=True)
    c = df["close"].to_numpy(float)
    pc = np.r_[c[0], c[:-1]]
    pc[0] = df["open"].iloc[0]
    r = {}
    for col in ("open", "high", "low", "close"):
        r[col] = k * (df[col].to_numpy(float) / pc - 1)
    # 합성 종가 사슬: P3_c[t] = P3_c[t-1] × (1 + k·(c_t/c_{t-1} − 1)); o/h/l 은 직전 합성 종가 기준 같은 비율.
    p3c = 30.0 * np.cumprod(1 + r["close"])
    prev = np.r_[30.0, p3c[:-1]]
    volume = df["volume"]
    if vol == "soxl":
        sl = pd.read_csv(SRC / "SOXL_1m.csv", encoding="utf-8-sig", usecols=["ts_utc", "volume"]).drop_duplicates("ts_utc").set_index("ts_utc")["volume"]
        volume = df["ts_utc"].map(sl).fillna(0.0)
    out = pd.DataFrame({"ts_utc": df["ts_utc"], "timestamp": df["timestamp"],
                        "open": prev * (1 + r["open"]), "high": prev * (1 + r["high"]),
                        "low": prev * (1 + r["low"]), "close": p3c, "volume": volume})
    out.to_csv(path, index=False, encoding="utf-8-sig")
    return Path(path)


def _install(mode):
    synth = {"soxx": lambda: str(make_synth()), "soxxv": lambda: str(make_synth(SYNTH_V, vol="soxl")), "soxl": lambda: None}[mode]()
    real_open, real_io_open = builtins.open, io.open
    files = OUT / "files"

    def fix(path, m):
        try:
            p = Path(path) if isinstance(path, (str, os.PathLike)) else None
        except Exception:
            p = None
        if p is None:
            return path
        s = str(p)
        if any(c in m for c in "wax+") and not set(m) <= set("rb t"):
            try:
                rp = p.resolve()
                rel = rp.relative_to(ROOT / "research")
                if rel.parts and rel.parts[0] != "s_out":
                    tgt = files / mode / rel
                    tgt.parent.mkdir(parents=True, exist_ok=True)
                    return str(tgt)
            except ValueError:
                pass
            return path
        if synth and s.endswith("SOXL_1m.csv"):
            return synth
        return path

    def op(file, mode_="r", *a, **kw):
        return real_open(fix(file, mode_ if isinstance(mode_, str) else "r"), mode_, *a, **kw)

    builtins.open = op
    io.open = op


def main():
    mode, script, *args = sys.argv[1:]
    assert mode in ("soxx", "soxl", "soxxv")
    OUT.mkdir(parents=True, exist_ok=True)
    _install(mode)
    sp = Path(script).resolve()
    sys.argv = [str(sp)] + args
    sys.path.insert(0, str(sp.parent))
    log = OUT / f"{mode}_{sp.stem}.txt"
    real_stdout = sys.stdout

    class Tee:
        def __init__(self, f): self.f = f
        def write(self, s): real_stdout.write(s); self.f.write(s)
        def flush(self): real_stdout.flush(); self.f.flush()
    with open(log, "w", encoding="utf-8") as f:
        sys.stdout = Tee(f)
        try:
            runpy.run_path(str(sp), run_name="__main__")
        finally:
            sys.stdout = real_stdout


if __name__ == "__main__":
    main()
