#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
soxl_monitor.py — ② VWAP 눌림 반등 실시간 모니터 (윈도우·맥 공용)
=================================================================

soxl_lab.py 백테스트의 ② 규칙을 그대로 실시간으로 확인해서, 신호가 나오면 알림을 띄운다.

  · ET 10:00~12:00 (한국 서머타임 23:00~01:00, 11월 2일부터 00:00~02:00) 에 5분봉이 끝날 때마다 확인
  · 롱: 시가 대비 +2% 이상 · 직전 5분봉 3개가 VWAP 위에서 마감 · 이번 봉이 VWAP 0.3% 안까지 내려왔다가
        VWAP 위에서 양봉으로 마감  (숏은 전부 반대)
  · VWAP 은 정규장 09:30 ET 부터 계산 (백테스트와 같은 기준 — 토스 차트 VWAP 과 다를 수 있음)
  · 손절 = 눌림 봉 저점(숏은 고점), 1.5% 보다 가까우면 1.5%, 2.5% 보다 멀면 그 신호는 패스
  · 익절 +3% · 2시간 지나면 청산 · 하루 1회 · 방향별 첫 신호만 (백테스트와 같음)
  · 숏 신호는 SOXS 매수 가격으로 환산해서 보여준다

실행 (토스 Open API 허용 IP 로 등록된 PC/맥, .env 에 TOSS_CLIENT_ID / TOSS_CLIENT_SECRET)
  윈도우:  run_monitor_windows.bat 더블클릭   또는   python soxl_monitor.py
  맥:      run_monitor_mac.command 더블클릭   또는   python3 soxl_monitor.py

  옵션
    --risk-usd 30      한 번 손절될 때 잃을 금액(1R, 달러). 기본 30
    --fx 1400          가격이 원화로 올 때 1R 을 원화로 바꾸는 환율
    --replay           실시간 대신, 받아둔 토스 1분봉(toss_data/soxl_lab/SOXL_1m.csv)으로 지난날들을 다시 돌려
                       신호·결과를 보여준다 (규칙 확인용, API 호출 없음)
    --quiet            소리·팝업 없이 화면에만
    --cost 0.15        왕복 비용 % (기본 0.15 = 수수료 0.05%×2 + 손절 체결 밀림 0.05%). 백테스트는 0.3 으로 가정했었다

  주의: 토스 토큰은 계정당 하나만 유효하다. 윈도우와 맥에서 동시에 돌리거나, 수집기와 동시에 돌리지 말 것.
