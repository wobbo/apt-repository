#!/usr/bin/env python3
"""Generate simple directory indexes without changing the homepage."""
from pathlib import Path
from html import escape
from urllib.parse import quote
from datetime import datetime, timezone
import subprocess
import shutil

root = Path("public")
shutil.copyfile("index.html", root / "index.html")
(root / "ubuntu").mkdir(exist_ok=True)
for channel in ("stable", "testing"):
    for arch in ("all", "amd64", "arm64"):
        (root / "debian" / "trixie" / channel / arch).mkdir(parents=True, exist_ok=True)
    for deb in (root / "pool" / channel).glob("*.deb"):
        arch = subprocess.check_output(["dpkg-deb", "-f", str(deb), "Architecture"], text=True).strip()
        if arch not in ("all", "amd64", "arm64"):
            raise ValueError(f"Unsupported architecture: {arch}")
        target = root / "debian" / "trixie" / channel / arch / deb.name
        shutil.copy2(deb, target)

for suite in ("noble", "resolute"):
    for channel in ("stable", "testing"):
        for arch in ("all", "arm64", "amd64"):
            (root / "ubuntu" / suite / channel / arch).mkdir(parents=True, exist_ok=True)
        for deb in (root / "pool" / "ubuntu" / suite / channel).glob("*.deb"):
            arch = subprocess.check_output(["dpkg-deb", "-f", str(deb), "Architecture"], text=True).strip()
            shutil.copy2(deb, root / "ubuntu" / suite / channel / arch / deb.name)

for directory in sorted(root.rglob("*")):
    if not directory.is_dir():
        continue
    location = "/" + directory.relative_to(root).as_posix() + "/"
    title = "Index of " + escape(location)
    rows = ['<tr><td><a href="../">Parent Directory</a></td><td></td><td>-</td></tr>']
    for entry in sorted(directory.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        if entry.name == "index.html":
            continue
        suffix = "/" if entry.is_dir() else ""
        name = escape(entry.name + suffix)
        href = quote(entry.name, safe="") + suffix
        modified = datetime.fromtimestamp(entry.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d %H:%M")
        size = "-" if entry.is_dir() else str(entry.stat().st_size)
        rows.append(f'<tr><td><a href="{href}">{name}</a></td><td>{modified}</td><td>{size}</td></tr>')
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title></head>
<body><h1>{title}</h1><hr>
<table cellpadding="4"><thead><tr><th align="left">Name</th><th align="left">Last modified (UTC)</th><th align="left">Size (bytes)</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table><hr></body></html>
'''
    (directory / "index.html").write_text(page, encoding="utf-8")
