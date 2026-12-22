#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Every relocation in the pinned C3 archives whose resolved address S+A can fall in [LO, HI).

S is known for names the ESP-IDF esp32c3 ROM linker scripts bind (absolute addresses); a
relocation against such a name is checked with its addend. Relocations against names with no ROM
binding are reported if the name itself is in NAMES (the target's own name).
Each hit is classified by the instruction that consumes the LO12 part: load, store, or address
formation (addi -> the address escapes into a register).
usage: flashrefs.py IDF_PATH SHA256_LIST LO HI NAME..."""
import re, subprocess, sys, tempfile, os, json
from pathlib import Path

idf, lst, LO, HI = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3], 0), int(sys.argv[4], 0)
NAMES = set(sys.argv[5:])
rom = {}
for ld in (idf / "components/esp_rom/esp32c3/ld").glob("*.ld"):
    for m in re.finditer(r"(?:PROVIDE\s*\(\s*)?(\w+)\s*=\s*(0x[0-9a-fA-F]+)\s*\)?\s*;", ld.read_text()):
        rom.setdefault(m.group(1), int(m.group(2), 16))
INS = re.compile(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$")
REL = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\S+)\s+([^\s+]+)(?:\+0x([0-9a-f]+)|-0x([0-9a-f]+))?")
out = []
for line in open(lst):
    sha, rel = line.split()
    ar = idf / rel
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["ar", "x", str(ar)], cwd=td, check=True)
        for obj in sorted(os.listdir(td)):
            d = subprocess.run(["riscv32-esp-elf-objdump", "-dr", obj], cwd=td, capture_output=True, text=True).stdout
            sec = None
            last = None
            for l in d.splitlines():
                if l.startswith("Disassembly of section"):
                    sec = l.split()[-1].rstrip(":")
                    continue
                m = INS.match(l)
                if m:
                    last = (int(m.group(1), 16), m.group(2), m.group(3))
                    continue
                r = REL.match(l)
                if not r or r.group(2) == "R_RISCV_RELAX":
                    continue
                sym = r.group(3)
                add = int(r.group(4), 16) if r.group(4) else (-int(r.group(5), 16) if r.group(5) else 0)
                hit = sym in NAMES or (sym in rom and LO <= rom[sym] + add < HI)
                if hit:
                    op = last[1] if last else "?"
                    kind = {"R_RISCV_HI20": "hi20"}.get(r.group(2))
                    if kind is None:
                        kind = "store" if op in ("sw", "sh", "sb", "c.sw") else ("load" if op in ("lw", "lh", "lhu", "lb", "lbu", "c.lw") else f"addr({op})")
                    out.append(dict(archive=Path(rel).name, member=obj, section=sec, off=hex(int(r.group(1), 16)), sym=sym, addend=add, kind=kind))
            # data sections: R_RISCV_32 words naming the target
            d = subprocess.run(["riscv32-esp-elf-objdump", "-r", obj], cwd=td, capture_output=True, text=True).stdout
            sec = None
            for l in d.splitlines():
                if l.startswith("RELOCATION RECORDS FOR"):
                    sec = l.split("[")[1].rstrip("]:")
                    continue
                p = l.split()
                if len(p) >= 3 and p[1] == "R_RISCV_32":
                    s = re.match(r"([^\s+-]+)(?:\+0x([0-9a-f]+))?", p[2])
                    sym, add = s.group(1), int(s.group(2), 16) if s.group(2) else 0
                    if sym in NAMES or (sym in rom and LO <= rom[sym] + add < HI):
                        out.append(dict(archive=Path(rel).name, member=obj, section=sec, off=hex(int(p[0], 16)), sym=sym, addend=add, kind="dataword"))
for o in out:
    print(json.dumps(o))