"""
import argparse
import base64
import csv
import json
import math
import os
import platform
import subprocess
import sys
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    import requests
except ImportError:
    sys.exit(f'requests 가 필요합니다:  "{sys.executable}" -m pip install requests')

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
    KST = ZoneInfo("Asia/Seoul")
except Exception:
    sys.exit(f'시간대 정보가 없습니다. 윈도우라면:  "{sys.executable}" -m pip install tzdata')

HERE = Path(__file__).resolve().parent
UTC = timezone.utc
OPEN_M, CLOSE_M = 570, 960
RULE = dict(t0=30, t1=150, move=0.02, touch=0.003, n_above=3, tp=0.03, smin=0.015, smax=0.025, hold=120, cost=0.0015)
BASE_SLEEP = 0.28
TS_KEYS = ("timestamp", "dateTime", "datetime", "time", "date")
IS_WIN = platform.system() == "Windows"
IS_MAC = platform.system() == "Darwin"
if IS_WIN:
    os.system("")          # 윈도우 콘솔 색상(ANSI) 켜기

C_RESET, C_BOLD, C_RED, C_BLUE, C_YEL, C_GRN, C_DIM = ("\033[0m", "\033[1m", "\033[91m", "\033[94m", "\033[93m",
                                                        "\033[92m", "\033[2m")


def log(m, color=""):
    print(f"{color}[{datetime.now(KST):%H:%M:%S}] {m}{C_RESET if color else ''}", flush=True)


def hhmm(mins):
    return f"{int(mins) // 60:02d}:{int(mins) % 60:02d}"


# ─────────────────────────────────────────────────────────────
# .env · 토스 API (수집기와 같은 방식, 같은 토큰 캐시 파일)
# ─────────────────────────────────────────────────────────────
def load_env():
    for folder in dict.fromkeys([HERE, Path.cwd()]):
        for p in [folder / ".env"] + sorted(folder.glob("*.env")):
            if not p.exists():
                continue
            raw = p.read_bytes()
            for enc in ("utf-8-sig", "utf-16", "utf-16-le", "cp949", "utf-8"):
                try:
                    txt = raw.decode(enc)
                except Exception:
                    continue
                if "TOSS_CLIENT_ID" not in txt:
                    continue
                for line in txt.splitlines():
                    line = line.strip().lstrip("\ufeff")
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        os.environ[k.strip()] = v.strip().strip('"').strip("'")
                return True
    return False


class Toss:
    def __init__(self, base, token_cache):
        self.base = base.rstrip("/")
        self.cache = Path(token_cache)
        self.sleep = BASE_SLEEP
        self.token = None
        self.cid = os.environ.get("TOSS_CLIENT_ID", "").strip()
        self.sec = os.environ.get("TOSS_CLIENT_SECRET", "").strip()

    def get_token(self, force=False):
        if not force and self.cache.exists():
            try:
                c = json.loads(self.cache.read_text(encoding="utf-8"))
                if c.get("expires_at", 0) - time.time() > 300:
                    self.token = c["access_token"]
                    return
            except Exception:
                pass
        if not self.cid or not self.sec:
            sys.exit(".env 에서 TOSS_CLIENT_ID / TOSS_CLIENT_SECRET 를 찾지 못했습니다 (스크립트와 같은 폴더의 .env).")
        url = f"{self.base}/oauth2/token"
        r = requests.post(url, data={"grant_type": "client_credentials", "client_id": self.cid,
                                     "client_secret": self.sec}, timeout=30)
        if r.status_code != 200:
            b = base64.b64encode(f"{self.cid}:{self.sec}".encode()).decode()
            r = requests.post(url, data={"grant_type": "client_credentials"},
                              headers={"Authorization": f"Basic {b}"}, timeout=30)
        if r.status_code == 403:
            sys.exit("403 — 토스 Open API 허용 IP 목록에 지금 이 컴퓨터의 공인 IP 가 없습니다 (WTS 설정 → Open API).")
        if r.status_code != 200:
            sys.exit(f"토큰 발급 실패 {r.status_code}: {r.text[:300]}")
        d = r.json()
        if isinstance(d, dict) and "access_token" not in d and isinstance(d.get("result"), dict):
            d = d["result"]
        self.cache.parent.mkdir(parents=True, exist_ok=True)
        self.cache.write_text(json.dumps({"access_token": d["access_token"],
                                          "expires_at": time.time() + int(d.get("expires_in", 3600))}), encoding="utf-8")
        self.token = d["access_token"]

    def get(self, path, params, retries=6):
        for a in range(retries):
            try:
                r = requests.get(self.base + path, headers={"Authorization": f"Bearer {self.token}"},
                                 params=params, timeout=20)
            except requests.RequestException as e:
                w = min(2 ** a, 20)
                log(f"네트워크 오류 {e.__class__.__name__} — {w}초 후 재시도", C_DIM)
                time.sleep(w)
                continue
            rem = r.headers.get("X-RateLimit-Remaining")
            if rem is not None:
                try:
                    n = int(float(rem))
                    self.sleep = min(self.sleep * 1.5, 3.0) if n <= 2 else max(self.sleep * 0.95, BASE_SLEEP)
                except ValueError:
                    pass
            if r.status_code == 200:
                time.sleep(self.sleep)
                j = r.json()
                return j.get("result", j) if isinstance(j, dict) else j
            if r.status_code == 429:
                self.sleep = min(self.sleep * 2, 3.0)
                time.sleep(max(2 ** a, 3))
                continue
            if r.status_code == 401:
                self.cache.unlink(missing_ok=True)
                self.get_token(force=True)
                continue
            if r.status_code == 403:
                sys.exit("403 — 허용 IP 가 아니거나 권한이 없습니다. 이 컴퓨터의 공인 IP 를 토스 Open API 에 등록하세요.")
            if r.status_code in (400, 404):
                log(f"API {r.status_code}: {r.text[:200]}", C_DIM)
                return None
            time.sleep(min(2 ** a, 20))
        return None


# ─────────────────────────────────────────────────────────────
# 캔들
# ─────────────────────────────────────────────────────────────
def parse_ts(v):
    if v is None:
        return None
    if isinstance(v, (int, float)) or (isinstance(v, str) and v.strip().isdigit() and len(v.strip()) >= 10):
        x = float(v)
        return datetime.fromtimestamp(x / 1000 if x > 1e11 else x, tz=UTC)
    s = str(v).strip().replace("Z", "+00:00")
    if " " in s and "T" not in s:
        s = s.replace(" ", "T", 1)
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        dt = None
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
            try:
                dt = datetime.strptime(s, fmt)
                break
            except ValueError:
                continue
        if dt is None:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    return dt.astimezone(UTC)


def num(c, *keys):
    for k in keys:
        if k in c and c[k] not in (None, ""):
            try:
                return float(c[k])
            except (TypeError, ValueError):
                return None
    return None


def kst_iso(dt):
    return dt.astimezone(KST).isoformat()


class Feed:
    """한 종목의 1분봉 저장소. raw 시각(API 표기) 그대로 저장하고, 쓸 때 shift(분)를 적용한다."""

    def __init__(self, api, sym):
        self.api, self.sym = api, sym
        self.raw = {}           # ts_utc(raw) -> (o, h, l, c, v)

    def _fetch(self, count, before=None):
        p = {"symbol": self.sym, "interval": "1m", "count": count, "adjusted": "false"}
        if before:
            p["before"] = before
        d = self.api.get("/api/v1/candles", p)
        if not d:
            return [], None
        cs = d.get("candles") if isinstance(d, dict) else d
        out = []
        for c in cs or []:
            ts = None
            for k in TS_KEYS:
                if k in c and c[k] not in (None, ""):
                    ts = parse_ts(c[k])
                    break
            o, h, l, cl = num(c, "openPrice", "open"), num(c, "highPrice", "high"), num(c, "lowPrice", "low"), \
                num(c, "closePrice", "close")
            v = num(c, "volume", "tradeVolume", "accTradeVolume") or 0.0
            if ts is None or None in (o, h, l, cl):
                continue
            out.append((ts, (o, h, l, cl, v)))
        nb = d.get("nextBefore") if isinstance(d, dict) else None
        return out, nb

    def sync(self, need_since, before=None, max_pages=30):
        """최신 봉을 받고, need_since(UTC)까지 빈 구간이 있으면 과거로 페이지를 넘겨 채운다"""
        known = max(self.raw) if self.raw else None
        rows, nb = self._fetch(30 if known else 200, before)
        if not rows:
            return False
        for ts, v in rows:
            self.raw[ts] = v
        oldest = min(ts for ts, _ in rows)
        # 1) 새로 받은 구간과 기존 최신 봉 사이의 빈틈 채우기
        target = need_since if known is None else max(need_since, known)
        self._page_back(oldest, nb, target, max_pages)
        # 2) 저장된 가장 오래된 봉보다 더 과거가 필요하면 이어서 받기
        first = min(self.raw)
        if first > need_since:
            self._page_back(first, None, need_since, max_pages)
        return True

    def _page_back(self, oldest, nb, target, max_pages):
        pages = 0
        while oldest > target and pages < max_pages:
            rows, nb = self._fetch(200, nb or kst_iso(oldest))
            if not rows:
                break
            o2 = min(ts for ts, _ in rows)
            for ts, v in rows:
                self.raw[ts] = v
            if o2 >= oldest:
                break
            oldest = o2
            pages += 1

    def bars(self, shift, now_utc):
        """완성된 1분봉만: [(t_start_utc, o, h, l, c, v)] (shift 적용, 시간순)"""
        out = []
        for ts in sorted(self.raw):
            t = ts + timedelta(minutes=shift)
            if t + timedelta(seconds=60) <= now_utc:
                out.append((t,) + self.raw[ts])
        return out

    def last_price(self):
        if not self.raw:
            return None
        return self.raw[max(self.raw)][3]


# ─────────────────────────────────────────────────────────────
# 규칙 (soxl_lab.py 의 sig_pull · fplan_run 과 같은 계산)
# ─────────────────────────────────────────────────────────────
def et_min(t):
    te = t.astimezone(ET)
    return te.date(), te.hour * 60 + te.minute


def rth_5m(bars1, day):
    """그날 정규장 1분봉 → 5분봉 (09:30 기준 정렬). 완성된 5분봉만 돌려준다."""
    return rth_bars(bars1, day, 5)


def rth_bars(bars1, day, n):
    """그날 정규장 1분봉 → n분봉 (09:30 기준 정렬). 완성된 봉만."""
    buckets, last_min = {}, -1
    for t, o, h, l, c, v in bars1:
        d, mm = et_min(t)
        if d != day or not (OPEN_M <= mm < CLOSE_M):
            continue
        last_min = max(last_min, mm)
        k = (mm - OPEN_M) // n
        b = buckets.get(k)
        if b is None:
            buckets[k] = [o, h, l, c, v, mm]
        else:
            b[1], b[2], b[3], b[4], b[5] = max(b[1], h), min(b[2], l), c, b[4] + v, mm
    out = []
    for k in sorted(buckets):
        o, h, l, c, v, lm = buckets[k]
        end = OPEN_M + k * n + n
        if not (lm >= end - 1 or last_min >= end):
            break
        out.append(dict(m=k * n, o=o, h=h, l=l, c=c, v=v))
    return out


def vwap_series(b5):
    pv = vv = 0.0
    out = []
    for b in b5:
        pv += (b["h"] + b["l"] + b["c"]) / 3 * b["v"]
        vv += b["v"]
        out.append(pv / vv if vv > 0 else float("nan"))
    return out


def pull_at(b5, vw, i, side, rule=None):
    """i 번째 5분봉(방금 완성)에서 ② 신호가 성립하면 기준가(눌림 봉 저점/고점)를 돌려준다"""
    R = rule or RULE
    if i < R["n_above"] or i >= len(b5):
        return None
    b = b5[i]
    if b["m"] < R["t0"] or b["m"] > R["t1"] or math.isnan(vw[i]):
        return None
    if side < 0 and R.get("move_short") is not None:
        R = dict(R, move=R["move_short"])
    anc = R.get("anchor")
    if anc == "peak":
        # 그날 정규장에서 한 번이라도 시가 대비 move 만큼 갔으면 인정 (눌림 봉 종가 위치는 안 봄)
        ext = (max(x["h"] for x in b5[:i + 1]) / b5[0]["o"] - 1) if side > 0 else (1 - min(x["l"] for x in b5[:i + 1]) / b5[0]["o"])
        if ext < R["move"]:
            return None
    else:
        if anc == "pre" and R.get("pre_lo") is not None:
            base = (min([R["pre_lo"]] + [x["l"] for x in b5[:i + 1]]) if side > 0
                    else max([R["pre_hi"]] + [x["h"] for x in b5[:i + 1]]))
        elif anc == "pc" and R.get("pc"):
            base = R["pc"]
        else:
            base = b5[0]["o"]
        if (b["c"] / base - 1) * side < R["move"]:
            return None
    if not all((b5[k]["c"] - vw[k]) * side > 0 for k in range(i - R["n_above"], i)):
        return None
    touched = b["l"] <= vw[i] * (1 + R["touch"]) if side > 0 else b["h"] >= vw[i] * (1 - R["touch"])
    if touched and (b["c"] - vw[i]) * side > 0 and (b["c"] - b["o"]) * side > 0:
        return b["l"] if side > 0 else b["h"]
    return None


def armed(b5, vw, side):
    """조건 1~3 은 맞고 눌림만 기다리는 상태인지 (화면 표시용)"""
    R = RULE
    if len(b5) < R["n_above"] or math.isnan(vw[-1]):
        return None
    if (b5[-1]["c"] / b5[0]["o"] - 1) * side < R["move"]:
        return None
    if not all((b5[k]["c"] - vw[k]) * side > 0 for k in range(len(b5) - R["n_above"], len(b5))):
        return None
    line = b5[0]["o"] * (1 + side * R["move"])                 # 시가 ±2% 선
    reach = vw[-1] * (1 + side * R["touch"])                   # 눌림 봉이 닿아야 하는 가격
    wick = max(0.0, (line - reach) * side / b5[-1]["c"])        # 그 사이 간격 = 필요한 꼬리 길이
    return abs(b5[-1]["c"] / vw[-1] - 1), wick, line


def stop_dist(e, ref, side):
    sd = (e - ref) / e if side > 0 else (ref - e) / e
    if sd <= 0 or sd > RULE["smax"]:
        return None, sd
    return max(sd, RULE["smin"]), sd


def track(bars1, t_entry, side, sd, now_utc=None):
    """t_entry(UTC) 이후 1분봉으로 규칙 매매 결과: (상태, e, 결과R, 청산시각, 사유). 진행 중이면 상태='open'"""
    after = [b for b in bars1 if b[0] >= t_entry]
    if not after or (after[0][0] - t_entry) >= timedelta(minutes=2):
        return ("wait", None, None, None, None)
    e = after[0][1]
    stop, tgt = e * (1 - side * sd), e * (1 + side * RULE["tp"])
    end = t_entry + timedelta(minutes=RULE["hold"])
    last = None
    for t, o, h, l, c, v in after:
        if t >= end:
            break
        last = (t, c)
        if (l <= stop) if side > 0 else (h >= stop):
            return ("closed", e, (-sd - RULE["cost"]) / sd, t, "손절")
        if (h >= tgt) if side > 0 else (l <= tgt):
            return ("closed", e, (RULE["tp"] - RULE["cost"]) / sd, t, "익절")
    horizon_done = any(b[0] >= end for b in after) or (now_utc is not None and now_utc >= end + timedelta(seconds=60))
    if horizon_done and last:
        return ("closed", e, (side * (last[1] / e - 1) - RULE["cost"]) / sd, last[0], "2시간 청산")
    return ("open", e, None, None, None)


# ─────────────────────────────────────────────────────────────
# 봉 시각 기준(시작/끝) 판정 — 개장·마감 동시호가 거래량이 몇 분 봉에 찍히나
# ─────────────────────────────────────────────────────────────
def shift_from_minutes(vol_by_min):
    g = lambda k: sum(vol_by_min.get(k, [0])) / max(len(vol_by_min.get(k, [0])), 1)
    o0, o1, c0, c1 = g(OPEN_M), g(OPEN_M + 1), g(CLOSE_M), g(CLOSE_M + 1)
    if o1 > 2 * max(o0, 1) or (c1 > 2 * max(c0, 1) and c1 > o0):
        return -1, f"09:30/09:31 거래량 {o0:,.0f}/{o1:,.0f} → 봉 시각이 '끝나는 시각' 기준, 1분 앞당김"
    if o0 > 2 * max(o1, 1):
        return 0, f"09:30/09:31 거래량 {o0:,.0f}/{o1:,.0f} → 봉 시각 = 시작 시각"
    return None, f"판정 불가 (09:30/09:31 거래량 {o0:,.0f}/{o1:,.0f})"


def detect_shift_csv(path, days=60):
    if not path.exists():
        return None, "수집 CSV 없음"
    rows = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            ts = parse_ts(r.get("ts_utc") or r.get("timestamp"))
            if ts is None:
                continue
            d, mm = et_min(ts)
            if mm in (OPEN_M, OPEN_M + 1, CLOSE_M, CLOSE_M + 1):
                try:
                    rows.setdefault(d, {})[mm] = float(r.get("volume") or 0)
                except ValueError:
                    pass
    ds = sorted(rows)[-days:]
    vbm = {}
    for d in ds:
        for mm, v in rows[d].items():
            vbm.setdefault(mm, []).append(v)
    return shift_from_minutes(vbm)


def detect_shift_api(feed, now_utc, before_fn):
    """최근 정규장 개장 전후 봉을 받아 판정"""
    d = now_utc.astimezone(ET).date()
    for back in range(0, 7):
        day = d - timedelta(days=back)
        if day.weekday() >= 5:
            continue
        op = datetime(day.year, day.month, day.day, 9, 30, tzinfo=ET)
        probe = op + timedelta(minutes=12)
        if probe > now_utc:
            continue
        rows, _ = feed._fetch(30, kst_iso(probe))
        vbm = {}
        for ts, v in rows:
            dd, mm = et_min(ts)
            if dd == day:
                vbm.setdefault(mm, []).append(v[4])
        if OPEN_M in vbm or OPEN_M + 1 in vbm:
            s, msg = shift_from_minutes(vbm)
            if s is not None:
                return s, f"{day} 개장 기준 — {msg}"
    return 0, "최근 개장 봉을 찾지 못해 봉 시각 = 시작 시각으로 가정"


# ─────────────────────────────────────────────────────────────
# 알림 (윈도우: 비프음 + 맨 앞 팝업 / 맥: 알림센터 + 경고창 + 소리·음성)
# ─────────────────────────────────────────────────────────────
_MAC_YUNA = None


def notify(title, msg, big=True, quiet=False, speak=None):
    bar = "━" * 60
    color = C_YEL if big else C_DIM
    print(f"\n{color}{C_BOLD}{bar}\n  {title}\n{bar}{C_RESET}\n{msg}\n{color}{bar}{C_RESET}\n\a", flush=True)
    if quiet:
        return
    try:
        if IS_WIN:
            import winsound
            import ctypes

            def _beep():
                for f in ((1320, 180), (1760, 260)) * (2 if big else 1):
                    winsound.Beep(*f)
            threading.Thread(target=_beep, daemon=True).start()
            if big:
                threading.Thread(target=lambda: ctypes.windll.user32.MessageBoxW(0, msg, title, 0x40 | 0x40000 | 0x10000),
                                 daemon=True).start()
        elif IS_MAC:
            q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
            subprocess.Popen(["osascript", "-e", f"display notification {q(msg.splitlines()[0])} with title {q(title)}"])
            subprocess.Popen(["afplay", "/System/Library/Sounds/Glass.aiff"])
            if big:
                subprocess.Popen(["osascript", "-e", f"display alert {q(title)} message {q(msg)} giving up after 90"])
                if speak:
                    global _MAC_YUNA
                    if _MAC_YUNA is None:
                        try:
                            _MAC_YUNA = "Yuna" in subprocess.run(["say", "-v", "?"], capture_output=True, text=True,
                                                                 timeout=5).stdout
                        except Exception:
                            _MAC_YUNA = False
                    subprocess.Popen(["say"] + (["-v", "Yuna"] if _MAC_YUNA else []) + [speak])
    except Exception as e:
        log(f"(알림 표시 실패: {e})", C_DIM)


# ─────────────────────────────────────────────────────────────
# 기록 (규칙대로 했다면의 결과 — 실제 매매와 비교용)
# ─────────────────────────────────────────────────────────────
LOG_FIELDS = ["date_et", "signal_kst", "side", "status", "ref", "entry_est", "stop_est", "target_est", "stop_pct",
              "entry_rule", "exit_kst", "exit_reason", "R_rule"]


def log_row(path, row):
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=LOG_FIELDS, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerow(row)


def log_update(path, date_et, **kw):
    if not path.exists():
        return
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    for r in reversed(rows):
        if r["date_et"] == date_et and r["status"] == "신호":
            r.update({k: v for k, v in kw.items()})
            break
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=LOG_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def log_summary(path):
    if not path.exists():
        return 0, 0.0
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rs = [float(r["R_rule"]) for r in csv.DictReader(fh) if r.get("R_rule") not in (None, "")]
    return len(rs), sum(rs)


# ─────────────────────────────────────────────────────────────
# 리플레이 — 받아둔 토스 1분봉으로 지난날들을 규칙대로 돌려본다 (API 호출 없음)
# ─────────────────────────────────────────────────────────────
SINCE = None


def load_days(csv_path, days, shift_arg):
    if not csv_path.exists():
        sys.exit(f"{csv_path} 가 없습니다. 먼저 toss_soxl_collect.py 로 1분봉을 받아 두세요.")
    if shift_arg is None:
        shift, msg = detect_shift_csv(csv_path)
        shift = shift or 0
    else:
        shift, msg = shift_arg, "직접 지정"
    log(f"봉 시각: {msg}")
    by_day = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            ts = parse_ts(r.get("ts_utc") or r.get("timestamp"))
            if ts is None:
                continue
            try:
                vals = tuple(float(r[k]) for k in ("open", "high", "low", "close"))
                v = float(r.get("volume") or 0)
            except (ValueError, KeyError):
                continue
            t = ts + timedelta(minutes=shift)
            d, mm = et_min(t)
            if OPEN_M <= mm < CLOSE_M:
                by_day.setdefault(d, []).append((t,) + vals + (v,))
    ds = [d for d in sorted(by_day) if len(by_day[d]) >= 0.85 * 390 and et_min(min(by_day[d])[0])[1] == OPEN_M]
    if SINCE:
        ds = [d for d in ds if d >= SINCE]
        log(f"{SINCE} 이후 날짜만: {len(ds)}일 (규칙을 정할 때 안 쓴, 새 데이터)")
    if days:
        ds = ds[-days:]
    for d in ds:
        by_day[d].sort()
    return by_day, ds


def run_days(by_day, ds, t0=RULE["t0"]):
    """하루 1회·방향별 첫 신호 규칙으로 매매. 각 매매에 '같은 자리에서 반대로 들어갔다면' 결과도 붙인다."""
    rule = dict(RULE, t0=t0)
    res, skipped = [], 0
    for d in ds:
        b1 = by_day[d]
        b5 = rth_5m(b1, d)
        vw = vwap_series(b5)
        done = {1: False, -1: False}
        took = False
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = pull_at(b5, vw, i, side, rule)
                if ref is None:
                    continue
                done[side] = True
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=ET) + timedelta(minutes=OPEN_M + b5[i]["m"] + 5)
                           ).astimezone(UTC)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                sd, raw_sd = stop_dist(first[0][1], ref, side)
                if sd is None:
                    skipped += 1
                    continue
                st, e, R_, tx, why = track(b1, t_entry, side, sd)
                if st != "closed":
                    continue
                opp = track(b1, t_entry, -side, sd)
                res.append(dict(date=str(d), m=b5[i]["m"], kst=t_entry.astimezone(KST).strftime("%H:%M"),
                                side="롱" if side > 0 else "숏", entry=e, stop_pct=sd, result=why, R=R_,
                                R_opp=opp[2] if opp[0] == "closed" else float("nan")))
                took = True
                break
            if took:
                break
    return res, skipped


def _t(x):
    x = [v for v in x if not math.isnan(v)]
    if len(x) < 3:
        return float("nan")
    m = sum(x) / len(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
    return m / (sd / math.sqrt(len(x))) if sd > 0 else float("nan")


def track_fill(b1, tf, e, side, sd):
    """지정가 체결(tf 분봉 안에서 e 에 체결) 이후 결과. 체결 봉 안에서 손절선까지 내려갔으면 손절로 본다(보수적)."""
    stop, tgt = e * (1 - side * sd), e * (1 + side * RULE["tp"])
    end = tf + timedelta(minutes=RULE["hold"])
    last = None
    for t, o, h, l, c, v in b1:
        if t < tf:
            continue
        if t >= end:
            break
        last = c
        if (l <= stop) if side > 0 else (h >= stop):
            return (-sd - RULE["cost"]) / sd, "손절"
        if t > tf and ((h >= tgt) if side > 0 else (l <= tgt)):
            return (RULE["tp"] - RULE["cost"]) / sd, "익절"
    if last is None:
        return None, None
    return (side * (last / e - 1) - RULE["cost"]) / sd, "2시간 청산"


def vwap_1m(b1):
    pv = vv = 0.0
    out = []
    for t, o, h, l, c, v in b1:
        pv += (h + l + c) / 3 * v
        vv += v
        out.append(pv / vv if vv > 0 else float("nan"))
    return out


def retest_entry(b1, vw1, t_sig, side, ext, near=0.005, win=20, confirm_win=10):
    """신호 뒤 1분봉에서 '리테스트 실패' 확인 후 진입할 봉 인덱스.
    숏: VWAP 0.5% 안까지 다시 올라온 봉(리테스트)이 나오고, 그 뒤 10분 안에 그 봉의 저점 아래로 마감하면 다음 봉에 진입.
        그 사이 첫 번째 저항 고점(ext)을 넘으면 무효. 롱은 전부 반대."""
    k0 = next((k for k, x in enumerate(b1) if x[0] >= t_sig), None)
    if k0 is None:
        return None
    end = t_sig + timedelta(minutes=win)
    j = None
    for k in range(k0, len(b1)):
        t, o, h, l, c, v = b1[k]
        if (h > ext) if side < 0 else (l < ext):
            return None
        if j is None:
            if t >= end:
                return None
            if (h >= vw1[k] * (1 - near)) if side < 0 else (l <= vw1[k] * (1 + near)):
                j = k
            continue
        if t >= b1[j][0] + timedelta(minutes=confirm_win):
            return None
        if (c < b1[j][3]) if side < 0 else (c > b1[j][2]):
            return k + 1 if k + 1 < len(b1) else None
    return None


def run_variant(by_day, ds, n=5, wick=False, maxdist=None, limit=None, fill_win=15, retest=False):
    """② 변형: n분봉 · 꼬리 필터 · VWAP 이격 필터 · 지정가 진입. 나머지(시각, +2%, 손절 1.5~2.5%, +3%, 2시간, 하루 1회)는 같다."""
    rule = dict(RULE, n_above=max(1, 15 // n))
    res, skipped, unfilled = [], 0, 0
    for d in ds:
        b1 = by_day[d]
        bn = rth_bars(b1, d, n)
        vw = vwap_series(bn)
        vw1 = vwap_1m(b1) if retest else None
        done = {1: False, -1: False}
        took = False
        for i in range(len(bn) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = pull_at(bn, vw, i, side, rule)
                if ref is None:
                    continue
                b = bn[i]
                if wick:
                    rng = b["h"] - b["l"]
                    wk = (min(b["o"], b["c"]) - b["l"]) if side > 0 else (b["h"] - max(b["o"], b["c"]))
                    if rng <= 0 or wk < 0.5 * rng:
                        continue
                if maxdist is not None and side * (b["c"] - vw[i]) / vw[i] > maxdist:
                    continue
                done[side] = True
                t_sig = (datetime(d.year, d.month, d.day, tzinfo=ET) + timedelta(minutes=OPEN_M + b["m"] + n)).astimezone(UTC)
                if retest:
                    k = retest_entry(b1, vw1, t_sig, side, b["h"] if side < 0 else b["l"])
                    if k is None:
                        unfilled += 1
                        continue
                    t_e = b1[k][0]
                    e = b1[k][1]
                    sd, raw = stop_dist(e, b["h"] if side < 0 else b["l"], side)
                    if sd is None:
                        skipped += 1
                        continue
                    st, e2, R_, tx, why = track(b1, t_e, side, sd)
                    if st != "closed":
                        continue
                elif limit is None:
                    first = [x for x in b1 if x[0] >= t_sig]
                    if not first:
                        continue
                    e = first[0][1]
                    sd, raw = stop_dist(e, ref, side)
                    if sd is None:
                        skipped += 1
                        continue
                    st, e2, R_, tx, why = track(b1, t_sig, side, sd)
                    if st != "closed":
                        continue
                else:
                    lim = vw[i] * (1 + side * limit)
                    fill = None
                    for x in b1:
                        if x[0] < t_sig:
                            continue
                        if x[0] >= t_sig + timedelta(minutes=fill_win):
                            break
                        if side > 0 and x[3] <= lim:
                            fill = (x[0], min(x[1], lim))
                            break
                        if side < 0 and x[2] >= lim:
                            fill = (x[0], max(x[1], lim))
                            break
                    if not fill:
                        unfilled += 1
                        continue
                    e = fill[1]
                    sd, raw = stop_dist(e, ref, side)
                    if sd is None:
                        skipped += 1
                        continue
                    R_, why = track_fill(b1, fill[0], e, side, sd)
                    if R_ is None:
                        continue
                res.append(dict(date=d, side=side, R=R_, win=why == "익절", sd=sd,
                                dist=side * (e - vw[i]) / vw[i]))
                took = True
                break
            if took:
                break
    return res, skipped, unfilled


def run_prelimit(by_day, ds, off=0.003, sl=0.015):
    """확인 없이 VWAP 에서 선진입: 추세 조건(시가 대비 ±2%, 직전 5분봉 3개가 VWAP 같은 쪽)이 맞는 동안
    가격이 VWAP 쪽으로 되돌아와 'VWAP ∓ off' 지정가에 닿는 순간 체결. 손절 sl 고정, 익절 +3%, 2시간, 하루 1회."""
    res, unfilled = [], 0
    for d in ds:
        b1 = by_day[d]
        b5 = rth_bars(b1, d, 5)
        if len(b5) < 4:
            continue
        vw5, vw1 = vwap_series(b5), vwap_1m(b1)
        O0 = b5[0]["o"]
        done = {1: False, -1: False}
        took = False
        for k in range(1, len(b1)):
            t = b1[k][0]
            mm = et_min(t)[1] - OPEN_M
            if mm < RULE["t0"]:
                continue
            if mm > RULE["t1"] + 5:
                break
            i = max((q for q, b in enumerate(b5) if b["m"] + 5 <= mm), default=-1)
            if i < 2:
                continue
            for side in (1, -1):
                if done[side]:
                    continue
                if (b5[i]["c"] / O0 - 1) * side < RULE["move"]:
                    continue
                if not all((b5[q]["c"] - vw5[q]) * side > 0 for q in range(i - 2, i + 1)):
                    continue
                L = vw1[k - 1] * (1 + side * off)
                o, h, l = b1[k][1], b1[k][2], b1[k][3]
                if not ((l <= L) if side > 0 else (h >= L)):
                    continue
                e = min(o, L) if side > 0 else max(o, L)
                done[side] = True
                R_, why = track_fill(b1, t, e, side, sl)
                if R_ is None:
                    continue
                res.append(dict(date=d, side=side, R=R_, win=why == "익절", sd=sl,
                                dist=side * (e - vw1[k - 1]) / vw1[k - 1]))
                took = True
                break
            if took:
                break
    return res, 0, unfilled


def run_wick2(by_day, ds, n=5, W=0.5, poke=0.001):
    """형님 방식: ① 첫 캔들이 VWAP(0.3% 안)까지 윗꼬리로 찍고 VWAP 아래에서 마감, 윗꼬리 ≥ 봉 길이의 W
    ② 다음 캔들이 시가보다 poke 이상 올라가 윗꼬리를 다시 만든 뒤(첫 캔들 고점은 못 넘고)
    ③ 다음 캔들 시가 아래로 내려오는 순간 진입 (1분봉으로 들여다봄). 롱은 반대.
    손절 = 첫 캔들 고점(1.5~2.5% 규칙), 익절 +3%, 2시간, 하루 1회, 방향별 첫 '첫 캔들'만."""
    nab = max(1, 15 // n)
    res, skipped, unfilled = [], 0, 0
    for d in ds:
        b1 = by_day[d]
        bn = rth_bars(b1, d, n)
        if len(bn) < nab + 2:
            continue
        vw = vwap_series(bn)
        O0 = bn[0]["o"]
        done = {1: False, -1: False}
        took = False
        for i in range(nab, len(bn) - 1):
            b = bn[i]
            if b["m"] < RULE["t0"]:
                continue
            if b["m"] > RULE["t1"]:
                break
            for side in (1, -1):
                if done[side] or math.isnan(vw[i]):
                    continue
                if (b["c"] / O0 - 1) * side < RULE["move"]:
                    continue
                if not all((bn[k]["c"] - vw[k]) * side > 0 for k in range(i - nab, i)):
                    continue
                touched = b["h"] >= vw[i] * (1 - RULE["touch"]) if side < 0 else b["l"] <= vw[i] * (1 + RULE["touch"])
                if not touched or (b["c"] - vw[i]) * side <= 0:
                    continue
                rng = b["h"] - b["l"]
                wk = (b["h"] - max(b["o"], b["c"])) if side < 0 else (min(b["o"], b["c"]) - b["l"])
                if rng <= 0 or wk < W * rng:
                    continue
                done[side] = True
                ext = b["h"] if side < 0 else b["l"]
                T = (datetime(d.year, d.month, d.day, tzinfo=ET) + timedelta(minutes=OPEN_M + b["m"] + n)).astimezone(UTC)
                seg = [x for x in b1 if T <= x[0] < T + timedelta(minutes=n)]
                if not seg:
                    continue
                p_open = seg[0][1]
                poked, fill = False, None
                for x in seg:
                    t, o, h, l, c, v = x
                    if (h > ext) if side < 0 else (l < ext):
                        break
                    if not poked:
                        poked = (h >= p_open * (1 + poke)) if side < 0 else (l <= p_open * (1 - poke))
                        continue
                    if (l <= p_open) if side < 0 else (h >= p_open):
                        fill = (t, min(o, p_open) if side < 0 else max(o, p_open))
                        break
                if fill is None:
                    unfilled += 1
                    continue
                e = fill[1]
                sd, raw = stop_dist(e, ext, side)
                if sd is None:
                    skipped += 1
                    continue
                R_, why = track_fill(b1, fill[0], e, side, sd)
                if R_ is None:
                    continue
                res.append(dict(date=d, side=side, R=R_, win=why == "익절", sd=sd, dist=side * (e - vw[i]) / vw[i]))
                took = True
                break
            if took:
                break
    return res, skipped, unfilled


VARIANTS = [
    ("A 현재: 5분봉, 봉 마감 후 진입", dict(n=5)),
    ("B 3분봉 (VWAP 위 15분 = 5봉)", dict(n=3)),
    ("C 5분봉 + 꼬리 필터", dict(n=5, wick=True)),
    ("D 3분봉 + 꼬리 필터", dict(n=3, wick=True)),
    ("E 5분봉 + 이격 0.5% 넘으면 패스", dict(n=5, maxdist=0.005)),
    ("F 5분봉 + 지정가 VWAP+0.2% (15분)", dict(n=5, limit=0.002)),
    ("G 5분봉 신호 + 리테스트 실패 확인", dict(n=5, retest=True)),
    ("H 확인 없이 VWAP 0.3% 앞 지정가", dict(pre=0.003)),
    ("I 확인 없이 VWAP 닿는 순간", dict(pre=0.0)),
    ("J 형님 방식: 꼬리 캔들 + 다음 봉 재꼬리 후 꺾임 (5분봉)", dict(wick2=True, n=5)),
    ("K 형님 방식 (3분봉)", dict(wick2=True, n=3)),
]


class _Tee:
    """화면에 찍으면서 파일에도 저장"""
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8-sig")
        self.o = sys.stdout

    def write(self, s):
        self.o.write(s)
        self.f.write(s)

    def flush(self):
        self.o.flush()
        self.f.flush()


def run_saved(fn, path, *a):
    tee = _Tee(path)
    sys.stdout = tee
    try:
        fn(*a)
    finally:
        sys.stdout = tee.o
        tee.f.close()
    print(f"\n  결과를 파일로도 저장했습니다: {path}")


def replay_variants(csv_path, days, shift_arg):
    by_day, ds = load_days(csv_path, days, shift_arg)
    half = ds[len(ds) // 2] if ds else None
    print(f"\n  {len(ds)}일 · 공통: ET 10:00~12:00 눌림 · 시가 대비 ±2% · 손절 1.5~2.5% · 익절 +3% · 2시간 · 하루 1회 · 비용 {RULE['cost'] * 100:.2f}%")
    print("  꼬리 필터 = 눌림 봉의 VWAP 쪽 꼬리가 봉 전체 길이의 절반 이상 (롱은 아랫꼬리, 숏은 윗꼬리)")
    print("  H·I = 봉 마감 확인 없이, 추세 중 VWAP 쪽으로 되돌아오는 순간 지정가로 먼저 진입 (손절 1.5% 고정)")
    print("  J·K = VWAP 을 꼬리로 찍고 내려온 캔들(꼬리 ≥ 절반) → 다음 캔들이 다시 꼬리를 달고 시가 아래로 꺾이는 순간 진입")
    print("  진입-VWAP = 진입가가 신호 시점 VWAP 에서 떨어진 거리(유리한 쪽이 작다)\n")
    print(f"  {'방식':<40}{'매매':>5}{'익절':>6}{'1회 평균':>9}{'합계':>8}{'앞 절반':>8}{'뒤 절반':>8}{'진입-VWAP':>11}{'손절 폭':>8}{'t':>6}")
    base = None
    for name, kw in VARIANTS:
        if "pre" in kw:
            res, sk, uf = run_prelimit(by_day, ds, off=kw["pre"])
        elif kw.get("wick2"):
            res, sk, uf = run_wick2(by_day, ds, n=kw["n"])
        else:
            res, sk, uf = run_variant(by_day, ds, **kw)
        n = len(res)
        if not n:
            print(f"  {name:<40}{0:>5}")
            continue
        Rs = [r["R"] for r in res]
        h1 = sum(r["R"] for r in res if r["date"] < half)
        h2 = sum(r["R"] for r in res if r["date"] >= half)
        dist = sorted(r["dist"] for r in res)[n // 2]
        sd = sorted(r["sd"] for r in res)[n // 2]
        extra = ((f"  (리테스트 없음 {uf})" if kw.get("retest") else f"  (다음 봉 확인 실패 {uf})" if kw.get("wick2")
                  else f"  (미체결 {uf})") if uf else "")
        print(f"  {name:<40}{n:>5}{sum(r['win'] for r in res) / n:>6.0%}{sum(Rs) / n:>+9.2f}{sum(Rs):>+8.1f}{h1:>+8.1f}{h2:>+8.1f}"
              f"{dist * 100:>10.2f}%{sd * 100:>7.1f}%{_t(Rs):>6.1f}{extra}")
        if base is None:
            base = (sum(Rs) / n, h1, h2, n)
    print("\n  읽는 법: A(현재)보다 1회 평균이 확실히 높고(+0.1R 이상), 앞·뒤 절반 모두 A보다 나으며,"
          "\n  매매 수가 A의 60% 이상일 때만 규칙을 바꿀 근거로 본다. 5가지를 동시에 비교하므로 하나쯤은 우연히 좋아 보일 수 있다.")



def replay(csv_path, days, shift_arg, out_csv):
    by_day, ds = load_days(csv_path, days, shift_arg)
    res, skipped = run_days(by_day, ds)
    if not res:
        log("신호가 없었습니다.")
        return
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(res[0].keys()))
        w.writeheader()
        w.writerows(res)
    n = len(res)
    Rs = [r["R"] for r in res]
    wins = sum(r["result"] == "익절" for r in res)
    print()
    for r in res[-15:]:
        print(f"  {r['date']} {r['kst']} KST  {r['side']}  손절 {r['stop_pct'] * 100:.1f}%  → {r['result']:<6} {r['R']:+.2f}R")
    print(f"\n  {len(ds)}일 중 {n}일 매매 · 익절 {wins}회({wins / n:.0%}) · 1회 평균 {sum(Rs) / n:+.2f}R · 합계 {sum(Rs):+.1f}R"
          f" · 손절 2.5% 초과로 패스 {skipped}회 · t={_t(Rs):.1f}")
    for s_ in ("롱", "숏"):
        x = [r["R"] for r in res if r["side"] == s_]
        if x:
            print(f"    {s_} {len(x)}회 평균 {sum(x) / len(x):+.2f}R")
    print(f"\n  전체 목록: {out_csv}")


def run_days_move(by_day, ds, move_of):
    """run_days 와 같되, 날마다 '시가 대비 몇 %' 기준을 move_of(d) 로 바꿔 끼운다"""
    res = []
    for d in ds:
        mv = move_of(d)
        if mv is None:
            continue
        mv = dict(mv) if isinstance(mv, dict) else dict(move=mv)
        off = mv.pop("vw_off", None)
        rule = dict(RULE, **mv)
        b1 = by_day[d]
        b5 = rth_5m(b1, d)
        vw = vwap_series_off(b5, *off) if off else vwap_series(b5)
        done = {1: False, -1: False}
        took = False
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = pull_at(b5, vw, i, side, rule)
                if ref is None:
                    continue
                done[side] = True
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=ET) + timedelta(minutes=OPEN_M + b5[i]["m"] + 5)).astimezone(UTC)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                sd, raw = stop_dist(first[0][1], ref, side)
                if sd is None:
                    continue
                st, e, R_, tx, why = track(b1, t_entry, side, sd)
                if st != "closed":
                    continue
                res.append(dict(date=d, R=R_, win=why == "익절", side=side))
                took = True
                break
            if took:
                break
    return res


def premarket_extremes(csv_path, shift):
    """미국 날짜별 프리마켓(ET 04:00~09:29) 최저가·최고가"""
    ext = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            ts = parse_ts(r.get("ts_utc") or r.get("timestamp"))
            if ts is None:
                continue
            d, mm = et_min(ts + timedelta(minutes=shift))
            if not (240 <= mm < OPEN_M):
                continue
            try:
                h, l = float(r["high"]), float(r["low"])
            except (ValueError, KeyError):
                continue
            lo, hi = ext.get(d, (l, h))
            ext[d] = (min(lo, l), max(hi, h))
    return ext


def premarket_0900(csv_path, shift):
    """미국 날짜별 (09:00 ET 직전 가격, 09:00~09:29 의 가격×거래량 합, 거래량 합)"""
    last, acc = {}, {}
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            ts = parse_ts(r.get("ts_utc") or r.get("timestamp"))
            if ts is None:
                continue
            d, mm = et_min(ts + timedelta(minutes=shift))
            if not (480 <= mm < OPEN_M):
                continue
            try:
                h, l, c = float(r["high"]), float(r["low"]), float(r["close"])
                v = float(r.get("volume") or 0)
            except (ValueError, KeyError):
                continue
            if mm < 540 and (d not in last or mm >= last[d][0]):
                last[d] = (mm, c)
            if mm >= 540:
                pv, vv = acc.get(d, (0.0, 0.0))
                acc[d] = (pv + (h + l + c) / 3 * v, vv + v)
    return {d: (last[d][1], *acc.get(d, (0.0, 0.0))) for d in last}


def vwap_series_off(b5, pv0, v0):
    """VWAP 을 09:30 이 아니라 더 이른 시각부터 계산 (그 사이 합계 pv0, v0 를 미리 더함)"""
    pv, vv = pv0, v0
    out = []
    for b in b5:
        pv += (b["h"] + b["l"] + b["c"]) / 3 * b["v"]
        vv += b["v"]
        out.append(pv / vv if vv > 0 else float("nan"))
    return out


def replay_move(csv_path, days, shift_arg):
    """② 의 '시가 대비 ±2%' 조건을 바꿔 비교: 고정 0·1·1.5·2·2.5·3% / 전일까지 20일 평균 고저폭(ATR)의 0.2·0.3·0.4배"""
    by_day, ds = load_days(csv_path, days, shift_arg)
    shift = shift_arg if shift_arg is not None else (detect_shift_csv(csv_path)[0] or 0)
    pre = premarket_extremes(csv_path, shift)
    p9 = premarket_0900(csv_path, shift)
    pc = {}
    for i, d in enumerate(ds):
        if i and (d - ds[i - 1]).days <= 4:
            pc[d] = by_day[ds[i - 1]][-1][4]
    rng = {d: (max(b[2] for b in by_day[d]) - min(b[3] for b in by_day[d])) / by_day[d][0][1] for d in ds}
    atr = {}
    for i, d in enumerate(ds):
        prev = ds[max(0, i - 20):i]
        atr[d] = sum(rng[p] for p in prev) / len(prev) if len(prev) >= 10 else None
    usable = [d for d in ds if atr[d] is not None]
    half = usable[len(usable) // 2]
    cfg = [("조건 없음 (0%)", lambda d: 0.0), ("시가 대비 1%", lambda d: 0.01), ("1.5%", lambda d: 0.015),
           ("2% (현재)", lambda d: 0.02), ("2.5%", lambda d: 0.025), ("3%", lambda d: 0.03),
           ("ATR의 0.2배", lambda d: 0.2 * atr[d]), ("ATR의 0.3배", lambda d: 0.3 * atr[d]), ("ATR의 0.4배", lambda d: 0.4 * atr[d]),
           ("프리 포함 저·고점 ±2%", lambda d: dict(move=0.02, anchor="pre", pre_lo=pre.get(d, (None, None))[0], pre_hi=pre.get(d, (None, None))[1])),
           ("프리 포함 저·고점 ±3%", lambda d: dict(move=0.03, anchor="pre", pre_lo=pre.get(d, (None, None))[0], pre_hi=pre.get(d, (None, None))[1])),
           ("전일 종가 대비 ±2%", lambda d: dict(move=0.02, anchor="pc", pc=pc.get(d)) if pc.get(d) else None),
           ("당일 ±2% 찍은 뒤 눌림", lambda d: dict(move=0.02, anchor="peak")),
           ("당일 ±3% 찍은 뒤 눌림", lambda d: dict(move=0.03, anchor="peak")),
           ("기준가 09:00 ET ±2%", lambda d: dict(move=0.02, anchor="pc", pc=p9[d][0]) if d in p9 else None),
           ("기준가·VWAP 모두 09:00부터", lambda d: dict(move=0.02, anchor="pc", pc=p9[d][0], vw_off=(p9[d][1], p9[d][2]))
            if d in p9 and p9[d][2] > 0 else None)]
    print(f"\n  {len(usable)}일 (앞 10일은 ATR 계산용으로 제외) · 나머지 규칙은 모두 같음 · 비용 {RULE['cost'] * 100:.2f}%")
    print(f"  프리마켓 데이터가 있는 날 {sum(1 for d in usable if d in pre)}일 · '프리 포함' = 롱은 프리마켓부터 지금까지의 최저가, 숏은 최고가 기준")
    print(f"  09:00 ET(서머타임 중 KST 22:00) 가격이 있는 날 {sum(1 for d in usable if d in p9)}일 · '09:00부터' = 정규장 30분 전부터의 거래도 VWAP 에 포함")
    print(f"  ATR = 전일까지 20일 평균 정규장 고저폭 (이 기간 중앙 {sorted(atr[d] for d in usable)[len(usable) // 2] * 100:.1f}%)\n")
    print(f"  {'기준':<16}{'매매':>5}{'익절':>6}{'1회 평균':>9}{'합계':>8}{'앞 절반':>8}{'뒤 절반':>8}{'t':>6}")
    for name, fn in cfg:
        res = run_days_move(by_day, usable, lambda d, fn=fn: fn(d))
        n = len(res)
        if not n:
            print(f"  {name:<16}{0:>5}")
            continue
        Rs = [r["R"] for r in res]
        h1 = sum(r["R"] for r in res if r["date"] < half)
        h2 = sum(r["R"] for r in res if r["date"] >= half)
        print(f"  {name:<16}{n:>5}{sum(r['win'] for r in res) / n:>6.0%}{sum(Rs) / n:>+9.2f}{sum(Rs):>+8.1f}{h1:>+8.1f}{h2:>+8.1f}{_t(Rs):>6.1f}")
    print("\n  읽는 법(결과 전에 정함): 2%(현재)보다 1회 평균 +0.1R 이상 · 합계도 높고 · 앞·뒤 절반 모두 나으며 · 매매 수가 현재의 60% 이상일 때만"
          "\n  바꿀 후보로 본다. 16가지를 동시에 보니 하나쯤은 우연히 좋아 보이며, 바꾸더라도 새 날짜로 확인한 뒤에 바꾼다.")


def replay_short(csv_path, days, shift_arg):
    """롱은 시가 대비 +2% 그대로, 숏의 '시가 대비 -X%' 기준만 바꿔 1년 비교 (하루 1회 규칙 포함, 실제 쓸 수 있는 규칙 그대로)"""
    by_day, ds = load_days(csv_path, days, shift_arg)
    half = ds[len(ds) // 2]
    print(f"\n  {len(ds)}일 · 롱은 현재 규칙(+2%) 고정, 숏 기준만 변경 · 하루 1회 · 비용 {RULE['cost'] * 100:.2f}%\n")
    print(f"  {'숏 기준':<12}{'전체':>5}{'1회 평균':>9}{'합계':>8}{'앞 절반':>8}{'뒤 절반':>8}   │{'숏':>5}{'익절':>6}{'1회 평균':>9}{'합계':>8}{'t':>6}   │{'롱':>4}{'합계':>8}")
    base = None
    for x in (0.0, 0.01, 0.015, 0.02, 0.025, 0.03):
        res = run_days_move(by_day, ds, lambda d, x=x: dict(move=0.02, move_short=x))
        n = len(res)
        if not n:
            continue
        Rs = [r["R"] for r in res]
        sh = [r for r in res if r["side"] < 0]
        lg = [r for r in res if r["side"] > 0]
        sR = [r["R"] for r in sh]
        h1 = sum(r["R"] for r in res if r["date"] < half)
        h2 = sum(r["R"] for r in res if r["date"] >= half)
        tag = f"-{x * 100:g}%" + (" (현재)" if x == 0.02 else "") if x else "조건 없음"
        print(f"  {tag:<12}{n:>5}{sum(Rs) / n:>+9.2f}{sum(Rs):>+8.1f}{h1:>+8.1f}{h2:>+8.1f}   │{len(sh):>5}"
              f"{(sum(r['win'] for r in sh) / len(sh) if sh else 0):>6.0%}{(sum(sR) / len(sR) if sR else 0):>+9.2f}{sum(sR):>+8.1f}"
              f"{_t(sR) if len(sR) >= 3 else float('nan'):>6.1f}   │{len(lg):>4}{sum(r['R'] for r in lg):>+8.1f}")
    print("\n  읽는 법(결과 전에 정함): 숏 기준을 바꾼 규칙이 현재(-2%)보다 전체 합계와 앞·뒤 절반이 모두 늘고,"
          "\n  전체 1회 평균이 0.05R 넘게 떨어지지 않을 때만 후보로 본다. 6가지를 비교하니 하나쯤은 우연히 좋아 보일 수 있고,"
          "\n  후보가 나와도 새 날짜로 확인한 뒤에 바꾼다. 숏 기준을 풀면 롱 합계가 줄 수 있는데, 숏이 하루 1회 자리를 먼저 쓰는 날이 생기기 때문이다.")


SCALE_IN_GAP = 0.0075     # 분할 진입: 첫 진입가보다 0.75% 더 불리하면 나머지 절반
PYRAMID_STEP = 0.015      # 불타기: +1.5% 가면 추가, 그때 손절을 첫 진입가로
SCALE_OUT_TP1 = 0.015     # 분할 익절: 절반은 +1.5%


def sim_scale(b1, t_entry, side, sd, mode):
    """② 매매 하나를 방식별로 1분봉 위에서 진행. 어느 순간에도 최대 손실이 1R 을 넘지 않게 수량을 잡는다.
    반환: (R, 추가 체결 여부)"""
    after = [b for b in b1 if b[0] >= t_entry]
    if not after or (after[0][0] - t_entry) >= timedelta(minutes=2):
        return None
    e = after[0][1]
    cost, tp = RULE["cost"], RULE["tp"]
    end = t_entry + timedelta(minutes=RULE["hold"])
    stop = e * (1 - side * sd)
    pnl = lambda px, ent: side * (px / ent - 1) - cost
    legs = []     # dict(q, e, tgt, open, r)
    add = None    # dict(px, q, kind)
    if mode == "base":
        legs.append(dict(q=1 / sd, e=e, tgt=e * (1 + side * tp), open=True, r=0.0))
    elif mode == "scale_in":
        q = 1 / (2 * sd - SCALE_IN_GAP)
        legs.append(dict(q=q, e=e, tgt=e * (1 + side * tp), open=True, r=0.0))
        add = dict(px=e * (1 - side * SCALE_IN_GAP), q=q, kind="down")
    elif mode == "pyramid":
        legs.append(dict(q=1 / sd, e=e, tgt=e * (1 + side * tp), open=True, r=0.0))
        add = dict(px=e * (1 + side * PYRAMID_STEP), q=1 / PYRAMID_STEP, kind="up")
    elif mode == "scale_out":
        legs.append(dict(q=0.5 / sd, e=e, tgt=e * (1 + side * SCALE_OUT_TP1), open=True, r=0.0))
        legs.append(dict(q=0.5 / sd, e=e, tgt=e * (1 + side * tp), open=True, r=0.0))
    added = False
    last = None
    for t, o, h, l, c, v in after:
        if t >= end:
            break
        last = c
        adverse = (l if side > 0 else h)
        favor = (h if side > 0 else l)
        # 1) 불리한 쪽: 분할 진입 체결 → 손절
        if add and add["kind"] == "down" and (adverse - add["px"]) * side <= 0:
            legs.append(dict(q=add["q"], e=add["px"], tgt=e * (1 + side * tp), open=True, r=0.0))
            add, added = None, True
        if (adverse - stop) * side <= 0:
            for g in legs:
                if g["open"]:
                    g["r"], g["open"] = g["q"] * pnl(stop, g["e"]), False
            break
        # 2) 유리한 쪽: 불타기 체결. 올린 손절(첫 진입가)은 다음 봉부터 적용
        #    (원래 손절은 이 봉에서 이미 확인했고, 1분 안의 순서는 알 수 없어서)
        if add and add["kind"] == "up" and (favor - add["px"]) * side >= 0:
            legs.append(dict(q=add["q"], e=add["px"], tgt=e * (1 + side * tp), open=True, r=0.0))
            add, added = None, True
            stop = e
        # 3) 익절
        for g in legs:
            if g["open"] and (favor - g["tgt"]) * side >= 0:
                g["r"], g["open"] = g["q"] * pnl(g["tgt"], g["e"]), False
        if not any(g["open"] for g in legs):
            break
    if last is None:
        return None
    for g in legs:
        if g["open"]:
            g["r"], g["open"] = g["q"] * pnl(last, g["e"]), False
    return sum(g["r"] for g in legs), added


def replay_scale(csv_path, days, shift_arg):
    """분할 진입 · 불타기 · 분할 익절을 현재 방식과 같은 ② 신호로 비교"""
    by_day, ds = load_days(csv_path, days, shift_arg)
    half = ds[len(ds) // 2]
    sigs = []
    for d in ds:
        b1 = by_day[d]
        b5 = rth_5m(b1, d)
        vw = vwap_series(b5)
        done = {1: False, -1: False}
        took = False
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if done[side]:
                    continue
                ref = pull_at(b5, vw, i, side)
                if ref is None:
                    continue
                done[side] = True
                te = (datetime(d.year, d.month, d.day, tzinfo=ET) + timedelta(minutes=OPEN_M + b5[i]["m"] + 5)).astimezone(UTC)
                first = [b for b in b1 if b[0] >= te]
                if not first:
                    continue
                sd, raw = stop_dist(first[0][1], ref, side)
                if sd is None:
                    continue
                if track(b1, te, side, sd)[0] != "closed":
                    continue
                sigs.append((d, te, side, sd))
                took = True
                break
            if took:
                break
    modes = [("현재: 한 번에 진입, +3% 익절", "base"),
             (f"분할 진입: 절반 + {SCALE_IN_GAP * 100:g}% 더 불리할 때 절반", "scale_in"),
             (f"불타기: 전량 진입, +{PYRAMID_STEP * 100:g}% 가면 추가", "pyramid"),
             (f"분할 익절: 절반 +{SCALE_OUT_TP1 * 100:g}%, 절반 +3%", "scale_out")]
    print(f"\n  ② 매매 {len(sigs)}회 · 비용 {RULE['cost'] * 100:.2f}% (각 체결분마다) · 어느 순간에도 최대 손실 1R 이하로 수량 조절")
    print("  불타기는 추가할 때 손절을 첫 진입가로 올린다(첫 물량 본전, 추가 물량만 1R 위험, 다음 1분봉부터 적용).")
    print("  그 밖에 봉 안 순서가 애매하면 손절 먼저.\n")
    print(f"  {'방식':<38}{'1회 평균':>9}{'합계':>8}{'앞 절반':>8}{'뒤 절반':>8}{'이긴 비율':>9}{'최악':>7}{'최고':>7}{'t':>6}{'추가 체결':>9}")
    base = None
    for name, mode in modes:
        rs = [(d, sim_scale(by_day[d], te, side, sd, mode)) for d, te, side, sd in sigs]
        rs = [(d, x) for d, x in rs if x]
        R = [x[0] for _, x in rs]
        n = len(R)
        h1 = sum(x[0] for d, x in rs if d < half)
        h2 = sum(x[0] for d, x in rs if d >= half)
        addp = sum(x[1] for _, x in rs) / n if mode in ("scale_in", "pyramid") else float("nan")
        print(f"  {name:<38}{sum(R) / n:>+9.2f}{sum(R):>+8.1f}{h1:>+8.1f}{h2:>+8.1f}{sum(r > 0 for r in R) / n:>9.0%}"
              f"{min(R):>+7.2f}{max(R):>+7.2f}{_t(R):>6.1f}{(f'{addp:.0%}' if addp == addp else '-'):>9}")
        if mode == "base":
            base = R
    print("\n  읽는 법(결과 전에 정함): 현재보다 1회 평균 +0.1R 이상 · 합계도 높고 · 앞·뒤 절반 모두 나으며 ·"
          "\n  최악의 한 번이 현재보다 0.2R 넘게 나빠지지 않을 때만 후보. 3가지를 비교하니 하나쯤은 우연히 좋아 보일 수 있고,"
          "\n  후보가 나와도 새 날짜로 확인한 뒤에 바꾼다.")


def replay_compare(csv_path, days, shift_arg):
    """눌림 봉 시작 시각을 09:45 · 09:50 · 09:55 · 10:00(현재 규칙) 으로 바꿔 1년치 비교"""
    by_day, ds = load_days(csv_path, days, shift_arg)
    base, _ = run_days(by_day, ds, 30)
    base_by = {r["date"]: r for r in base}
    print(f"\n  {len(ds)}일 · 규칙은 모두 같고 '눌림 봉을 몇 시부터 인정하나'만 다름 (익절 +3% · 손절 1.5~2.5% · 2시간 · 하루 1회)\n")
    print(f"  {'눌림 봉 시작':<14}{'매매':>5}{'익절':>7}{'1회 평균':>10}{'합계':>9}   {'10:00 전 신호':>12}{'그 평균':>9}"
          f"{'반대로 했으면':>13}{'t값':>7}")
    rows = []
    for t0 in (15, 20, 25, 30):
        res, skipped = run_days(by_day, ds, t0)
        Rs = [r["R"] for r in res]
        early = [r for r in res if r["m"] < 30]
        eR = [r["R"] for r in early]
        eO = [r["R_opp"] for r in early]
        n = len(res)
        et = f"ET {hhmm(OPEN_M + t0)}"
        line = (f"  {et + (' (현재)' if t0 == 30 else ''):<14}{n:>5}{(sum(r['result'] == '익절' for r in res) / n if n else 0):>7.0%}"
                f"{(sum(Rs) / n if n else 0):>+10.2f}{sum(Rs):>+9.1f}")
        if early:
            line += (f"   {len(early):>12}{sum(eR) / len(early):>+9.2f}"
                     f"{(sum(v for v in eO if not math.isnan(v)) / max(1, sum(not math.isnan(v) for v in eO))):>+13.2f}"
                     f"{_t(eR):>7.1f}")
        print(line)
        rows.append((t0, res, early))
    # 이른 신호가 원래(10:00 이후) 신호를 대신한 날
    print()
    for t0, res, early in rows:
        if t0 == 30 or not early:
            continue
        rep_ = [(r, base_by[r["date"]]) for r in early if r["date"] in base_by]
        new_ = [r for r in early if r["date"] not in base_by]
        a = [r["R"] for r, _ in rep_]
        b = [o["R"] for _, o in rep_]
        msg = f"  ET {hhmm(OPEN_M + t0)} 부터: 이른 신호 {len(early)}회 중 "
        if rep_:
            msg += f"원래 신호를 대신한 날 {len(rep_)}일 (이른 신호 {sum(a) / len(a):+.2f}R vs 원래 신호 {sum(b) / len(b):+.2f}R)"
        if new_:
            msg += f"{', ' if rep_ else ''}원래 매매가 없던 날 새로 생긴 {len(new_)}일 ({sum(r['R'] for r in new_) / len(new_):+.2f}R)"
        print(msg)
    print("\n  읽는 법: '10:00 전 신호'의 평균이 +이고, '반대로 했으면'보다 확실히 높고(t값 2 근처 이상),"
          "\n  원래 신호를 대신한 날에도 원래 신호보다 나아야 시작 시각을 앞당길 근거가 된다.")


# ─────────────────────────────────────────────────────────────
# 실시간
# ─────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser(description="② VWAP 눌림 반등 실시간 모니터")
    ap.add_argument("--risk-usd", type=float, default=30.0, help="1R = 한 번 손절될 때 잃을 금액(달러)")
    ap.add_argument("--fx", type=float, default=1400.0, help="가격이 원화일 때 쓸 환율")
    ap.add_argument("--poll", type=int, default=15, help="몇 초마다 확인할지")
    ap.add_argument("--quiet", action="store_true", help="소리·팝업 끄기")
    ap.add_argument("--shift", type=int, choices=[-1, 0], default=None, help="봉 시각 보정(분). 기본 자동")
    ap.add_argument("--replay", action="store_true", help="받아둔 토스 1분봉으로 지난날 규칙 결과 보기")
    ap.add_argument("--replay-days", type=int, default=0, help="리플레이할 최근 일수(0=전부)")
    ap.add_argument("--replay-compare", action="store_true", help="눌림 봉 시작 시각 09:45~10:00 비교")
    ap.add_argument("--replay-move", action="store_true", help="시가 대비 %% 조건을 바꿔 비교")
    ap.add_argument("--replay-scale", action="store_true", help="분할 진입·불타기·분할 익절 비교")
    ap.add_argument("--replay-short", action="store_true", help="롱은 그대로, 숏의 시가 대비 %% 기준만 바꿔 비교")
    ap.add_argument("--replay-variants", action="store_true", help="진입 방식 변형(3분봉·꼬리·이격·지정가·리테스트) 비교")
    ap.add_argument("--since", default=None, help="이 날짜(YYYY-MM-DD, 미국 거래일) 이후만 리플레이. 예: 2026-09-23 = 규칙 확정 뒤 새 날짜만")
    ap.add_argument("--cost", type=float, default=0.15,
                    help="왕복 비용 %% (수수료 매수+매도 + 슬리피지). 기본 0.15 = 수수료 0.05%%×2 + 손절 체결 밀림 0.05%%")
    ap.add_argument("--start-et", default="10:00", help="눌림 봉을 인정하는 시작 시각(ET). 기본 10:00 (검증된 값)")
    ap.add_argument("--csv", default=str(HERE / "toss_data" / "soxl_lab" / "SOXL_1m.csv"))
    ap.add_argument("--token-cache", default=str(HERE / "toss_data" / ".token_cache.json"))
    ap.add_argument("--base", default="https://openapi.tossinvest.com", help=argparse.SUPPRESS)
    ap.add_argument("--sim-start", default=None, help=argparse.SUPPRESS)     # 테스트: 가상 시계 시작(ET)
    ap.add_argument("--sim-step", type=int, default=60, help=argparse.SUPPRESS)
    args = ap.parse_args()

    hh, mm_ = (int(v) for v in args.start_et.split(":"))
    t0 = hh * 60 + mm_ - OPEN_M
    if t0 < 15 or t0 % 5:
        sys.exit("--start-et 는 09:45 이후, 5분 단위여야 합니다 (조건상 VWAP 위 3봉이 먼저 필요).")
    RULE["t0"] = t0
    RULE["cost"] = args.cost / 100
    global SINCE
    if args.since:
        SINCE = date.fromisoformat(args.since)
    if args.replay_scale:
        run_saved(replay_scale, HERE / "monitor_scale.txt", Path(args.csv), args.replay_days, args.shift)
        return
    if args.replay_short:
        run_saved(replay_short, HERE / "monitor_short.txt", Path(args.csv), args.replay_days, args.shift)
        return
    if args.replay_move:
        run_saved(replay_move, HERE / "monitor_move.txt", Path(args.csv), args.replay_days, args.shift)
        return
    if args.replay_variants:
        run_saved(replay_variants, HERE / "monitor_variants.txt", Path(args.csv), args.replay_days, args.shift)
        return
    if args.replay_compare:
        run_saved(replay_compare, HERE / "monitor_compare.txt", Path(args.csv), args.replay_days, args.shift)
        return
    if args.replay:
        replay(Path(args.csv), args.replay_days, args.shift, HERE / "monitor_replay.csv")
        return

    load_env()
    api = Toss(args.base, args.token_cache)
    api.get_token()
    sim = None
    if args.sim_start:
        sim = datetime.fromisoformat(args.sim_start).replace(tzinfo=ET).astimezone(UTC)
    now = lambda: sim if sim else datetime.now(UTC)
    before = lambda: kst_iso(sim) if sim else None

    soxl, soxs = Feed(api, "SOXL"), Feed(api, "SOXS")
    n0 = now()
    day = n0.astimezone(ET).date()
    if args.shift is not None:
        shift, smsg = args.shift, "직접 지정"
    else:
        shift, smsg = detect_shift_csv(Path(args.csv))
        if shift is None:
            shift, smsg = detect_shift_api(soxl, n0, before)
        else:
            smsg = "수집 데이터 기준 — " + smsg
    open_utc = datetime(day.year, day.month, day.day, 9, 30, tzinfo=ET).astimezone(UTC)
    win_a = (datetime(day.year, day.month, day.day, tzinfo=ET) + timedelta(minutes=OPEN_M + RULE["t0"] + 5)).astimezone(KST)
    win_b = (datetime(day.year, day.month, day.day, 12, 5, tzinfo=ET)).astimezone(KST)
    logp = HERE / "monitor_log.csv"
    nlog, cumR = log_summary(logp)

    print(f"\n{C_BOLD}SOXL ② VWAP 눌림 반등 모니터{C_RESET}   ({platform.system()})")
    print(f"  신호 확인: KST {win_a:%H:%M} ~ {win_b:%H:%M} (5분봉이 끝날 때마다) · 오늘 미국 날짜 {day}")
    print(f"  규칙: 시가 대비 ±2% · VWAP 위(아래) 3봉 · VWAP 0.3% 안 눌림 후 양봉(음봉) · 손절 1.5~2.5% · 익절 +3% · 2시간 · 하루 1회")
    print(f"  봉 시각: {smsg}")
    print(f"  1R = ${args.risk_usd:g}" + (f" · 규칙대로 했다면 누적 {nlog}회 {cumR:+.1f}R" if nlog else ""))
    if nlog and cumR <= -6:
        print(f"{C_RED}  ⚠ 누적 -6R 한도에 닿았습니다. 20일 플랜 규칙상 멈추고 점검할 때입니다.{C_RESET}")
    if day.weekday() >= 5:
        sys.exit("  오늘(미국 날짜)은 주말이라 정규장이 없습니다.")
    print()

    # 전일 종가(SOXS 환산용)
    prev_close = None

    def load_prev_close():
        nonlocal prev_close
        for back in range(1, 6):
            pd_ = day - timedelta(days=back)
            since = datetime(pd_.year, pd_.month, pd_.day, 15, 50, tzinfo=ET).astimezone(UTC)
            soxl.sync(since, before(), max_pages=40)
            cands = [b for b in soxl.bars(shift, now()) if et_min(b[0])[0] < day and OPEN_M <= et_min(b[0])[1] < CLOSE_M]
            if cands:
                prev_close = cands[-1][4]
                return

    done = {1: False, -1: False}
    taken = None            # dict(side, ref, t_entry, sd, ...)
    processed = -1
    unit = None
    risk = args.risk_usd
    last_status = 0.0
    while True:
        t_now = now()
        te = t_now.astimezone(ET)
        mnow = te.hour * 60 + te.minute
        if te.date() != day:
            log("날짜가 바뀌었습니다. 종료합니다.")
            break
        if mnow < OPEN_M + RULE["t0"] - 5 and not taken:
            if time.time() - last_status > 60 or sim:
                log(f"개장(KST {open_utc.astimezone(KST):%H:%M}) 후 신호 시간(KST {win_a:%H:%M})까지 대기 중…", C_DIM)
                last_status = time.time()
            if sim:
                sim += timedelta(seconds=args.sim_step)
            else:
                time.sleep(30)
            continue
        if not soxl.sync(open_utc - timedelta(minutes=5), before()):
            log("캔들을 받지 못했습니다. 다시 시도합니다.", C_DIM)
            time.sleep(10) if not sim else None
            sim = sim + timedelta(seconds=args.sim_step) if sim else sim
            continue
        if prev_close is None:
            load_prev_close()
        b1 = soxl.bars(shift, t_now)
        b5 = rth_5m(b1, day)
        if not b5:
            if mnow > OPEN_M + 60:
                log("오늘 정규장 봉이 없습니다 (휴장일?). 종료합니다.")
                break
        vw = vwap_series(b5)
        px = soxl.last_price()
        if unit is None and px:
            unit = "원" if px > 1000 else "$"
            risk = args.risk_usd * (args.fx if unit == "원" else 1)
        fmt = (lambda v: f"{v:,.0f}원") if unit == "원" else (lambda v: f"${v:,.2f}")

        # 새로 완성된 5분봉마다 규칙 확인
        for i in range(processed + 1, len(b5)):
            processed = i
            if taken:
                continue
            for side in (1, -1):
                if done[side]:
                    continue
                ref = pull_at(b5, vw, i, side)
                if ref is None:
                    continue
                done[side] = True
                t_entry = (datetime(day.year, day.month, day.day, tzinfo=ET) + timedelta(minutes=OPEN_M + b5[i]["m"] + 5)
                           ).astimezone(UTC)
                e_est = px or b5[i]["c"]
                sd, raw_sd = stop_dist(e_est, ref, side)
                nm = "롱 (SOXL 매수)" if side > 0 else "숏 (SOXS 매수)"
                sig_kst = t_entry.astimezone(KST).strftime("%H:%M")
                if t_now - t_entry > timedelta(minutes=3):
                    # 모니터를 켜기 전에 이미 지나간 신호: 지금 사라는 알림 대신 규칙상 기록만
                    fb = [b for b in b1 if b[0] >= t_entry]
                    e_rule = fb[0][1] if fb else b5[i]["c"]
                    sd_r, raw_r = stop_dist(e_rule, ref, side)
                    if sd_r is None:
                        notify(f"② {nm} 지난 신호 — 패스 (KST {sig_kst})",
                               f"모니터를 켜기 전에 난 신호였고, 손절 거리 {raw_r * 100:.1f}% 가 2.5% 를 넘어 규칙상 패스였습니다.",
                               big=False, quiet=args.quiet)
                        log_row(logp, dict(date_et=str(day), signal_kst=sig_kst, side=nm, status="지난 신호 패스(손절>2.5%)",
                                           ref=round(ref, 4), stop_pct=round(raw_r * 100, 2)))
                        continue
                    stop_r, tgt_r = e_rule * (1 - side * sd_r), e_rule * (1 + side * RULE["tp"])
                    st_, e_, R_, tx_, why_ = track(b1, t_entry, side, sd_r, t_now)
                    state = (f"규칙상 이미 {why_} ({R_:+.2f}R, KST {tx_.astimezone(KST):%H:%M})" if st_ == "closed"
                             else "규칙상 아직 진행 중 — 결과가 나오면 기록용으로 알려드립니다")
                    notify(f"② {nm} 지난 신호 (KST {sig_kst}, 모니터 켜기 전)",
                           "\n".join([f"규칙 진입가 {fmt(e_rule)} · 손절 {fmt(stop_r)} ({-side * sd_r * 100:+.1f}%)"
                                      f" · 익절 {fmt(tgt_r)} ({side * RULE['tp'] * 100:+.0f}%)",
                                      state,
                                      "진입 시점이 지났으니 지금 따라 들어가지 마세요. 오늘 하루 1회는 이 신호로 끝난 것으로 봅니다.",
                                      "이미 이 신호로 들어가 있다면 걸어둔 손절·익절을 그대로 두세요.",
                                      "기록장에는 '② 신호 있음 · 매매 안 함'으로 적어 두세요."]),
                           big=False, quiet=args.quiet)
                    taken = dict(side=side, ref=ref, t_entry=t_entry, sd=sd_r, nm=nm, closed=st_ == "closed", late=True)
                    log_row(logp, dict(date_et=str(day), signal_kst=sig_kst, side=nm, status="지난 신호(켜기 전)",
                                       ref=round(ref, 4), entry_est=round(e_rule, 4), stop_est=round(stop_r, 4),
                                       target_est=round(tgt_r, 4), stop_pct=round(sd_r * 100, 2)))
                    if st_ == "closed":
                        ex_ = tx_.astimezone(KST).strftime("%H:%M")
                        log_update(logp, str(day), entry_rule=round(e_, 4), exit_kst=ex_, exit_reason=why_, R_rule=round(R_, 3))
                    break
                if sd is None:
                    notify(f"② {nm} 신호 — 패스", f"눌림 봉 기준 손절 거리 {raw_sd * 100:.1f}% 가 2.5% 를 넘어 이 신호는 넘깁니다.\n"
                                                   f"(이 방향은 오늘 끝. 반대 방향 신호는 계속 봅니다)", big=False, quiet=args.quiet)
                    log_row(logp, dict(date_et=str(day), signal_kst=sig_kst, side=nm, status="패스(손절>2.5%)",
                                       ref=round(ref, 4), stop_pct=round(raw_sd * 100, 2)))
                    continue
                stop = e_est * (1 - side * sd)
                tgt = e_est * (1 + side * RULE["tp"])
                end_kst = (t_entry + timedelta(minutes=RULE["hold"])).astimezone(KST).strftime("%H:%M")
                widen = " (1.5% 로 넓힘)" if raw_sd < RULE["smin"] else ""
                lines = [f"SOXL 기준가 {fmt(e_est)} · VWAP {fmt(vw[i])}",
                         f"손절 {fmt(stop)} ({-side * sd * 100:+.1f}%){widen} · 눌림 봉 {'저점' if side > 0 else '고점'} {fmt(ref)}",
                         f"익절 {fmt(tgt)} ({side * RULE['tp'] * 100:+.0f}%)"]
                if side > 0:
                    qty = risk / (e_est - stop)
                    lines.append(f"수량 약 {math.floor(qty)}주 (≈{fmt(qty * e_est)}, 1R = {fmt(risk)})")
                else:
                    soxs.sync(t_now - timedelta(minutes=10), before(), max_pages=2)
                    s_now = soxs.last_price()
                    if s_now and prev_close:
                        conv = lambda p: s_now * (2 - p / prev_close) / (2 - e_est / prev_close)
                        s_stop, s_tgt = conv(stop), conv(tgt)
                        qty = risk / max(s_now - s_stop, 1e-9)
                        lines.append(f"▶ SOXS 매수 {fmt(s_now)} · 손절 {fmt(s_stop)} ({(s_stop / s_now - 1) * 100:+.1f}%)"
                                     f" · 익절 {fmt(s_tgt)} ({(s_tgt / s_now - 1) * 100:+.1f}%)")
                        lines.append(f"수량 약 {math.floor(qty)}주 (≈{fmt(qty * s_now)}, 1R = {fmt(risk)})")
                    else:
                        lines.append("SOXS 가격을 못 받았습니다 — SOXS 는 손절·익절 %를 위와 같게 잡으세요")
                if side > 0:
                    lines.append(f"진입: 지금 SOXL 시장가 매수 · 체결가가 다르면 익절 = 체결가 +3% · 청산 시한 KST {end_kst}")
                else:
                    lines.append(f"진입: 지금 SOXS 시장가 매수 · 체결가가 다르면 SOXS 손절·익절도 위 %만큼 다시 계산 · "
                                 f"청산 시한 KST {end_kst}")
                notify(f"② {nm} 신호  KST {sig_kst}", "\n".join(lines), big=True, quiet=args.quiet,
                       speak="롱 신호" if side > 0 else "숏 신호, 속스 매수")
                taken = dict(side=side, ref=ref, t_entry=t_entry, sd=sd, nm=nm, closed=False)
                log_row(logp, dict(date_et=str(day), signal_kst=sig_kst, side=nm, status="신호", ref=round(ref, 4),
                                   entry_est=round(e_est, 4), stop_est=round(stop, 4), target_est=round(tgt, 4),
                                   stop_pct=round(sd * 100, 2)))
                break

        # 규칙 매매 추적 (실제 체결과 무관하게 '규칙대로 했다면')
        if taken and not taken["closed"]:
            e_first = [b for b in b1 if b[0] >= taken["t_entry"]]
            if e_first:
                sd = stop_dist(e_first[0][1], taken["ref"], taken["side"])[0] or taken["sd"]
                taken["sd"] = sd
            st, e, R_, tx, why = track(b1, taken["t_entry"], taken["side"], taken["sd"], t_now)
            if st == "closed":
                taken["closed"] = True
                ex = tx.astimezone(KST).strftime("%H:%M")
                if taken.get("late"):
                    notify(f"② 지난 신호의 규칙상 결과: {why}", f"KST {ex} · 규칙 진입가 {fmt(e)} · 결과 {R_:+.2f}R\n"
                                                           f"진입하지 않은 신호라 기록용입니다.", big=False, quiet=args.quiet)
                else:
                    notify(f"② 규칙상 청산: {why}", f"KST {ex} · 규칙 진입가 {fmt(e)} · 결과 {R_:+.2f}R\n"
                                                 f"실제 주문도 청산됐는지 확인하세요.", big=True, quiet=args.quiet,
                           speak=f"{why}")
                log_update(logp, str(day), entry_rule=round(e, 4), exit_kst=ex, exit_reason=why, R_rule=round(R_, 3))
                n2, c2 = log_summary(logp)
                log(f"규칙대로 했다면 누적 {n2}회 {c2:+.1f}R", C_GRN)
                break

        # 상태 줄
        if b5 and (time.time() - last_status > 55 or sim):
            last_status = time.time()
            chg = b5[-1]["c"] / b5[0]["o"] - 1
            st = ("지난 신호 기록 중(진입 안 함)" if taken.get("late") else "보유 중(규칙 추적)") if taken else "신호 대기"
            for side, nm in ((1, "롱"), (-1, "숏")):
                if not taken and not done[side]:
                    a = armed(b5, vw, side)
                    if a is not None:
                        st = f"{nm} 준비 — VWAP 까지 {a[0] * 100:.1f}%"
                        if a[1] > 0.002:
                            st += (f" (VWAP 이 시가 {'+' if side > 0 else '-'}2%선 {fmt(a[2])} 보다 {a[1] * 100:.1f}% 안쪽이라 "
                                   f"{'아랫' if side > 0 else '윗'}꼬리 {a[1] * 100:.1f}% 넘는 봉만 신호)")
            log(f"SOXL {fmt(px or b5[-1]['c'])}  시가 대비 {chg * 100:+.1f}%  VWAP {fmt(vw[-1])}  · {st}",
                C_RED if chg > 0 else C_BLUE)

        if not taken and mnow >= OPEN_M + RULE["t1"] + 10:
            log("오늘 신호 시간이 끝났습니다. 신호 없음 — 쉬는 날도 규칙을 지킨 날입니다.")
            break
        if sim:
            sim += timedelta(seconds=args.sim_step)
        else:
            time.sleep(max(5, args.poll))
    if not sim and not args.quiet:
        try:
            input("\nEnter 를 누르면 창이 닫힙니다.")
        except EOFError:
            pass


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n중지했습니다.")
