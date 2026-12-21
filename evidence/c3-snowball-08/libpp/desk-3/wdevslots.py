# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pp_wdev_funcs slot of each flash body that libpp's wdev_funcs_init installs (libpp desk 3).

usage: wdevslots.py OUT_JSON NAME [NAME ...]   (needs IDF_PATH; riscv32-esp-elf-objdump on PATH)

Disassembles wdev_funcs_init (wdev.o of the pinned libpp.a, whole function) with relocations. A
`lui rX` / `addi rX,rX` pair relocated against SYMBOL defines rX = &SYMBOL; a later `sw rX,OFF(rB)`
stores it at byte offset OFF of the table (rB holds the table pointer loaded from pp_wdev_funcs).
Reports OFF for every requested NAME (all stores, if a body is stored twice), and the total count
of slots written as a sanity figure.
"""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path


def main():
    out, names = sys.argv[1], sys.argv[2:]
    lib = Path(os.environ["IDF_PATH"]) / "components/esp_wifi/lib/esp32c3/libpp.a"
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["riscv32-esp-elf-ar", "x", str(lib), "wdev.o"], cwd=t, check=True)
        dis = subprocess.run(["riscv32-esp-elf-objdump", "-dr", "--disassemble=wdev_funcs_init",
                              str(Path(t) / "wdev.o")], capture_output=True, text=True, check=True).stdout
    # reg -> symbol (address of a relocated symbol); base -> byte offset into the table
    reg, base, pending, slots, saved = {}, {}, None, {}, {}
    for l in dis.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s", l)
        if m and int(m.group(1), 16) in saved:
            # a branch target: the table pointer survives along the branch edge (the linear
            # fall-through may be an error block that reuses the register and returns)
            for k, v in saved.pop(int(m.group(1), 16)).items():
                base.setdefault(k, v)
        m = re.match(r"^\s+[0-9a-f]+: R_RISCV_(HI20|LO12_I)\s+(\S+)", l)
        if m:
            if pending is not None:
                reg[pending] = m.group(2)
                base.pop(pending, None)
            pending = None
            continue
        m = re.match(r"^\s*[0-9a-f]+:\s+[0-9a-f]+\s+(\S+)\s+(.*)$", l)
        if not m:
            continue
        op, ar = m.group(1), m.group(2).split("#")[0].strip()
        p = [x.strip() for x in ar.split(",")]
        pending = None
        if op.startswith("b") and base:
            mm = re.search(r",?([0-9a-f]+) <", m.group(2))
            if mm:
                saved[int(mm.group(1), 16)] = dict(base)
            continue
        if op == "sw":
            mm = re.match(r"(-?\d+)\((\w+)\)", p[1])
            if not mm:
                continue
            off, b = int(mm.group(1)), mm.group(2)
            if reg.get(b) == "pp_wdev_funcs" and off == 0:
                base[p[0]] = 0          # the malloc'd table pointer is stored to pp_wdev_funcs
            elif b in base and p[0] in reg:
                slots.setdefault(reg[p[0]], []).append(base[b] + off)
            continue
        if op == "addi" and len(p) == 3 and p[1] in base and p[0] != p[1] or (op == "addi" and len(p) == 3 and p[0] == p[1] and p[1] in base):
            base[p[0]] = base[p[1]] + int(p[2], 0)
            reg.pop(p[0], None)
            continue
        if op == "mv" and len(p) == 2 and p[1] in base:
            base[p[0]] = base[p[1]]
            reg.pop(p[0], None)
            continue
        if op == "lw" and len(p) == 2:
            mm = re.match(r"(-?\d+)\((\w+)\)", p[1])
            if mm and reg.get(mm.group(2)) == "pp_wdev_funcs" and int(mm.group(1)) == 0:
                base[p[0]] = 0          # the table pointer reloaded from pp_wdev_funcs
                reg.pop(p[0], None)
                continue
        if op in ("lui", "addi", "mv") and p:
            pending = p[0]
            continue
        if p and op not in ("sb", "sh") and not op.startswith("b") and not op.startswith("j"):
            reg.pop(p[0], None)
            base.pop(p[0], None)
    rep = {"schema": "libpp-desk3-wdevslots/1", "slots_written": sum(len(v) for v in slots.values()),
           "slots": {n: slots.get(n, []) for n in names}}
    Path(out).write_text(json.dumps(rep, indent=1) + "\n")
    print(rep["slots_written"], rep["slots"])


if __name__ == "__main__":
    main()
