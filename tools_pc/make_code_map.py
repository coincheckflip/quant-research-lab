# -*- coding: utf-8 -*-
"""make_code_map.py — 큰 파일들의 구조 지도(CODE_MAP.md)를 자동으로 만든다. 코드는 읽기만 하고 바꾸지 않는다.
실행: python make_code_map.py   (코드를 고친 날 한 번 다시 돌리면 줄 번호가 새로 맞춰진다)"""
import ast, re, sys
from pathlib import Path
from datetime import date

HERE = Path(__file__).resolve().parent
PY = ["soxl_monitor.py", "soxl_lab.py", "dashboard_server.py"]
PS = ["continue_research.ps1"]

def first_line(s):
    for ln in (s or "").strip().splitlines():
        ln = ln.strip()
        if ln: return ln[:70]
    return ""

def py_map(path):
    src = path.read_text(encoding="utf-8", errors="replace")
    lines = src.splitlines()
    tree = ast.parse(src)
    out = [f"## {path.name}  ({len(lines)}줄, {path.stat().st_size//1024}KB)"]
    doc = first_line(ast.get_docstring(tree))
    if doc: out.append(f"_{doc}_")
    # 구역 제목: ─── 줄 바로 아래 주석
    sec = []
    for i, ln in enumerate(lines):
        if re.match(r"\s*#\s*[─━═=\-]{8,}", ln) and i+1 < len(lines):
            m = re.match(r"\s*#\s*(.+)", lines[i+1])
            if m and not re.match(r"[─━═=\-]{8,}", m.group(1)):
                sec.append((i+2, m.group(1).strip()[:60]))
    items = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            d = first_line(ast.get_docstring(n))
            if not d and n.lineno >= 2:
                prev = lines[n.lineno-2].strip()
                if prev.startswith("#") and not re.match(r"#\s*[─━═=\-]{3,}", prev): d = prev.lstrip("# ").strip()[:70]
            kind = "class " if isinstance(n, ast.ClassDef) else ""
            items.append((n.lineno, f"{n.lineno}-{n.end_lineno}", f"`{kind}{n.name}`", d))
    for ln, t in sec: items.append((ln, f"{ln}~", f"**[구역] {t}**", ""))
    items.sort(key=lambda x: x[0])
    out.append("| 줄 | 이름 | 설명 |\n|---|---|---|")
    for _, rng, name, d in items:
        out.append(f"| {rng} | {name} | {d} |")
    return "\n".join(out)

def ps_map(path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = [f"## {path.name}  ({len(lines)}줄, {path.stat().st_size//1024}KB)"]
    here = None
    for i, ln in enumerate(lines, 1):
        if re.match(r"\$\w+\s*=\s*@['\"]\s*$", ln): here = i
        elif here and re.match(r"['\"]@\s*$", ln):
            out.append(f"- **{here}-{i}: 통째로 들어 있는 문자열 덩어리 (실행 로직 아님 — 읽을 필요 없음)**"); here = None
        elif not here and (re.match(r"function\s+\w+", ln) or re.match(r"#\s*──", ln)):
            out.append(f"- {i}: {ln.strip()[:70]}")
    return "\n".join(out)

parts = ["# CODE_MAP — 큰 파일 구조 지도",
 f"자동 생성({date.today()}) · `python make_code_map.py` 로 갱신. **큰 파일은 통째로 읽지 말고, 여기서 줄 범위를 찾아 그 부분만 읽는다.**",
 ""]
for f in PY:
    p = HERE / f
    if p.exists(): parts += [py_map(p), ""]
for f in PS:
    p = HERE / f
    if p.exists(): parts += [ps_map(p), ""]
(HERE / "CODE_MAP.md").write_text("\n".join(parts), encoding="utf-8")
print("CODE_MAP.md", (HERE / "CODE_MAP.md").stat().st_size, "bytes")
