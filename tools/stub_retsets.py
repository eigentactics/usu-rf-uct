#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Possible return values of a retail function (stub-domain audit), from retail disassembly.

For each exit of FUNC (`ret`, a tail call `auipc t1` + `jr t1`, or an indirect `jr`), the reaching
definitions of a0 are classified with review 05's reaching-definitions engine (`rd.py`):
- constants: `li a0,K`, `addi a0,zero,K`, `mv a0,zero`, `lui` without relocation (and `addi` of a
  known set) -> the value(s);
- `mv a0,rX` -> rX's reaching definitions, recursively; `seqz`/`snez`/`slt*` -> {0, 1}; `neg` of a
  known set -> its negation;
- the result of a direct call (`R_RISCV_CALL` pair) or a direct tail call -> that callee's own set,
  recursively across the analysed objects (depth 6).

Anything else is reported as an explicit marker, never as a guessed value:
- `ENTRY`: a0 (or the register copied into it) still holds a value from the function's entry, e.g.
  an argument returned unchanged;
- `INDIRECT@0xOFF`: the result of an indirect call (`jalr` through a register);
- `INDIRECT-TAIL@0xOFF`: an indirect tail jump with no jump table (`jr` through a register);
- `<mnemonic>@0xOFF[operands]`, e.g. `lw@0x1be[lw s1,12(s0)]`: a load or any other computation (a
  load marker means a value from memory: the stored values decide);
- `EXTERNAL:NAME`: a callee not defined in the analysed objects (ROM, another archive set);
- `RECURSIVE`, `DEEP`, `DEEP:NAME`: recursion, or a definition or call chain past the depth limit.
A set without markers is exact for the analysed objects; with markers, the markers are what is left
to argue.

Requirements: `riscv32-esp-elf-objdump`/`nm`/`ar`/`readelf` on PATH, and `rd.py` from review 05,
found in RD_TOOLS (default: the tracked copy in
evidence/c3-snowball-07/smartconfig/logguards/tools/review-05/). With no --objects, the pinned C3
archives listed in sdk/c3-radio-archives.sha256 are read from IDF_PATH.

    python3 tools/stub_retsets.py esp_wifi_set_channel esp_wifi_get_mode [--json OUT]
    python3 tools/stub_retsets.py mid --expect mid=0x0,0x102 --objects a.o b.o

--expect FUNC=V1,V2,... exits 1 when FUNC's derived set differs from the claimed table (an audit of a
fixture's stub results).

Limits: a mismatch means "argue it", not automatically "the table is wrong". The analysis is not
path-sensitive (every reaching definition counts, even on a path the arguments rule out), and it
cannot see argument-dependent exclusions. For example, `esp_wifi_get_mode` returns 0x102 only for a
NULL pointer, and libsmartconfig always passes a stack address, so the wave49 table leaves 0x102 out
and --expect reports that difference. A table may drop a derived value only with a written argument
from the callers. It may never add a value the analysis does not derive, unless a marker leaves that
value open. tools/test_stub_retsets.py checks a known-positive callee and a planted
wrong-return mutant.

A return set only matters where the caller reads the result. Check that per call site before
counting a stub result as consumed: an int-returning callee whose result one caller discards (a0
overwritten before any read) feeds nothing there, even when the stub hands back an unwritten slot
word. evidence/c3-snowball-08/libcoexist-stubs/a0use.py does this over the retail disassembly; in
libcoexist, 28 of 108 direct call pairs discard the result. In a fixture audit, also record what the
stub actually returned (a0 after the stub, not the result slot before the call), because sequence
models can rewrite the slot and compute the result (evidence/c3-snowball-08/libespnow-stubs/stubdyn.py).
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RD_DEFAULT = ROOT / "evidence/c3-snowball-07/smartconfig/logguards/tools/review-05"


def load_rd():
    spec = importlib.util.spec_from_file_location("rd", Path(os.environ.get("RD_TOOLS", RD_DEFAULT)) / "rd.py")
    rd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rd)
    return rd


def members(workdir, objects=None):
    """{function name: member path} for every text symbol in the 17 pinned archives (or in the
    given object files)."""
    out, local = {}, {}
    objs = [Path(o) for o in objects] if objects else []
    if not objects:
        idf = Path(os.environ["IDF_PATH"])
        for line in (ROOT / "sdk/c3-radio-archives.sha256").read_text().split("\n"):
            if not line.strip():
                continue
            rel = line.split()[1]
            dest = Path(workdir) / rel.replace("/", "_")
            dest.mkdir(parents=True, exist_ok=True)
            subprocess.run(["riscv32-esp-elf-ar", "x", str(idf / rel)], cwd=dest, check=True)
            objs += sorted(dest.glob("*.o"))
    for obj in objs:
        nm = subprocess.run(["riscv32-esp-elf-nm", "--defined-only", str(obj)], capture_output=True,
                            text=True).stdout
        for l in nm.split("\n"):
            p = l.split()
            if len(p) == 3 and p[1] == "T":
                out.setdefault(p[2], str(obj))
            elif len(p) == 3 and p[1] == "t":
                local.setdefault(p[2], str(obj))
    # A global definition wins over a same-named local one in another object.
    for name, obj in local.items():
        out.setdefault(name, obj)
    return out


