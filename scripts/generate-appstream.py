#!/usr/bin/env python3
"""Build Debian DEP-11 metadata with the distribution AppStream generator."""
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys

root = Path("public").resolve()
suite_name = sys.argv[1] if len(sys.argv) > 1 else "trixie"
architectures = sys.argv[2:] or ["arm64", "amd64"]
suite = root / "dists" / suite_name
pool = root / "pool" if suite_name == "trixie" else root / "pool" / "ubuntu" / suite_name
channels = [c for c in ("stable", "testing") if any((pool / c).glob("*.deb"))]
if not channels:
    raise SystemExit("No packages to index")

with tempfile.TemporaryDirectory(prefix="wobbo-appstream-") as directory:
    work = Path(directory)
    config = {
        "ProjectName": "Wobbo",
        "ArchiveRoot": str(root) + "/",
        "MediaBaseUrl": "https://apt.wobbo.org/appstream/media",
        "Backend": "debian",
        "MetadataType": "YAML",
        "Suites": {suite_name: {"sections": channels, "architectures": architectures}},
        "Icons": {
            "64x64": {"cached": True, "remote": False},
            "128x128": {"cached": True, "remote": True}
        }
    }
    (work / "asgen-config.json").write_text(json.dumps(config), encoding="utf-8")
    subprocess.run(["appstream-generator", "process", suite_name], cwd=work, check=True)
    for channel in channels:
        source = work / "export/data" / suite_name / channel
        target = suite / channel / "dep11"
        target.mkdir(parents=True, exist_ok=True)
        for file in source.iterdir():
            if file.is_file() and (file.name.startswith("Components-") or file.name.startswith("icons-")):
                shutil.copy2(file, target / file.name)
        # APT checks the uncompressed MetaKey in Release before choosing
        # a compressed download. Include both forms in the signed manifest.
        for compressed in target.glob("*.gz"):
            with gzip.open(compressed, "rb") as src:
                with compressed.with_suffix("").open("wb") as dst:
                    shutil.copyfileobj(src, dst)
        for arch in architectures:
            catalog = target / f"Components-{arch}.yml.gz"
            if not catalog.is_file():
                # An architecture without packages may have no catalog.
                if (suite / channel / f"binary-{arch}" / "Packages").stat().st_size == 0:
                    continue
                raise RuntimeError(f"Missing AppStream catalog: {catalog}")
            with gzip.open(catalog, "rt", encoding="utf-8") as stream:
                text = stream.read()
            if suite_name == "trixie" and channel == "stable" and any((pool / "stable").glob("desktop-settings*.deb")):
                if "org.wobbo.DesktopSettings" not in text or "desktop-settings" not in text:
                    raise RuntimeError(f"Desktop Settings missing from {catalog}")
            print(f"Generated {catalog.relative_to(root)}")
    media = work / "export/media"
    if media.is_dir():
        shutil.copytree(media, root / "appstream/media", dirs_exist_ok=True)
