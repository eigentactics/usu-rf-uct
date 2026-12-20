#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Block-copy destination census (strength-out analysis debt, see ../README.md).

For every call of memcpy/memset/memmove/bzero/strcpy/strncpy/memcpy_s in the given relocatable
objects, follow the reaching definitions of the destination (a0) and length (a2) with review-05's
rd.py (unmodified, ../../../infeasible-review-16/argaddr_verify/rd.py; psABI at calls) and classify
the destination's origin:

  SP        a stack address                  SYM      the address of a defined object (+k)
  CALL      the return of a call (named)     LOADSYM  a word loaded from a symbol (a stored pointer)
  LOAD      a word loaded from memory (base origin shown)
  ENTRY     a function argument              ADD/SUB  register arithmetic (unresolved)

With --cover OFF it then drops copies that cannot write offset OFF of a heap object: SP and SYM
destinations, results of the allocators in ALLOC (fresh objects), and constant (offset, length)
pairs whose range misses OFF. What is left ("survivors") is what a heap writer census for that
offset would still have to attribute. The filter ignores interior pointers: a survivor list is a
lower bound on that work, not a proof that the dropped copies are harmless.

    . $IDF_PATH/export.sh
    copies.py OBJ.o... > copies.json
    copies.py --cover 312 OBJ.o... > survivors.json
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 3,
                                "infeasible-review-16", "argaddr_verify"))
import rd  # noqa: E402

COPY = {"memcpy", "memset", "memmove", "bzero", "strcpy", "strncpy", "memcpy_s"}
ALLOC = {"malloc", "calloc", "os_malloc", "os_zalloc", "heap_caps_malloc", "heap_caps_calloc",
         "esf_buf_alloc", "pvPortMalloc"}


def origin(ins, IN, a, reg, depth=0, off=0):
    if reg == "sp":
        return [("SP", "", off)]
    if reg == "zero":
        return [("ZERO", "", off)]
    res = []
    for kind, da in sorted(IN[a].get(reg, frozenset([("ENTRY", 0)]))):
        if kind == "ENTRY":
            res.append(("ENTRY", reg, off))
            continue
        if kind == "CALL":
            p = ins[da].get("prev")
            t = [r[1] for r in (p["rel"] if p else []) if r[0].startswith("R_RISCV_CALL")]
            res.append(("CALL", (t[0] if t else "indirect") + "@%x" % da, off))
            continue
        i = ins[da]
        ops, mn = i["opsl"], i["mn"]
        if depth > 30:
            res.append(("DEEP", "", off))
        elif mn == "mv":
            res += origin(ins, IN, da, ops[1], depth + 1, off)
        elif mn == "addi":
            lo = [r for r in i["rel"] if r[0] == "R_RISCV_LO12_I"]
            if lo:
                res.append(("SYM", lo[0][1], off))
            else:
                res += origin(ins, IN, da, ops[1], depth + 1, off + int(ops[2], 0))
        elif mn == "lui":
            hi = [r for r in i["rel"] if r[0] == "R_RISCV_HI20"]
            res.append(("SYM" if hi else "CONST", hi[0][1] if hi else ops[1], off))
        elif mn == "li":
            res.append(("CONST", ops[1], off))
        elif mn == "lw":
            m = re.fullmatch(r"(-?\d+)\((\w+)\)", ops[1])
            lo = [r for r in i["rel"] if r[0] == "R_RISCV_LO12_I"]
            if lo:
                res.append(("LOADSYM", lo[0][1], off))
            else:
                base = origin(ins, IN, da, m.group(2), depth + 1, 0)
                res.append(("LOAD", "%s+%s" % (m.group(1), "|".join("%s:%s%+d" % b for b in base)), off))
        elif mn in ("add", "sub"):
            res.append((mn.upper(), "%s,%s" % (ops[1], ops[2]), off))
        else:
            res.append((mn.upper(), i["ops"], off))
    return res


def functions(member):
    out = subprocess.run(["riscv32-esp-elf-nm", member], capture_output=True, text=True).stdout
    return sorted({p[2] for p in (l.split() for l in out.splitlines()) if len(p) == 3 and p[1] in "tT"})


def lengths(row):
    out = []
    for kind, d, off in row["len"]:
        if kind == "CONST":
            out.append(int(d, 0) + off)
        elif kind == "ZERO":
            out.append(off)
        else:
            return None
    return out


def survives(row, cover):
    ln = lengths(row)
    for kind, d, off in row["dst"]:
        if kind in ("SP", "SYM") or (kind == "CALL" and d.split("@")[0] in ALLOC):
            continue
        if ln is not None and all(not (off <= cover < off + n) for n in ln):
            continue
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("objects", nargs="+")
    ap.add_argument("--cover", type=int, help="keep only copies that may write this heap-object offset")
    a = ap.parse_args()
    rows, errors = [], []
    for member in a.objects:
        for f in functions(member):
            try:
                ins, IN, _, _, _ = rd.analyse(member, f)
            except Exception as exc:  # unanalysable functions are reported, not skipped silently
                errors.append(dict(member=os.path.basename(member), function=f, error=str(exc)[:120]))
                continue
            for addr, i in ins.items():
                t = [r[1] for r in i["rel"] if r[0].startswith("R_RISCV_CALL")]
                if i["mn"] == "auipc" and t and t[0] in COPY:
                    rows.append(dict(member=os.path.basename(member), function=f, site=hex(addr), callee=t[0],
                                     dst=origin(ins, IN, addr, "a0"), len=origin(ins, IN, addr, "a2")))
    out = dict(copies=len(rows), errors=errors)
    if a.cover is not None:
        out["cover"] = a.cover
        out["survivors"] = [r for r in rows if survives(r, a.cover)]
    else:
        out["rows"] = rows
    json.dump(out, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