def retset(rd, where, name, depth=0, memo=None):
    memo = {} if memo is None else memo
    if name in memo:
        return memo[name]
    memo[name] = {"RECURSIVE"}
    if name not in where:
        memo[name] = {f"EXTERNAL:{name}"}
        return memo[name]
    if depth > 6:
        memo[name] = {f"DEEP:{name}"}
        return memo[name]
    ins, IN, _, (has_indirect, n_jt), _ = rd.analyse(where[name], name)
    callee_at = {}
    for a, i in ins.items():
        for rt, rs in i["rel"]:
            if rt.startswith("R_RISCV_CALL"):
                callee_at[a] = rs   # the auipc; its jalr/jr follows
    vals = set()

    def val(at, reg, d=0):
        if reg == "zero":
            return {0}
        res = set()
        for kind, da in IN[at].get(reg, frozenset([("ENTRY", 0)])):
            if kind == "ENTRY":
                res.add("ENTRY")
            elif kind == "CALL":
                callee = callee_at.get(ins[da]["prev"]["addr"]) if ins[da].get("prev") else None
                if ins[da]["mn"] == "jalr" and callee is None:
                    res.add(f"INDIRECT@{da:#x}")
                else:
                    res |= retset(rd, where, callee, depth + 1, memo) if callee else {f"CALL@{da:#x}"}
            else:
                res |= define(da, d + 1)
        return res

    def define(da, d):
        i = ins[da]
        ops = i["opsl"]
        if d > 30:
            return {"DEEP"}
        if i["mn"] == "li":
            return {int(ops[1], 0)}
        if i["mn"] == "mv":
            return val(da, ops[1], d)
        if i["mn"] == "addi" and ops[1] == "zero":
            return {int(ops[2], 0)}
        if i["mn"] in ("seqz", "snez", "sltu", "slt", "sltiu", "slti"):
            return {0, 1}
        if i["mn"] == "neg":
            base = val(da, ops[1], d)
            if all(isinstance(b, int) for b in base):
                return {-b for b in base}
        if i["mn"] == "lui" and not i["rel"]:
            return {int(ops[1], 0) << 12}
        if i["mn"] == "addi" and not i["rel"]:
            base = val(da, ops[1], d)
            if all(isinstance(b, int) for b in base):
                return {b + int(ops[2], 0) for b in base}
        return {f"{i['mn']}@{da:#x}[{' '.join(i['text'].split()[2:])}]"}

    for a, i in ins.items():
        if i["mn"] == "ret":
            vals |= val(a, "a0")
        elif i.get("tail"):
            callee = callee_at.get(i["prev"]["addr"])
            vals |= retset(rd, where, callee, depth + 1, memo) if callee else {f"TAIL@{a:#x}"}
        elif i.get("indirect") and not n_jt:
            vals.add(f"INDIRECT-TAIL@{a:#x}")
    memo[name] = vals
    return vals


def show(v):
    return sorted((hex(x & 0xffffffff) if isinstance(x, int) else x) for x in v)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("functions", nargs="+")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--objects", nargs="+", help="analyse these object files instead of the pinned archives")
    ap.add_argument("--expect", action="append", default=[], metavar="FUNC=V1,V2",
                    help="claimed return table; exit 1 if the derived set differs")
    a = ap.parse_args(argv)
    funcs = list(dict.fromkeys(a.functions + [e.split("=", 1)[0] for e in a.expect]))
    rd = load_rd()
    with tempfile.TemporaryDirectory() as w:
        where = members(w, a.objects)
        out = {f: show(retset(rd, where, f)) for f in funcs}
    for f, v in out.items():
        print(f"{f}: {' '.join(v)}")
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n")
    bad = 0
    for e in a.expect:
        f, vals = e.split("=", 1)
        claimed = sorted(hex(int(x, 0) & 0xffffffff) for x in vals.split(",") if x)
        got = out[f]
        if sorted(got) != claimed:
            print(f"MISMATCH {f}: claimed {' '.join(claimed)}; retail {' '.join(sorted(got))}")
            bad = 1
    return bad


if __name__ == "__main__":
    sys.exit(main())
