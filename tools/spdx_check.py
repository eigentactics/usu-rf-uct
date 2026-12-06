#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier-1 licence-metadata check (stdlib only; `reuse lint` is the fuller external check).

Every tracked regular file (symlinks excluded) must either carry SPDX-FileCopyrightText and
SPDX-License-Identifier tags in its own leading comment, or match a path glob of an
[[annotations]] table in REUSE.toml. Every licence identifier used must have its text in
LICENSES/<id>.txt, and each file in NOTICE.d/espressif-derived.txt must also carry Espressif's
copyright line.

usage: tools/spdx_check.py [ROOT]      (exit 1 and a list on any problem)
"""
import re
import subprocess
import sys
from pathlib import Path

# A tag in the file's own leading comment, not one inside a string the file emits.
TAG = re.compile(r"(?m)^[ \t]*(?:#|//|/?\*|<!--|;)?[ \t]*SPDX-(License-Identifier|FileCopyrightText):[ \t]*(\S.*?)[ \t]*(?:-->|\*/)?$")
HEAD = 1500


def tracked(root):
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True).stdout
    return [p for p in out.decode().split("\0") if p]


def reuse_annotations(root):
    """[(globs, licence)] from REUSE.toml (only the subset this repository uses: path = [..] and the licence)."""
    text = (root / "REUSE.toml").read_text()
    rows = []
    for block in text.split("[[annotations]]")[1:]:
        globs = re.findall(r'"([^"]+)"', re.search(r"(?ms)^path = \[(.*?)\]", block).group(1))
        lic = re.search(r'(?m)^SPDX-License-Identifier = "([^"]+)"', block).group(1)
        assert re.search(r'(?m)^SPDX-FileCopyrightText = "', block), "annotation without copyright"
        rows.append((globs, lic))
    return rows


def matches(path, glob):
    # REUSE globs: '**' crosses directories, '*' does not
    rx = re.escape(glob).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
    return re.fullmatch(rx, path) is not None


def check(root):
    problems, used = [], set()
    annotations = reuse_annotations(root)
    for rel in tracked(root):
        path = root / rel
        if path.is_symlink() or not path.is_file() or rel.startswith("LICENSES/"):  # licence texts (REUSE 3.3)
            continue
        head = path.read_bytes()[:HEAD].decode("utf-8", "replace")
        tags = TAG.findall(head)
        lics = [v for k, v in tags if k == "License-Identifier"]
        cprs = [v for k, v in tags if k == "FileCopyrightText"]
        covered = [lic for globs, lic in annotations if any(matches(rel, g) for g in globs)]
        if lics and cprs:
            used.update(lics)
        elif covered:
            used.update(covered)
        else:
            problems.append(f"{rel}: no SPDX header and no REUSE.toml annotation")
    for lic in sorted(used):
        for part in re.split(r"\s+(?:AND|OR|WITH)\s+|[()]", lic):
            if part and not (root / "LICENSES" / f"{part}.txt").is_file():
                problems.append(f"LICENSES/{part}.txt missing (used by an SPDX tag)")
    derived = root / "NOTICE.d" / "espressif-derived.txt"
    for rel in [l.strip() for l in derived.read_text().splitlines() if l.strip() and not l.startswith("#")]:
        p = root / rel
        if not p.is_file() or "SPDX-FileCopyrightText: Espressif Systems" not in p.read_text(errors="replace")[:HEAD]:
            problems.append(f"{rel}: listed as Espressif-derived but has no Espressif copyright line")
    return problems, used


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent).resolve()
    problems, used = check(root)
    for p in sorted(set(problems)):
        print(p)
    print(f"spdx_check: {len(tracked(root))} tracked paths, licences {', '.join(sorted(used))}; {len(set(problems))} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
