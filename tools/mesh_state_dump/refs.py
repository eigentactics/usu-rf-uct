#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Writable data a retail libmesh body references (tools/mesh_state_dump, c3-snowball-08 option ii).

For each body: every relocation in its retail .text.<body> section that names a writable data
object of the same member: an OBJECT symbol, or a local anchor (.LANCHORn / section symbol) at a
.bss/.sbss/.data/.sdata section, resolved to the object the section holds. Reports name, binding
(GLOBAL objects can be referenced from C by name; LOCAL ones cannot), size and the member.

    python3 -B tools/mesh_state_dump/refs.py MEMBERS_DIR BODY [BODY ...] [--json OUT]
"""
import json, os, re, subprocess, sys
from pathlib import Path

BIN = sorted(Path.home().glob(".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin"))[-1]
WRITABLE = re.compile(r"^\.(s?bss|s?data)\.(.+)$")


def readelf(*args):
    return subprocess.run([str(BIN / "riscv32-esp-elf-readelf"), "-W", *args], capture_output=True, text=True,
                          check=True).stdout


class Member:
    def __init__(self, path):
        self.path = path
        self.sections = {}
        for m in re.finditer(r"\[\s*(\d+)\]\s+(\S+)\s+\S+\s+[0-9a-f]+\s+[0-9a-f]+\s+([0-9a-f]+)", readelf("-S", path)):
            self.sections[int(m.group(1))] = (m.group(2), int(m.group(3), 16))
        self.symbols = []
        for line in readelf("-s", path).splitlines():
            p = line.split()
            if len(p) >= 8 and p[0].endswith(":") and p[6].isdigit():
                self.symbols.append(dict(value=int(p[1], 16), size=int(p[2]), type=p[3], bind=p[4],
                                         ndx=int(p[6]), name=p[7]))
        self.functions = {s["name"] for s in self.symbols if s["type"] == "FUNC"}

    def object_at(self, ndx, offset=0):
        """The OBJECT symbol covering ndx+offset, else the section's own name."""
        for s in self.symbols:
            if s["ndx"] == ndx and s["type"] == "OBJECT" and s["value"] <= offset < s["value"] + max(s["size"], 1):
                return s
        name, size = self.sections.get(ndx, ("?", 0))
        m = WRITABLE.match(name)
        return dict(name=m.group(2) if m else name, bind="SECTION", size=size, value=0, ndx=ndx, type="SECTION")

    def refs(self, body):
        section = f".rela.text.{body}"
        out = readelf("-r", self.path)
        block = out.split(f"Relocation section '{section}'")
        if len(block) < 2:
            return []
        rows = block[1].split("Relocation section")[0]
        by_name = {s["name"]: s for s in self.symbols}
        found = {}
        for line in rows.splitlines():
            p = line.split()
            if len(p) < 5 or not re.fullmatch(r"[0-9a-f]{8}", p[0]):
                continue
            sym = p[4]
            addend = 0
            if len(p) >= 7 and p[5] == "+":
                addend = int(p[6], 16)
            s = by_name.get(sym)
            if s is None:
                continue
            if s["ndx"] == 0 or s["ndx"] not in self.sections:
                continue  # undefined here (another member or archive): skipped, see README
            secname = self.sections[s["ndx"]][0]
            if not WRITABLE.match(secname):
                continue
            target = s if s["type"] == "OBJECT" else self.object_at(s["ndx"], s["value"] + addend)
            found[target["name"]] = dict(name=target["name"], bind=target["bind"], size=target["size"],
                                         section=secname)
        return sorted(found.values(), key=lambda r: r["name"])


def main(argv):
    out = None
    if "--json" in argv:
        i = argv.index("--json"); out = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    mdir, bodies = argv[0], argv[1:]
    members = [Member(os.path.join(mdir, f)) for f in sorted(os.listdir(mdir)) if f.endswith(".o")]
    result = {}
    for body in bodies:
        owners = [m for m in members if body in m.functions]
        if len(owners) != 1:
            result[body] = {"error": f"{len(owners)} members define it"}
            continue
        result[body] = {"member": os.path.basename(owners[0].path), "data": owners[0].refs(body)}
    text = json.dumps(result, indent=1, sort_keys=True)
    if out:
        Path(out).write_text(text + "\n")
    else:
        print(text)


if __name__ == "__main__":
    main(sys.argv[1:])
