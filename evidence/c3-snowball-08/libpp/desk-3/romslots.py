# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM readers of pp_wdev_funcs slots (libpp desk 3, 2026-12-21).

usage: romslots.py OUT_JSON OFFSET [OFFSET ...]
       (ROM ELFs under ~/.espressif/tools/esp-rom-elfs/*/esp32c3_rev{0,3,101}_rom.elf;
        riscv32-esp-elf-objdump and -nm on PATH)

The method is the one in the coordinator-cited romslots2.py: every `lw rX,-1704(rY)` whose
effective address is pp_wdev_funcs (0x3fcdf958 = 0x3fce0000 - 1704, checked against each ROM's
symbol table) defines rX as the table pointer; the next 40 instructions of the same function are
followed for `lw rZ,OFF(rX)` loads, until rX is redefined or the function returns. Unlike the older
slot2.py it does not need objdump's symbol comment on the load (that undercounted by two thirds).
It reports every reader of each requested OFFSET per revision, with the total number of table-pointer
loads as a sanity count (expected 333 / 326 / 319 for rev0 / rev3 / rev101).
"""
import glob, json, os, re, subprocess, sys
from pathlib import Path

TABLE = 0x3FCDF958


def main():
    out, offs = sys.argv[1], [int(x, 0) for x in sys.argv[2:]]
    rep = {"schema": "libpp-desk3-romslots/1", "table": "pp_wdev_funcs", "revs": {}}
    for rev in ("rev0", "rev3", "rev101"):
        elf = sorted(glob.glob(os.path.expanduser(f"~/.espressif/tools/esp-rom-elfs/*/esp32c3_{rev}_rom.elf")))[-1]
        nm = subprocess.run(["riscv32-esp-elf-nm", elf], capture_output=True, text=True, check=True).stdout
        assert any(l.split()[-1] == "pp_wdev_funcs" and int(l.split()[0], 16) == TABLE for l in nm.splitlines()
                   if l.split()), rev
        dis = subprocess.run(["riscv32-esp-elf-objdump", "-d", elf], capture_output=True, text=True, check=True).stdout
        ins, fn = [], "?"
        for l in dis.splitlines():
            m = re.match(r"^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$", l)
            if m:
                ins.append((m.group(1), m.group(2), m.group(3).split("#")[0].strip(), fn))
                continue
            m = re.match(r"^([0-9a-f]{8}) <(.*)>:", l)
            if m:
                fn = m.group(2)
        loads, hits = 0, {}
        for i, (a, op, ar, f) in enumerate(ins):
            p = ar.split(",")
            if not (op == "lw" and len(p) == 2 and p[1].startswith("-1704(")):
                continue
            loads += 1
            base = p[0]
            for a2, op2, ar2, f2 in ins[i + 1:i + 41]:
                if f2 != f:
                    break
                m = re.match(r"(\w+),(-?\d+)\(" + base + r"\)$", ar2)
                if op2 == "lw" and m:
                    hits.setdefault(int(m.group(2)), []).append({"in": f, "at": a2})
                    if m.group(1) == base:
                        break
                    continue
                d = ar2.split(",")[0]
                if d == base and op2 not in ("sw", "sh", "sb") and not op2.startswith("b"):
                    break
                if op2 in ("ret", "jr"):
                    break
        rep["revs"][rev] = {"elf": os.path.basename(elf), "table_pointer_loads": loads,
                            "readers": {str(o): hits.get(o, []) for o in offs}}
        print(rev, loads, {o: [h["in"] for h in hits.get(o, [])] for o in offs})
    Path(out).write_text(json.dumps(rep, indent=1) + "\n")


if __name__ == "__main__":
    main()
