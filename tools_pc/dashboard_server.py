# -*- coding: utf-8 -*-
"""
dashboard_server.py — SOXL 트레이딩 대시보드 (내 PC 전용, 2026-10-12)

  python dashboard_server.py            → http://localhost:8766 (브라우저 자동으로 열림)  ※ 2026-10-13 8765 → 8766 으로 바꿈(8765 에 안 꺼지는 옛 서버가 남아서)
  python dashboard_server.py --lan      → 같은 와이파이의 휴대폰에서도 보기 (매매 기록 저장은 이 PC에서만)
  python dashboard_server.py --port 9000 --no-open

데이터
  - SOXL 가격·5분봉·신호·포지션·안전장치: soxl_monitor.py 가 쓰는 dash/dash_state.json (토스 연결은 모니터만 한다)
  - 오늘 신호 기록: monitor_log.csv
  - 시황(유가·금리·VIX·달러·환율 등): yfinance 무료 시세, 60초마다 (몇 분 늦을 수 있음)
  - 반도체 주요 종목 등락: semis.csv (지금 6종목 — AMD·인텔·마이크론·엔비디아·브로드컴·마벨, 비중은 SOXL 기초지수 안 비중, Direxion 보유 목록 기준 — 구성이 바뀌면 이 파일만 고치기), yfinance 60초
  - SOXL 과거 봉: yfinance 1분·5분(프리·애프터 포함)·일봉 → /api/history?tf=1m|5m|1d
  - 실시간 가격: soxl_monitor.py 가 1초마다 쓰는 dash/live.json (토스 현재가) → /api/live
  - 이벤트: events.csv / 계좌: account.csv
  - 매매 기록: dash/trades.json (이 PC 에만 저장) / 예측 기록: my_calls.csv + dash/calls.json
토스 API·.env 는 읽지 않는다.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = Path(__file__).resolve().parent
WEB = HERE / "dash_web"
DASH = HERE / "dash"
STATE = DASH / "dash_state.json"
TRADES = DASH / "trades.json"
CALLS = DASH / "calls.json"
SETTINGS = DASH / "settings.json"
LOCK = threading.Lock()

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:  # noqa: BLE001
    ET = timezone(timedelta(hours=-4))

MARKETS = [  # (화면 이름, yfinance 기호, 표시 방식)
    ("SOXX", "SOXX", "price"),
    ("나스닥 선물", "NQ=F", "price"),
    ("VIX", "^VIX", "price"),
    ("WTI 유가", "CL=F", "price"),
    ("미 10년물", "^TNX", "rate"),
    ("달러 지수", "DX-Y.NYB", "price"),
    ("원/달러", "KRW=X", "price"),
]
MARKET_CACHE = {"t": None, "rows": [], "err": None}
SEMIS_CACHE = {"t": None, "rows": [], "err": None, "asof": None}
HIST_CACHE = {"t": None, "bars": [], "err": None}   # SOXL 5분봉 · 최근 며칠 · 프리/정규/애프터 전부


def log(m):
    print(f"[대시보드 {datetime.now():%H:%M:%S}] {m}", flush=True)


def read_json(p, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def write_json(p, obj):
    p.parent.mkdir(exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def read_csv(p):
    if not p.exists():
        return []
    try:
        with open(p, newline="", encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    except Exception:  # noqa: BLE001
        return []


# ── 시황 (백그라운드) ─────────────────────────────────────────
def market_loop():
    yf = None
    try:
        import yfinance as yf  # noqa: F811
    except ImportError:
        log("yfinance 설치 중 (처음 한 번)…")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "yfinance"], check=False)
        try:
            import yfinance as yf  # noqa: F811
        except ImportError:
            MARKET_CACHE["err"] = "yfinance 를 설치하지 못해 시황을 못 받습니다"
            return
    while True:
        rows = []
        for name, sym, kind in MARKETS:
            try:
                fi = yf.Ticker(sym).fast_info
                last, prev = float(fi["last_price"]), float(fi["previous_close"])
                if kind == "rate":   # ^TNX 는 금리 ×10 이 아니라 % 그대로(최근 yfinance) — 값이 20 넘으면 /10
                    if last > 20:
                        last, prev = last / 10, prev / 10
                    rows.append(dict(name=name, px=f"{last:.3f}%", chg=f"{last - prev:+.3f}%p", up=last >= prev))
                else:
                    rows.append(dict(name=name, px=f"{last:,.2f}", chg=f"{(last / prev - 1) * 100:+.2f}%", up=last >= prev))
            except Exception:  # noqa: BLE001
                rows.append(dict(name=name, px="—", chg="", up=None))
        MARKET_CACHE.update(t=datetime.now(timezone.utc).isoformat(), rows=rows, err=None)
        time.sleep(60)


# ── 반도체 주요 종목 (백그라운드) ───────────────────────────────
def load_semis():
    out = []
    for r in read_csv(HERE / "semis.csv"):
        try:
            out.append((r["ticker"].strip(), (r.get("name") or r["ticker"]).strip(), float(r["weight"])))
        except (KeyError, ValueError):
            pass
    return out


def semis_loop():
    try:
        import yfinance as yf
    except ImportError:
        time.sleep(20)   # market_loop 가 설치하는 동안 기다림
        try:
            import yfinance as yf
        except ImportError:
            SEMIS_CACHE["err"] = "yfinance 가 없어 종목 등락을 못 받습니다"
            return
    while True:
        lst = load_semis()
        if not lst:
            SEMIS_CACHE.update(err="semis.csv 가 없거나 비어 있습니다")
            time.sleep(60)
            continue
        try:
            df = yf.download([t for t, _, _ in lst], period="5d", interval="1d", progress=False,
                             auto_adjust=False, group_by="column", threads=True)
            close = df["Close"]
            rows, asof = [], None
            for t, name, w in lst:
                try:
                    c = close[t].dropna()
                    last, prev = float(c.iloc[-1]), float(c.iloc[-2])
                    asof = max(asof or str(c.index[-1].date()), str(c.index[-1].date()))
                    rows.append(dict(t=t, name=name, w=w, px=round(last, 2), chg=round((last / prev - 1) * 100, 2)))
                except Exception:  # noqa: BLE001
                    rows.append(dict(t=t, name=name, w=w, px=None, chg=None))
            SEMIS_CACHE.update(t=datetime.now(timezone.utc).isoformat(), rows=rows, err=None, asof=asof)
        except Exception as e:  # noqa: BLE001
            SEMIS_CACHE.update(err=f"종목 등락을 불러오지 못함 ({type(e).__name__}) · 1분마다 다시 시도")
        time.sleep(60)


# ── SOXL 과거·장외 5분봉 (백그라운드) ──────────────────────────
HIST_TF = {"1m": dict(period="7d", interval="1m", every=60),     # 1분봉: 야후는 최근 7일까지만 (10/15: 5d → 7d)
           "5m": dict(period="1mo", interval="5m", every=60),    # 10/15: 5d → 1mo (운영자 '과거가 끊긴다')
           "1d": dict(period="10y", interval="1d", every=600),   # 10/21: 1y → 10y (일봉 EMA200 계산용)
           "1w": dict(period="max", interval="1wk", every=3600)}  # 10/21: 주봉 추가 (주봉 EMA200 = 200주 필요)
HIST_BY_TF = {k: {"t": None, "bars": [], "err": None} for k in HIST_TF}


def _hist_rows(df, daily):
    import calendar
    if hasattr(df.columns, "levels"):
        df.columns = df.columns.get_level_values(0)
    idx = df.index
    if idx.tz is None:
        idx = idx.tz_localize("America/New_York" if daily else "UTC")
    et, kst = idx.tz_convert("America/New_York"), idx.tz_convert("Asia/Seoul")
    out = []
    for i in range(len(df)):
        o, h, l, c, v = (df[k].iloc[i] for k in ("Open", "High", "Low", "Close", "Volume"))
        if any(x != x for x in (o, h, l, c)):
            continue
        if daily:   # 일봉: 그날(미국 날짜) 0시를 시간으로
            d = et[i].date()
            t, sess = calendar.timegm((d.year, d.month, d.day, 0, 0, 0)), "reg"
        else:       # 분봉: 한국 시각을 그대로 쓴 숫자(차트가 KST 로 보이게)
            m = et[i].hour * 60 + et[i].minute
            sess = "pre" if m < 570 else "post" if m >= 960 else "reg"
            t = calendar.timegm(kst[i].replace(tzinfo=None).timetuple())
        out.append([t, round(float(o), 4), round(float(h), 4), round(float(l), 4), round(float(c), 4),
                    float(v) if v == v else 0.0, sess, str(et[i].date())])
    return out


def hist_loop():
    """yfinance SOXL 1분·5분(최근 5거래일, 프리·애프터 포함)·일봉(1년). 오늘 정규장 5분봉은 화면에서 모니터(토스) 봉으로 덮어씀."""
    try:
        import yfinance as yf
    except ImportError:
        time.sleep(25)
        try:
            import yfinance as yf
        except ImportError:
            for c in HIST_BY_TF.values():
                c["err"] = "yfinance 가 없어 과거 봉을 못 받습니다"
            return
    last = {k: 0 for k in HIST_TF}
    while True:
        for tf, cfg in HIST_TF.items():
            if time.time() - last[tf] < cfg["every"]:
                continue
            last[tf] = time.time()
            try:
                df = yf.download("SOXL", period=cfg["period"], interval=cfg["interval"], prepost=tf not in ("1d", "1w"),
                                 progress=False, auto_adjust=False)
                HIST_BY_TF[tf].update(t=datetime.now(timezone.utc).isoformat(), bars=_hist_rows(df, tf in ("1d", "1w")), err=None)
            except Exception as e:  # noqa: BLE001
                HIST_BY_TF[tf].update(err=f"과거 봉을 불러오지 못함 ({type(e).__name__}) · 다시 시도 중")
        HIST_CACHE.update(HIST_BY_TF["5m"])
        time.sleep(5)


def api_live():
    """모니터가 1초마다 쓰는 토스 현재가 (dash/live.json)"""
    p = DASH / "live.json"
    d = read_json(p, None)
    if not d:
        return dict(ok=False)
    try:
        d["age_sec"] = round(time.time() - p.stat().st_mtime, 2)
    except OSError:
        d["age_sec"] = None
    d.pop("raw", None)
    d["ok"] = True
    return d


# ── 화면에 줄 데이터 ─────────────────────────────────────────
def api_state():
    st = read_json(STATE, None)
    if st is None:
        return dict(status="none", note="모니터(soxl_monitor.py)가 아직 상태 파일을 쓰지 않았습니다. 모니터를 켜 주세요.")
    try:
        st["age_sec"] = round(time.time() - STATE.stat().st_mtime, 1)
    except OSError:
        st["age_sec"] = None
    day = st.get("day")
    sigs = []
    for r in read_csv(HERE / "monitor_log.csv"):
        if r.get("date_et") == day:
            sigs.append(dict(kst=r.get("signal_kst"), side=r.get("side"), status=r.get("status"),
                             R=r.get("R_rule"), exit=r.get("exit_reason")))
    seen, uniq = set(), []
    for x in sigs:   # 모니터를 다시 켜서 같은 줄이 두 번 생긴 경우 하나만
        k = (x["kst"], x["side"], x["status"])
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    st["signals"] = uniq
    return st


def api_events():
    today = datetime.now(ET).date()
    out = []
    for r in read_csv(HERE / "events.csv"):
        try:
            d = datetime.strptime(r.get("date_et", ""), "%Y-%m-%d").date()
        except ValueError:
            continue
        if today - timedelta(days=0) <= d <= today + timedelta(days=21):
            out.append(dict(date=str(d), today=d == today, time=r.get("time_et", ""), timing=r.get("timing", ""),
                            event=r.get("event", ""), status=r.get("status", "")))
    return dict(events=out[:12])


def api_account():
    rows = read_csv(HERE / "account.csv")
    eqs = []
    for r in rows:
        try:
            eqs.append((r["date"], float(r["equity_krw"])))
        except (KeyError, ValueError):
            pass
    st = read_json(SETTINGS, {})
    return dict(history=eqs, last=eqs[-1][1] if eqs else None, peak=max((e for _, e in eqs), default=None),
                goal=st.get("goal", 100_000_000), start=st.get("start_equity"))


def api_calls():
    out = list(read_json(CALLS, []))
    for r in read_csv(HERE / "my_calls.csv"):
        if not (r.get("date_kst") or "").startswith("20"):
            continue
        out.append(dict(kst=f"{r.get('date_kst')} {r.get('time_kst')}", call=r.get("my_call", ""),
                        price=r.get("price_soxl_usd") or r.get("price_krw"), usd=r.get("price_soxl_usd", ""),
                        note=r.get("note", ""), result=r.get("result", "")))
    out.sort(key=lambda x: x.get("kst", ""), reverse=True)
    return dict(calls=out)


def api_rulelog():
    """monitor_log.csv 의 규칙 진입(②·아룬) — 날짜가 지나도 차트에 롱·숏 진입/청산을 남기는 용도 (2026-10-14)"""
    from datetime import date as _d, timedelta as _td
    def num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    out = {}
    for r in read_csv(HERE / "monitor_log.csv"):
        if r.get("status") not in ("신호", "지난 신호(켜기 전)"):
            continue
        sd, sk, side = r.get("date_et") or "", r.get("signal_kst") or "", r.get("side") or ""
        try:
            hh = int(sk.split(":")[0])
            dk = _d.fromisoformat(sd) + _td(days=1 if hh < 12 else 0)   # 한국 자정 넘으면 다음 날
        except Exception:  # noqa: BLE001
            continue
        sgn = 1 if "롱" in side else -1 if "숏" in side else 0
        if not sgn:
            continue
        row = dict(date_et=sd, kst=f"{dk.isoformat()} {sk}", hm=sk, rule="아룬" if side.startswith("아룬") else "②", side=sgn,
                   late=r.get("status") != "신호", entry=num(r.get("entry_rule")) or num(r.get("entry_est")),
                   stop=num(r.get("stop_est")), target=num(r.get("target_est")), stop_pct=num(r.get("stop_pct")),
                   exit_kst=r.get("exit_kst") or "", exit_why=r.get("exit_reason") or "", R=num(r.get("R_rule")))
        key = (sd, sk, sgn)
        if key not in out or (row["exit_kst"] and not out[key]["exit_kst"]):   # 같은 신호가 여러 줄이면 청산 결과 있는 줄
            out[key] = row
    return dict(trades=sorted(out.values(), key=lambda x: x["kst"]))


CALL_COLS = ["date_kst", "time_kst", "price_soxl_usd", "price_krw", "my_call", "monitor_signal", "note", "result"]


def _calls_lines():
    p = HERE / "my_calls.csv"
    if not p.exists():
        return p, []
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return p, fh.read().splitlines(keepends=True)


def last_open_call():
    """가장 최근 내 롱·숏 중 그 뒤에 '청산' 이 없는 것."""
    rows = [r for r in read_csv(HERE / "my_calls.csv") if (r.get("date_kst") or "").startswith("20")]
    for r in reversed(rows):
        c = r.get("my_call") or ""
        if c.startswith("청산"):
            return None
        if c.startswith(("롱", "숏")):
            return r
    return None


def call_undo():
    """대시보드 버튼으로 넣은 마지막 한 줄만 지움(채팅으로 적은 기록은 안 지움)."""
    with LOCK:
        p, lines = _calls_lines()
        for i in range(len(lines) - 1, 0, -1):
            l = lines[i]
            if l.startswith("#") or not l.strip():
                continue
            if "(대시보드 버튼)" in l:
                gone = next(csv.reader([l]))
                del lines[i]
                tmp = p.with_suffix(".csv.tmp")
                with open(tmp, "w", encoding="utf-8-sig", newline="") as fh:
                    fh.write("".join(lines))
                os.replace(tmp, p)
                return dict(ok=True, undone=dict(time_kst=gone[1], my_call=gone[4], price=gone[2] or gone[3]))
            break
        raise ValueError("지울 버튼 기록이 없어요 (채팅으로 적은 기록은 여기서 못 지워요)")


def call_add(body):
    """대시보드 '내 판단' 버튼 → my_calls.csv 끝(채점 메모 줄 앞)에 한 줄 추가. 기존 줄은 건드리지 않음."""
    now = datetime.now(timezone(timedelta(hours=9)))   # 한국 시각
    if body.get("action") == "undo":
        return call_undo()
    call = str(body.get("call") or "").strip()[:20]
    if not call:
        raise ValueError("판단(롱/숏) 없음")
    px = body.get("price")
    try:
        px = round(float(px), 2)
    except Exception:  # noqa: BLE001
        px = None
    usd = bool(body.get("usd", True))
    res = ""
    note_extra = ""
    if call.startswith("청산"):
        op = last_open_call()
        if not op:
            raise ValueError("청산할 내 롱·숏 기록이 없어요")
        try:
            ep = float(op.get("price_soxl_usd") or op.get("price_krw"))
        except Exception:  # noqa: BLE001
            ep = None
        if px and ep:
            side = 1 if op["my_call"].startswith("롱") else -1
            r = side * (px / ep - 1)
            res = f"결과: {r * 100:+.2f}% (1배, 비용 전) · 3배 {r * 300:+.2f}% · 비용 0.08% 뺀 1배 {(r - 0.0008) * 100:+.2f}%"
        note_extra = f"직전 내 {op['my_call']} {op['time_kst']} {op.get('price_soxl_usd') or op.get('price_krw')} 청산"
    if px and call.startswith(("롱", "숏")):
        up, dn = round(px * 1.01, 2), round(px * 0.99, 2)
        end = (now + timedelta(minutes=120)).strftime("%H:%M")
        res = (f"채점: {up}(+1%) 먼저 = 적중 / {dn}(-1%) 먼저 = 실패 ({end} 까지)" if call.startswith("롱")
               else f"채점: {dn}(-1%) 먼저 = 적중 / {up}(+1%) 먼저 = 실패 ({end} 까지)")
    row = dict(date_kst=now.strftime("%Y-%m-%d"), time_kst=now.strftime("%H:%M"),
               price_soxl_usd=px if (px and usd) else "", price_krw=px if (px and not usd) else "",
               my_call=call, monitor_signal=str(body.get("monitor") or "(대시보드 버튼)")[:120],
               note=(note_extra or str(body.get("note") or "대시보드 버튼으로 기록 — 근거는 채팅에서 추가"))[:300], result=res)
    p = HERE / "my_calls.csv"
    with LOCK:
        lines = []
        if p.exists():
            with open(p, encoding="utf-8-sig", newline="") as fh:
                lines = fh.read().splitlines(keepends=True)
        if not lines:
            lines = [",".join(CALL_COLS) + "\r\n"]
        if lines and not lines[-1].endswith(("\n", "\r")):
            lines[-1] += "\r\n"
        import io
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\r\n").writerow([row[c] for c in CALL_COLS])
        idx = next((i for i, l in enumerate(lines) if l.startswith("#")), len(lines))
        lines.insert(idx, buf.getvalue())
        tmp = p.with_suffix(".csv.tmp")
        with open(tmp, "w", encoding="utf-8-sig", newline="") as fh:
            fh.write("".join(lines))
        os.replace(tmp, p)
    return dict(ok=True, row=row)


def journal_save(body):
    with LOCK:
        trades = read_json(TRADES, [])
        if body.get("action") == "delete":
            trades = [t for t in trades if t.get("id") != body.get("id")]
        elif body.get("action") == "settings":
            st = read_json(SETTINGS, {})
            for k in ("start_equity", "goal"):
                if k in body:
                    st[k] = body[k]
            write_json(SETTINGS, st)
            return dict(ok=True)
        else:
            t = dict(body.get("trade") or {})
            if not t.get("id"):
                t["id"] = uuid.uuid4().hex[:10]
            t["updated"] = datetime.now(timezone.utc).isoformat()
            trades = [x for x in trades if x.get("id") != t["id"]] + [t]
        trades.sort(key=lambda x: (x.get("date", ""), x.get("time_kst", "")))
        write_json(TRADES, trades)
    return dict(ok=True, trades=trades)


class OneServer(ThreadingHTTPServer):
    """윈도우에서는 기본 설정이 같은 포트에 서버 여러 개가 겹쳐 켜지게 둬서, 옛 서버가 계속 응답하는 일이 생김.
    → 포트를 혼자만 쓰게(겹쳐 켜지 않게) 함. 이미 켜져 있으면 '이미 켜져 있습니다'로 끝남."""
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        import socket
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class H(BaseHTTPRequestHandler):
    allow_write = True

    def log_message(self, *a):   # 접속 기록은 화면에 안 찍음
        pass

    def send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.client_address[0] in ("127.0.0.1", "::1")

    def do_GET(self):
        path = self.path.split("?")[0]
        pages = {"/": "dashboard.html", "/dashboard": "dashboard.html", "/journal": "journal.html"}
        if path in pages:
            f = WEB / pages[path]
            if not f.exists():
                return self.send(404, f"{f} 없음".encode("utf-8"), "text/plain; charset=utf-8")
            return self.send(200, f.read_bytes(), "text/html; charset=utf-8")
        if path.startswith("/lib/"):   # 차트 라이브러리 등 (dash_web/lib 안의 파일만)
            name = path[5:]
            f = WEB / "lib" / name
            if "/" in name or "\\" in name or ".." in name or not f.is_file():
                return self.send(404, {"error": "없는 파일"})
            ctype = ("application/javascript; charset=utf-8" if name.endswith(".js") else "font/woff2" if name.endswith(".woff2")
                     else "text/css; charset=utf-8" if name.endswith(".css") else "text/plain; charset=utf-8")
            return self.send(200, f.read_bytes(), ctype)
        if path == "/api/state":
            return self.send(200, api_state())
        if path == "/api/market":
            return self.send(200, MARKET_CACHE)
        if path == "/api/history":
            q = self.path.split("?", 1)[1] if "?" in self.path else ""
            tf = dict(x.split("=", 1) for x in q.split("&") if "=" in x).get("tf", "5m")
            return self.send(200, HIST_BY_TF.get(tf, HIST_CACHE))
        if path == "/api/live":
            return self.send(200, api_live())
        if path == "/api/semis":
            return self.send(200, SEMIS_CACHE)
        if path == "/api/events":
            return self.send(200, api_events())
        if path == "/api/account":
            return self.send(200, api_account())
        if path == "/api/journal":
            return self.send(200, dict(trades=read_json(TRADES, []), can_write=self.local() or H.allow_write,
                                       settings=read_json(SETTINGS, {})))
        if path == "/api/calls":
            return self.send(200, api_calls())
        if path == "/api/rulelog":
            return self.send(200, api_rulelog())
        return self.send(404, {"error": "없는 주소"})

    def do_POST(self):
        if self.path.split("?")[0] == "/api/shutdown":   # '대시보드 끄기' 용 (이 PC 에서만)
            if not self.local():
                return self.send(403, {"error": "이 PC 에서만"})
            self.send(200, {"ok": True})
            log("끄기 요청 — 종료합니다.")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path.split("?")[0] == "/api/calls":   # 내 판단(상상 매매) 기록 — 이 PC 에서만
            if not self.local():
                return self.send(403, {"error": "이 PC 에서만"})
            try:
                n = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(min(n, 20_000)).decode("utf-8"))
                return self.send(200, call_add(body))
            except Exception as e:  # noqa: BLE001
                return self.send(400, {"error": str(e)})
        if self.path.split("?")[0] != "/api/journal":
            return self.send(404, {"error": "없는 주소"})
        if not (self.local() or H.allow_write):
            return self.send(403, {"error": "매매 기록 저장은 이 PC 에서만 할 수 있어요"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n > 200_000:
                return self.send(413, {"error": "너무 큼"})
            body = json.loads(self.rfile.read(n).decode("utf-8"))
            return self.send(200, journal_save(body))
        except Exception as e:  # noqa: BLE001
            return self.send(400, {"error": str(e)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--lan", action="store_true", help="같은 와이파이 기기에서도 보기(저장은 이 PC 에서만)")
    ap.add_argument("--no-open", action="store_true")
    ap.add_argument("--no-market", action="store_true", help="시황(yfinance) 받지 않음")
    ap.add_argument("--log", action="store_true", help="화면 대신 dash/server.log 에 기록 (숨김 실행용)")
    ap.add_argument("--hide", action="store_true", help="켜진 뒤 이 창을 숨김 (윈도우, '대시보드 켜기(숨김).bat' 용)")
    a = ap.parse_args()
    if a.hide and os.name == "nt":
        try:
            import ctypes
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 0)
        except Exception:  # noqa: BLE001
            pass
    if a.log:
        DASH.mkdir(exist_ok=True)
        f = open(DASH / "server.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = f
    DASH.mkdir(exist_ok=True)
    H.allow_write = False if a.lan else True
    if not a.no_market:
        threading.Thread(target=market_loop, daemon=True).start()
        threading.Thread(target=semis_loop, daemon=True).start()
        threading.Thread(target=hist_loop, daemon=True).start()
    host = "0.0.0.0" if a.lan else "127.0.0.1"
    url = f"http://localhost:{a.port}"
    try:
        srv = OneServer((host, a.port), H)
    except OSError:
        log(f"이미 켜져 있습니다({a.port}) — 브라우저만 엽니다.")
        if not a.no_open:
            webbrowser.open(url)
        return
    log(f"켜짐 → {url}   (끄려면 이 창에서 Ctrl+C)")
    if a.lan:
        log("같은 와이파이의 휴대폰: http://<이 PC 의 IP>:%d  (ipconfig 의 IPv4 주소)" % a.port)
    if not STATE.exists():
        log("아직 모니터 상태 파일이 없습니다 — soxl_monitor.py 를 켜면 실시간으로 바뀝니다.")
    if not a.no_open:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        log("껐습니다.")


if __name__ == "__main__":
    main()
