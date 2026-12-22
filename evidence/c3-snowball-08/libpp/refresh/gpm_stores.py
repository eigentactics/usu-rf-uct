#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Direct-store cross-check for g_pm fields in libpp.a (pp-refresh, 2026-12-21).

    riscv32-esp-elf-objdump -dr $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a > libpp.dis
    python3 -I gpm_stores.py libpp.dis 11 15

Per function (local .L labels stay in their function), flow-insensitive: a register holds g_pm+k
when it is set by an addi/mv carrying a LO12_I relocation against g_pm (any member) or against
pm.o's .LANCHOR0/.bss.g_pm (pm.o's anchors for g_pm), with the addend, then through mv and
addi-by-constant copies. Stores with a LO12_S relocation against those names count directly.
Reports every sb/sh/sw whose byte range covers a requested offset. This is a direct-store
cross-check only: it does not follow pointers through memory, calls or escapes (globflow.py does
that), so it is a lower bound on the writer set, used to compare with the reviewed writer lists."""
import collections
import re
import sys

WIDTH = {"sb": 1, "sh": 2, "sw": 4, "c.sw": 4}


def parse(path):
    funcs, fn, obj = collections.OrderedDict(), "?", "?"
    for line in open(path):
        m = re.match(r"^(\S+\.o):\s+file format", line)
        if m:
            obj = m.group(1)
            continue
        m = re.match(r"^([0-9a-f]{8}) <(.*)>:$", line)
        if m:
            if not m.group(2).startswith(".L"):
                fn = f"{obj}:{m.group(2)}"
                funcs[fn] = []
            continue
        m = re.match(r"^\s+([0-9a-f]+): R_RISCV_(\w+)\s+(\S+)", line)
        if m:
            if funcs.get(fn):
                funcs[fn][-1][3].append((m.group(2), m.group(3)))
            continue
        m = re.match(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", line)
        if m and fn in funcs:
            funcs[fn].append([m.group(1), m.group(2), m.group(3).split("#")[0].strip(), []])
    return funcs


def gpm_offset(fn, sym):
    base, _, add = sym.partition("+")
    add = int(add, 16) if add else 0
    if base == "g_pm" or (fn.startswith("pm.o:") and base in (".LANCHOR0", ".bss.g_pm")):
        return add
    return None


def main():
    funcs, targets = parse(sys.argv[1]), {int(x) for x in sys.argv[2:]}
    rows = []
    for fn, ins in funcs.items():
        regs = collections.defaultdict(set)
        for _ in range(2):
            for ad, op, a, rel in ins:
                args = [x for x in re.split(r"[,()\s]+", a) if x]
                for kind, sym in rel:
                    o = gpm_offset(fn, sym)
                    if o is None:
                        continue
                    if kind == "LO12_I" and op in ("addi", "mv"):
                        regs[args[0]].add(o)
                    if kind == "LO12_S" and op in WIDTH:
                        rows.append((fn, ad, op, a, o + int(args[1])))
                if rel:
                    continue
                if op == "addi" and len(args) == 3 and args[1] in regs and args[0] != args[1] \
                        and re.fullmatch(r"-?\d+", args[2]):
                    regs[args[0]].update(x + int(args[2]) for x in list(regs[args[1]]))
                elif op in ("mv", "c.mv") and len(args) == 2 and args[1] in regs:
                    regs[args[0]].update(regs[args[1]])
        for ad, op, a, rel in ins:
            args = [x for x in re.split(r"[,()\s]+", a) if x]
            if op in WIDTH and not rel and len(args) == 3 and args[2] in regs:
                rows.extend((fn, ad, op, a, b + int(args[1])) for b in regs[args[2]])
    seen = set()
    for fn, ad, op, a, off in rows:
        hit = [t for t in sorted(targets) if off <= t < off + WIDTH[op]]
        if hit and (fn, ad) not in seen:
            seen.add((fn, ad))
            print(f"g_pm+{hit[0]}\t{fn}\t0x{ad}\t{op} {a}")


if __name__ == "__main__":
    main()
