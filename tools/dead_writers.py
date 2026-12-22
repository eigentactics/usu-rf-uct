#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reference scan for the dead-writer exclusion (coordinator ruling 2026-12-22, a1222-fix: "a function with
no caller anywhere is not an in-domain writer; censuses may exclude it with the reference scan cited").

A function is dead when nothing can reach it in the default C3 image:
  1. no relocation in any member of the 17 pinned C3 radio archives names it, or any symbol defined in
     its own section, except relocations applied to that section itself (its own branches);
  2. no file of the ESP-IDF tree names it (every file except .git and the prebuilt ar archives and
     ELF objects, which pass 1 reads), so no IDF caller, no address taken, and no public declaration (a headerless export is not public
     API: N80-FANOUT-BRIEF, domain);
  3. no C3 ROM linker script (components/esp_rom/esp32c3/ld, any revision) names it.
check() raises DeadWriterRefused naming the first reference found, so a census given a live function
fails closed. The scan reads relocations through the symbol table (symbol index and section index), so a
reference through a section symbol or a local label in the function's section is seen like a named one.

    . $IDF_PATH/export.sh
    python3 -B tools/dead_writers.py esp_smartconfig_internal_set_encrypt      # prints the scan
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

ROOT = Path(__file__).resolve().parent.parent
PINNED = ROOT / "tools/c3-radio-archives.sha256"


class DeadWriterRefused(Exception):
    pass


def _member_refs(path, names):
    """(defined, refs) for one object: defined = {name: section name} for NAMES defined here (plus the
    global aliases in their sections, added to NAMES' alias map); refs = [(name, relocation section,
    offset, type)] for every relocation outside a dead function's own section that reaches it."""
    defined, refs = {}, []
    with open(path, "rb") as f:
        elf = ELFFile(f)
        secs = list(elf.iter_sections())
        symtab = elf.get_section_by_name(".symtab")
        syms = list(symtab.iter_symbols()) if symtab else []
        own = {}     # section index -> dead function defined there
        for s in syms:
            if s.name in names and isinstance(s["st_shndx"], int):
                own[s["st_shndx"]] = s.name
                defined[s.name] = secs[s["st_shndx"]].name
        for rs in secs:
            if not isinstance(rs, RelocationSection):
                continue
            target = rs["sh_info"]
            for r in rs.iter_relocations():
                s = syms[r["r_info_sym"]]
                ndx = s["st_shndx"]
                hit = s.name if s.name in names else own.get(ndx) if isinstance(ndx, int) else None
                if hit and own.get(target) != hit:
                    refs.append((hit, rs.name, r["r_offset"], r["r_info_type"]))
    return defined, refs


def check(names, idf, archives=None):
    """Scan for NAMES; return the evidence dict, or raise DeadWriterRefused on any reference."""
    names = set(names)
    if archives is None:
        archives = [Path(idf, line.split()[1]) for line in PINNED.read_text().splitlines() if line.strip()]
    defined, members = {}, 0
    for a in sorted(archives):
        with tempfile.TemporaryDirectory() as d:
            # `ar xo` would clobber duplicate member names; extract by position instead
            listing = subprocess.run(["ar", "t", str(a)], capture_output=True, text=True, check=True).stdout.split()
            for k, m in enumerate(listing):
                out = Path(d, f"{k}-{m}")
                out.write_bytes(subprocess.run(["ar", "p", str(a), m] if listing.count(m) == 1 else
                                               ["ar", "pN", str(listing[:k + 1].count(m)), str(a), m],
                                               capture_output=True, check=True).stdout)
                members += 1
                df, refs = _member_refs(out, names)
                for n, sec in df.items():
                    defined.setdefault(n, []).append(f"{a.name}:{m}({sec})")
                if refs:
                    n, rsec, off, typ = refs[0]
                    raise DeadWriterRefused(f"{n} is referenced: {a.name}:{m} {rsec}+{off:#x} (relocation type {typ})")
    missing = names - set(defined)
    if missing:
        raise DeadWriterRefused(f"not defined in any pinned archive: {sorted(missing)}")
    pat = re.compile(r"\b(" + "|".join(map(re.escape, sorted(names))) + r")\b")
    # Every file of the ESP-IDF tree (review 77: no suffix or directory filter), except .git and the
    # prebuilt binaries themselves (ar archives and ELF objects, recognised by their magic bytes), whose
    # definitions and relocations the archive pass above already read.
    rx = re.compile(pat.pattern.encode())
    for root, dirs, files in os.walk(idf):
        # sorted walk: which file a refusal names must not depend on the filesystem's directory order
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for f in sorted(files):
            p = Path(root, f)
            if p.is_symlink() or not p.is_file():
                continue
            data = p.read_bytes()
            if data[:8] == b"!<arch>\n" or data[:4] == b"\x7fELF":
                continue
            hit = rx.search(data)
            if hit:
                raise DeadWriterRefused(f"{hit[1].decode()} is named in ESP-IDF {p.relative_to(idf)}")
    return {"names": sorted(names), "defined_in": defined, "archives": len(archives), "members": members,
            "rule": "no relocation outside the function's own section reaches it in the 17 pinned C3 radio "
                    "archives; no file of the ESP-IDF tree names it (.git and prebuilt ar/ELF binaries "
                    "excepted; ROM scripts included)"}


def main():
    idf = os.environ.get("IDF_PATH") or sys.exit("IDF_PATH is not set (source export.sh)")
    try:
        print(json.dumps(check(sys.argv[1:], idf), indent=1, sort_keys=True))
    except DeadWriterRefused as e:
        sys.exit(f"dead_writers: refused: {e}")


if __name__ == "__main__":
    main()
