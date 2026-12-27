#!/usr/bin/env python3
"""Copy pinned Parts Desk records into a private build tree and write plugin.tgz."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parents[1] / "service"
PINNED = {
    "catalog.py": "8bb4faee8518306bfe3c16598c5dc5370dfdd91bd67ef3c65d7e4e9bf0b12cfd",
    "dataset.json": "fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6",
}
PLUGIN_FILES = ("plugin.json", "main.py", "quote_check.py", "README.md")
OWNED_NAMES = PLUGIN_FILES + ("catalog.py", "dataset.json", "ATTRIBUTION.txt")
COMMIT = "84c12216ae555a7fc4cd4aadfb8b75cf9b08fb42"
TREE = "49926817764b1afbf572c59bcff7753b425726f5"
DEFAULT_OUT = HERE / ".build"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def attribution() -> str:
    return (
        "Parts Desk public records\n"
        "Repository: https://github.com/epistemedeus/parts-desk\n"
        f"Commit: {COMMIT}\n"
        f"Tree: {TREE}\n"
        "Files reused unchanged:\n"
        f"  service/catalog.py  sha256 {PINNED['catalog.py']}\n"
        f"  service/dataset.json sha256 {PINNED['dataset.json']}\n"
        "Dated: 2026-12-26\n"
        "\n"
        "The builder copies the pinned service/catalog.py and\n"
        "service/dataset.json bytes into the install tree.\n"
        "quote_check.py compares a public label and quoted line fields\n"
        "against those records.\n"
    )


def _write_owned(plugin: Path) -> None:
    plugin.mkdir(parents=True, exist_ok=True)
    for name in PLUGIN_FILES:
        (plugin / name).write_bytes((HERE / name).read_bytes())
    for name, expected in PINNED.items():
        source = SERVICE / name
        digest = sha256(source)
        if digest != expected:
            raise SystemExit(f"{source} sha256 {digest} != {expected}")
        (plugin / name).write_bytes(source.read_bytes())
        copied = sha256(plugin / name)
        if copied != expected:
            raise SystemExit(f"copied {name} sha256 {copied} != {expected}")
    (plugin / "ATTRIBUTION.txt").write_text(attribution(), encoding="utf-8")


def stage(dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    plugin = dest / "parts-quote-check"
    extras = []
    if plugin.exists():
        extras = [path.name for path in plugin.iterdir() if path.name not in OWNED_NAMES]
    if extras:
        plugin = dest / "parts-quote-check-build"
    _write_owned(plugin)
    return plugin


def write_tgz(plugin: Path, archive: Path) -> None:
    archive.parent.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        members = [plugin, *sorted(plugin.rglob("*"))]
        for path in members:
            arcname = str(Path("parts-quote-check") / path.relative_to(plugin)) if path != plugin else "parts-quote-check"
            info = tarfile.TarInfo(name=arcname)
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mtime = 0
            if path.is_dir():
                info.type = tarfile.DIRTYPE
                info.mode = 0o755
                tar.addfile(info)
            elif path.is_file() and path.name in OWNED_NAMES:
                data = path.read_bytes()
                info.type = tarfile.REGTYPE
                info.mode = 0o644
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
    raw = buffer.getvalue()
    with archive.open("wb") as handle:
        with gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0, compresslevel=9) as gz:
            gz.write(raw)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the parts quote check plugin.")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Private build directory")
    args = parser.parse_args()
    dist = Path(args.out).expanduser().resolve()
    plugin = stage(dist)
    archive = dist / "plugin.tgz"
    write_tgz(plugin, archive)
    print(plugin)
    print(archive)
    print("plugin.tgz", archive.stat().st_size, sha256(archive))


if __name__ == "__main__":
    main()
