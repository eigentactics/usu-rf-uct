#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fail if the tree carries private data or vendor bytes.

usage: tools/privacy_check.py [ROOT] [--verbose] [--hash TERM ...]

Exit status 1 on any finding. Findings print path:line:CATEGORY:masked-context and never
the matched secret itself. Categories are described in tools/privacy_rules.py; the
vendor-bytes categories are:

  VENDOR-FILE    object, archive, image or capture files (.elf .bin .a .o .pcap ...) and
                 any other binary file outside the allow-list of documentation images
  HEX-BLOB       a run of 96 or more hex digits (a SHA-256 is 64), or 24+ hex byte pairs
  DISASSEMBLY    objdump-style listing lines
  DATA-TABLE     a file outside the Espressif-attributed list with 8 or more lines of 8 or
                 more numeric literals (transcribed .rodata)
  ATTRIBUTION    a listed Espressif-derived file without its SPDX/attribution header

Exceptions: tools/privacy_allow.txt, one per line:
  <path glob>\t<CATEGORY>\t<line regex>\t<reason>
Espressif-derived files: NOTICE.d/espressif-derived.txt (one path per line).

Run it locally with tools/check.sh or the pre-commit hook in tools/git-hooks/.
"""
import fnmatch
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import privacy_rules as R  # noqa: E402

BINARY_EXT = {".elf", ".bin", ".a", ".o", ".so", ".obj", ".pcap", ".pcapng", ".gz", ".xz", ".zst", ".zip",
              ".tar", ".7z", ".hex", ".img", ".map", ".dump", ".lib", ".dll", ".exe"}
BINARY_OK = {".png", ".svg", ".jpg", ".jpeg", ".webp", ".ico"}
HEX_RUN = re.compile(r"[0-9a-fA-F]{96,}")
HEX_PAIRS = re.compile(r"(?:\b[0-9a-fA-F]{2}[ ,:]){24,}")
OBJDUMP = re.compile(r"^\s*[0-9a-f]{6,8}:\s+(?:[0-9a-f]{4}\s?){1,2}\s+[a-z][a-z0-9.]*\s")
NUM = re.compile(r"\b(?:0x[0-9a-fA-F]+|\d+)[uUlL]*\b")
TABLE_EXT = {".c", ".h", ".s", ".ld", ".lf", ".inc"}   # where transcribed .rodata would live
SPDX_ESP = "SPDX-FileCopyrightText: Espressif Systems"


def load_allow(root):
    rules = []
    p = root / "tools" / "privacy_allow.txt"
    if p.exists():
        for n, line in enumerate(p.read_text().splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) != 4 or not parts[3].strip():
                sys.exit(f"{p}:{n}: need 4 tab-separated fields with a reason")
            rules.append((parts[0], parts[1], re.compile(parts[2])))
    return rules


def allowed(rules, rel, cat, line):
    return any(fnmatch.fnmatch(rel, g) and (c == cat or c == "*") and rx.search(line) for g, c, rx in rules)


def tracked_files(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others",
                              "--exclude-standard"], capture_output=True, check=True).stdout
        return sorted({p for p in out.decode().split("\0") if p})
    except (subprocess.CalledProcessError, FileNotFoundError):
        res = []
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in (".git", "__pycache__", "build")]
            res += [os.path.relpath(os.path.join(dp, f), root) for f in fn]
        return sorted(res)


def main(argv):
    if "--hash" in argv:
        for t in argv[argv.index("--hash") + 1:]:
            print(R.digest(t), t.lower() if "--show" in argv else "")
        return 0
    verbose = "--verbose" in argv
    if not R.DENY_LIST_LOADED:
        print(f"privacy: DENY-TOKEN rule skipped (no private deny list at {R.DENY_FILE}); "
              "it is enforced where the maintainer stages and pushes")
    args = [a for a in argv if not a.startswith("--")]
    root = Path(args[0] if args else Path(__file__).resolve().parents[1]).resolve()
    rules = load_allow(root)
    derived_list = root / "NOTICE.d" / "espressif-derived.txt"
    derived = set()
    if derived_list.exists():
        derived = {l.strip() for l in derived_list.read_text().splitlines() if l.strip() and not l.startswith("#")}
    findings = 0
    counts = {}

    def report(rel, n, cat, ctx, line=""):
        nonlocal findings
        if allowed(rules, rel, cat, line):
            return
        findings += 1
        counts[cat] = counts.get(cat, 0) + 1
        if verbose or counts[cat] <= 200:
            print(f"{rel}:{n}:{cat}:{ctx}")

    files = tracked_files(root)
    for rel in files:
        p = root / rel
        if p.is_symlink() or not p.is_file():
            continue
        for cat, ctx in R.line_findings(rel):           # the path itself
            report(rel, 0, cat, ctx, rel)
        ext = p.suffix.lower()
        data = p.read_bytes()
        if ext in BINARY_EXT:
            report(rel, 0, "VENDOR-FILE", f"{ext} file", "")
            continue
        if b"\0" in data[:65536]:
            if ext not in BINARY_OK:
                report(rel, 0, "VENDOR-FILE", "binary file", "")
            continue
        text = data.decode("utf-8", "replace")
        table_lines = 0
        for n, line in enumerate(text.splitlines(), 1):
            for cat, ctx in R.line_findings(line):
                report(rel, n, cat, ctx, line)
            if HEX_RUN.search(line) or HEX_PAIRS.search(line):
                report(rel, n, "HEX-BLOB", f"{len(line)} chars", line)
            if OBJDUMP.search(line):
                report(rel, n, "DISASSEMBLY", "", line)
            if len(NUM.findall(line)) >= 8:
                table_lines += 1
        if table_lines >= 8 and ext in TABLE_EXT and rel not in derived:
            report(rel, 0, "DATA-TABLE", f"{table_lines} numeric-table lines", "")
        if rel in derived and SPDX_ESP not in text[:2000]:
            report(rel, 0, "ATTRIBUTION", "missing Espressif header", "")
    for rel in sorted(derived):
        if not (root / rel).exists():
            report(rel, 0, "ATTRIBUTION", "listed derived file is missing", "")
    print(f"privacy_check: {len(files)} files, {findings} finding(s)"
          + ("".join(f"\n  {c}: {k}" for c, k in sorted(counts.items())) if counts else ""))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
