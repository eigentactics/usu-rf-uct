#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Write the source-release manifest: every tracked path's digest, plus the pins.

The manifest is plain text, one line per tracked path in `git ls-files` order:

    <sha256 of the file bytes>  <mode>  <path>            regular files
    symlink  120000  <path> -> <target>                   symlinks

followed by a "# pins" section: the commit and tree it was made from, the ESP-IDF lock
(sdk/esp-idf.lock), the digests of the pinned archive lists and of the Python requirement
files. Sign the file you write (docs/RELEASE.md), for example

    tools/release_manifest.py --out local/release/usu-rf-uct-vX.Y.manifest
    gpg --armor --detach-sign local/release/usu-rf-uct-vX.Y.manifest

usage: tools/release_manifest.py [--out FILE] [--allow-dirty]
Refuses a tree with uncommitted changes to tracked files unless --allow-dirty.
"""
import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PINS = ["sdk/esp-idf.lock", "sdk/c3-radio-archives.sha256", "sdk/diagnostic-archives.sha256",
        "sdk/s3-archives.sha256", "oracle/xtensa/oracle-proto/inputs.sha256", "requirements.txt",
        "requirements-optional.txt", "pyproject.toml", "oracle/case-manifest.json"]


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(allow_dirty=False):
    if git("status", "--porcelain", "--untracked-files=no").strip() and not allow_dirty:
        raise SystemExit("tracked files have uncommitted changes; commit first (or --allow-dirty for a dry run)")
    lines = []
    for entry in git("ls-files", "-s", "-z").decode().split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        mode = meta.split()[0]
        p = ROOT / path
        if mode == "120000":
            lines.append(f"symlink  {mode}  {path} -> {os.readlink(p)}")
        elif mode == "160000":
            lines.append(f"submodule  {mode}  {path} {meta.split()[1]}")
        else:
            lines.append(f"{sha256(p)}  {mode}  {path}")
    lines.append("# pins")
    lines.append(f"commit {git('rev-parse', 'HEAD').decode().strip()}")
    lines.append(f"tree {git('rev-parse', 'HEAD^{tree}').decode().strip()}")
    for rel in PINS:
        if (ROOT / rel).is_file():
            lines.append(f"pin {sha256(ROOT / rel)}  {rel}")
    for row in (ROOT / "sdk/esp-idf.lock").read_text().splitlines():
        if row.strip() and not row.startswith("#"):
            lines.append("esp-idf " + " ".join(row.split()))
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--allow-dirty", action="store_true")
    a = ap.parse_args()
    text = manifest(a.allow_dirty)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
        print(f"wrote {a.out} ({text.count(chr(10))} lines, sha256 {hashlib.sha256(text.encode()).hexdigest()})")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
