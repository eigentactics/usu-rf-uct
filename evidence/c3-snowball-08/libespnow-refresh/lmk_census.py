#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33"]
# ///
"""Regenerate lmk-census.txt (PROOF-mt_get_lmk-a0.md). The relocation census is the independent
census of review 69 (infeasible-review-69, 2026-12-22, tools/census.py), adopted here with credit.
It replaces this lane's earlier lmk-census.sh, which matched only relocations naming mt_get_lmk and
.LANCHOR0 by name without an addend, so it would miss a section-symbol or addend reference (the
review's mutants (b) and (c)).

For every member of the 17 pinned C3 archives (sha256 checked against tools/c3-radio-archives.sha256),
every relocation section (text, data, debug) is read. Each relocation's symbol is resolved to
(section, value) plus addend. A relocation is listed when its symbol is named mt_get_lmk or
get_key_cb, or when it points into the section of either (`.text.mt_get_lmk`, `.bss.get_key_cb`),
whatever symbol (section symbol, local label, anchor) and addend it uses. Symbols and sections whose
names contain the names involved are listed too. Then the C3 ROM linker scripts, the rev0/rev3/rev101
ROM ELFs and the ESP-IDF sources are searched for those names.

    python3 -B evidence/c3-snowball-08/libespnow-refresh/lmk_census.py IDF_PATH ROM_ELF_DIR > lmk-census.txt

Mutation control: with review 69's mutant tree (~/scratch/review-69/mutant: root/ and pins, whose "x"
pins skip the hash check), `lmk_census.py mutant/root ROM_ELF_DIR mutant/pins` lists the three planted
references the earlier lmk-census.sh partly missed: (a) a second slot reader by section symbol,
(b) a data word `.text.mt_get_lmk+0`, (c) a data word `mt_get_lmk+4`.
"""
import hashlib
import io
import subprocess
import sys
from pathlib import Path

from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

ROOT = Path(__file__).resolve().parents[3]
NAMES = ("mt_get_lmk", "get_key_cb", "get_iav_key", "action_vendor_get_key_cb")


def members(data):
    assert data[:8] == b"!<arch>\n"
    off, longnames = 8, b""
    while off < len(data):
        hdr = data[off:off + 60]
        name, size = hdr[:16].decode().strip(), int(hdr[48:58])
        body = data[off + 60:off + 60 + size]
        if name == "//":
            longnames = body
        elif name not in ("/", "/SYM64/"):
            if name.startswith("/"):
                i = int(name[1:])
                name = longnames[i:longnames.index(b"\n", i)].decode()
            yield name.rstrip("/"), body
        off += 60 + size + (size & 1)


def census(idf, pins):
    for line in pins.read_text().split("\n"):
        if not line.strip():
            continue
        sha, rel = line.split()
        data = (idf / rel).read_bytes()
        if sha != "x" and hashlib.sha256(data).hexdigest() != sha:  # "x": a mutation control's pin
            raise SystemExit(f"{rel}: sha256 differs from the pin")
        ar = rel.split("/")[-1]
        for mname, body in members(data):
            e = ELFFile(io.BytesIO(body))
            symtab = e.get_section_by_name(".symtab")
            if symtab is None:
                continue
            syms = list(symtab.iter_symbols())
            hot = {}
            for s in syms:
                if any(n in s.name for n in NAMES):
                    print("SYM", ar, mname, s.name, s["st_info"]["bind"], s["st_info"]["type"], s["st_shndx"],
                          hex(s["st_value"]), s["st_size"])
                if s.name in ("mt_get_lmk", "get_key_cb") and isinstance(s["st_shndx"], int):
                    hot[s["st_shndx"]] = s.name
            for idx, sec in enumerate(e.iter_sections()):
                if "mt_get_lmk" in sec.name or "get_key_cb" in sec.name:
                    print("SEC", ar, mname, idx, sec.name, sec["sh_size"])
                    hot[idx] = sec.name
            for sec in e.iter_sections():
                if not isinstance(sec, RelocationSection):
                    continue
                tgt = e.get_section(sec["sh_info"]).name
                for r in sec.iter_relocations():
                    si = r["r_info_sym"]
                    if si == 0:
                        continue
                    s = syms[si]
                    add = r["r_addend"] if r.is_RELA() else 0
                    byname = s.name in ("mt_get_lmk", "get_key_cb")
                    inhot = isinstance(s["st_shndx"], int) and s["st_shndx"] in hot
                    if byname or inhot:
                        secname = e.get_section(s["st_shndx"]).name if isinstance(s["st_shndx"], int) else s["st_shndx"]
                        print("REL", ar, mname, tgt, hex(r["r_offset"]), r["r_info_type"], repr(s.name or "<sec>"),
                              "in", secname, "+", hex(s["st_value"]), "addend", add, "->", hot.get(s["st_shndx"], s.name))


def main():
    idf, roms = Path(sys.argv[1]), Path(sys.argv[2])
    pins = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / "tools/c3-radio-archives.sha256"
    print("# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>")
    print("# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0")
    print("# lmk_census.py output (espnow-refresh; relocation census from review 69's tools/census.py)")
    print("## symbols, sections and relocations (17 pinned archives; section-symbol and addend aware)")
    census(idf, pins)
    pat = "|".join(NAMES)
    print("## C3 ROM linker scripts")
    out = subprocess.run(["grep", "-rnE", pat, str(idf / "components/esp_rom/esp32c3/ld")], capture_output=True, text=True).stdout
    print(out.strip() or "none")
    print("## ROM ELFs (nm)")
    for rev in ("rev0", "rev3", "rev101"):
        nm = subprocess.run(["riscv32-esp-elf-nm", str(roms / f"esp32c3_{rev}_rom.elf")], capture_output=True, text=True, check=True).stdout
        print(rev, sum(any(n in l for n in NAMES) for l in nm.splitlines()), "matching symbols")
    print("## ESP-IDF sources naming mt_get_lmk (components/, excluding .a)")
    out = subprocess.run(["grep", "-rln", "--exclude=*.a", "mt_get_lmk", str(idf / "components")], capture_output=True, text=True).stdout
    print(out.strip() or "none")


if __name__ == "__main__":
    main()
