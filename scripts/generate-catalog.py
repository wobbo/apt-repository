#!/usr/bin/env python3
"""Generate the public catalog from the signed repository's package files."""
from pathlib import Path
from html import escape
from urllib.parse import quote
import subprocess

root = Path("public")
parts = ['''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Wobbo APT Repository</title>
<style>
:root{color-scheme:light dark;font:16px system-ui;--muted:GrayText}
body{max-width:920px;margin:48px auto;padding:0 20px;line-height:1.55}
h1{margin-bottom:0} h2{margin-top:32px} .muted{color:var(--muted)}
a{color:LinkText} table{width:100%;border-collapse:collapse;text-align:left}
th,td{padding:12px 8px;border-bottom:1px solid #8885;overflow-wrap:anywhere}
pre{padding:16px;background:#8882;border-radius:8px;overflow:auto;font-size:13px}
nav a{margin-right:16px} section{margin-bottom:28px}
.table{overflow-x:auto} footer{border-top:1px solid #8885;padding-top:20px;margin-top:40px}
</style>
<h1>Wobbo APT Repository</h1>
<p class="muted">Debian 13 Trixie · ARM64 and AMD64</p>
<nav><a href="#stable">Stable</a><a href="#testing">Testing</a><a href="#setup">APT setup</a><a href="https://github.com/wobbo/apt-repository">GitHub</a></nav>
<h2>Debian 13 (Trixie)</h2>''']
for channel in ("stable", "testing"):
    files = sorted((root / "pool" / channel).glob("*.deb"))
    parts.append(f'<section id="{channel}"><h3>{channel.title()} ({len(files)})</h3>')
    parts.append('<p class="muted">' + ("Production releases." if channel == "stable" else "Experimental, alpha, beta and release candidates. Disabled by default.") + '</p>')
    if not files:
        parts.append("<p>No packages available yet.</p></section>")
        continue
    parts.append('<div class="table"><table><thead><tr><th>Package</th><th>Version</th><th>Architecture</th><th>Download</th></tr></thead><tbody>')
    for deb in files:
        def field(name):
            return escape(subprocess.check_output(["dpkg-deb", "-f", str(deb), name], text=True).strip())
        url = quote(deb.relative_to(root).as_posix(), safe="/")
        size = deb.stat().st_size / (1024 * 1024)
        parts.append(f'<tr><td>{field("Package")}</td><td>{field("Version")}</td><td>{field("Architecture")}</td><td><a href="{url}">.deb ({size:.2f} MiB)</a></td></tr>')
    parts.append("</tbody></table></div></section>")
setup = """sudo install -d -m 0755 /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/wobbo-archive-keyring.asc https://apt.wobbo.org/wobbo-archive-keyring.asc
for channel in stable testing; do
    enabled=no
    if [ "$channel" = stable ]; then enabled=yes; fi
    sudo tee "/etc/apt/sources.list.d/wobbo-${channel}.sources" >/dev/null <<EOF
Types: deb
URIs: https://apt.wobbo.org/
Suites: trixie
Components: ${channel}
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/wobbo-archive-keyring.asc
Enabled: ${enabled}
EOF
done
sudo apt update"""
parts.append('<section id="setup"><h2>APT setup</h2><p>For Debian 13 Trixie and Raspberry Pi OS based on Trixie. Stable is enabled; Testing is disabled. Run on a new installation using Bash.</p><p><a href="wobbo-archive-keyring.asc">Public signing key</a><br>Fingerprint: <code>0B1FB5A8F83AF6DE9C08F22DEA30624AE5717AFB</code></p><pre>'+escape(setup)+'</pre><p>Example: <code>sudo apt install desktop-settings</code></p><p>Updates are available through APT and GNOME Software.</p></section><footer>Wobbo · <a href="https://github.com/wobbo">Source projects</a></footer></html>')
(root / "index.html").write_text("\n".join(parts), encoding="utf-8")
