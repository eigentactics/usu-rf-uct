#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Flow-insensitive pp_wdev_funcs slot-reader census, ROM and flash (pp-refresh, 2026-12-21).

    python3 -I slots.py rom ROM.dis SLOT...      ROM.dis = riscv32-esp-elf-objdump -d esp32c3_revN_rom.elf
    python3 -I slots.py flash FLASH.dis SLOT...  FLASH.dis = riscv32-esp-elf-objdump -dr of the pinned archives

The ROM mode generalises libpp desk-4/fnslots.py (fixed slot list) to slots given on the command
line, and also seeds on loads that objdump annotates <pp_wdev_funcs>. In every function that loads the
table pointer (lw ...,-1704(base) or a load annotated <pp_wdev_funcs>), it reports
  any      every `lw rd, OFF(base)` with OFF a requested slot, whatever the base (over-approximation);
  tracked  loads whose base register is loaded from the table pointer somewhere in the function, or
           is an `mv` copy of one (flow-insensitive, so a reused register can still show up).
The flash mode seeds on loads carrying a LO12_I relocation against pp_wdev_funcs and reports the
same two lists, plus every non-load reference to pp_wdev_funcs (stores of the table pointer).
Slot offsets come from wdev_funcs_init's stores (README)."""
import collections
import re
import sys


def parse_rom(path):
    funcs, fn = collections.OrderedDict(), "?"
    for line in open(path):
        m = re.match(r"^([0-9a-f]{8}) <(.*)>:$", line)
        if m:
            fn = m.group(2)
            funcs.setdefault(fn, [])
            continue
        m = re.match(r"^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
        if m:
            text = m.group(3)
            funcs.setdefault(fn, []).append((m.group(1), m.group(2), text.split("#")[0].strip(),
                                             "<pp_wdev_funcs>" in text or ",-1704(" in text))
    return funcs


def parse_flash(path):
    funcs, fn, obj = collections.OrderedDict(), "?", "?"
    for line in open(path):
        m = re.match(r"^(\S+\.o):\s+file format", line)
        if m:
            obj = m.group(1)
            continue
        m = re.match(r"^([0-9a-f]{8}) <(.*)>:$", line)
        if m:
            fn = f"{obj}:{m.group(2)}"
            funcs.setdefault(fn, [])
            continue
        m = re.match(r"^\s+([0-9a-f]+): R_RISCV_(\w+)\s+(\S+)", line)
        if m:
            if funcs.get(fn) and m.group(3).split("+")[0] == "pp_wdev_funcs":
                ad, op, a, _ = funcs[fn][-1]
                funcs[fn][-1] = (ad, op, a, True)
            continue
        m = re.match(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
        if m:
            funcs.setdefault(fn, []).append((m.group(1), m.group(2), m.group(3).split("#")[0].strip(), False))
    return funcs


def census(funcs, slots):
    seeds, anyh, tracked, other = 0, collections.defaultdict(list), collections.defaultdict(list), []
    for f, ins in funcs.items():
        tab = set()
        for ad, op, a, ref in ins:
            if ref and op in ("lw", "c.lw"):
                tab.add(a.split(",")[0])
            elif ref and op not in ("lui", "c.lui", "auipc"):
                other.append(f"{f}@{ad} {op} {a}")
        if not tab:
            continue
        seeds += 1
        for _ in range(3):
            for _, op, a, _ in ins:
                if op in ("mv", "c.mv"):
                    d, s = a.split(",")
                    if s in tab:
                        tab.add(d)
        for ad, op, a, _ in ins:
            m = re.match(r"\w+,(-?\d+)\((\w+)\)$", a)
            if op in ("lw", "c.lw") and m and int(m.group(1)) in slots and m.group(2) != "sp":
                anyh[int(m.group(1))].append(f"{f}@{ad}")
                if m.group(2) in tab:
                    tracked[int(m.group(1))].append(f"{f}@{ad}")
    print("functions loading the table pointer:", seeds)
    print("other references to pp_wdev_funcs:", other)
    for s in slots:
        print(s, "tracked:", tracked.get(s, []))
        print(s, "any:", anyh.get(s, []))


if __name__ == "__main__":
    mode, path, slots = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]]
    census(parse_rom(path) if mode == "rom" else parse_flash(path), slots)
