#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (ii), input: the argument values real callers pass to each libmesh body.

For every direct call or tail call to a libmesh body in the pinned Wi-Fi and PHY archives, a
forward may-analysis over the caller's retail code (tools/retail_arity.py's flow engine) gives
each argument register a set of constants, or "unknown" when any path gives it a value that is
not a constant (a load, a computed value, a value from the caller's own caller). Constants come
from li, lui without a relocation, addi/mv of a constant, and the zero register. The address of a
symbol (%hi/%lo pairs) or of a stack slot, and a field offset from one, is recorded as "addr": a
pointer that is never NULL, whose value the emulator cannot reproduce.
The output is per call site, so a case can be matched against one real caller's whole tuple.

A body is unconstrained (every case in domain), with the reason recorded, when:
  public        ESP-IDF declares it in a public header (components/*/include, not esp_private);
  idf_source    ESP-IDF C source outside the prebuilt libraries names it;
  address_taken its address is taken anywhere in the pinned archives (a table, a callback);
  no_caller     no direct call site was found.
Stack arguments (the ninth and later) are never constrained.

    . $IDF_PATH/export.sh
    python3 -B tools/mesh_caller_args.py --out oracle/rv32/w5x_caller_args.json
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import retail_arity as ra  # noqa: E402

LIBDIRS = ["components/esp_wifi/lib/esp32c3", "components/esp_phy/lib/esp32c3"]
UNKNOWN = "?"
ADDR = "addr"  # the address of a symbol or of a stack slot: never NULL
MAX_CONSTS = 16  # a register with more constants than this is treated as unknown


def const_of(tok):
    try:
        return int(tok, 0)
    except ValueError:
        return None


def call_site_args(fn, want):
    """[(callee, offset, [set of ints | None] for a0..a7)] for direct calls/tails in FN to WANT."""
    sites = []
    init = {r: frozenset({UNKNOWN}) for r in ra.AREGS + tuple(f"s{i}" for i in range(12)) + tuple(f"t{i}" for i in range(7))}
    init["zero"] = frozenset({0})

    def val(st, r):
        if r == "zero":
            return frozenset({0})
        return st.get(r, frozenset({UNKNOWN}))

    def step(st, i, info, record):
        kind, rd, uses, base, callee, _ = info
        ins = fn.insns[i]
        if record and kind in ("call", "tail") and callee in want:
            regs = []
            for a in ra.AREGS:
                v = val(st, a)
                if UNKNOWN in v or len(v) > MAX_CONSTS:
                    regs.append(None)
                else:
                    regs.append(sorted(x & 0xffffffff for x in v if x != ADDR) + ([ADDR] if ADDR in v else []))
            sites.append((callee, ins.off, regs))
        st = dict(st)
        if kind in ("call", "icall"):
            for r in ra.CLOBBER:
                st[r] = frozenset({UNKNOWN})
            return st
        if not rd or rd == "zero":
            return st
        op, ops = ins.op, ins.ops
        new = frozenset({UNKNOWN})
        hi = any(t in ("HI20", "PCREL_HI20") for t, _ in ins.relocs)
        lo = any(t in ("LO12_I", "PCREL_LO12_I") for t, _ in ins.relocs)
        if op in ("lui", "auipc") and hi:
            new = frozenset({ADDR})  # %hi of a symbol: completed by the LO12 addi below
        elif op in ("addi", "mv") and lo and len(ops) >= 2 and val(st, ops[1]) == frozenset({ADDR}):
            new = frozenset({ADDR})  # the symbol's address: not NULL
        elif op in ("addi", "c.addi4spn") and len(ops) == 3 and ops[1] == "sp" and not ins.relocs:
            new = frozenset({ADDR})  # a stack slot's address
        elif op in ("mv", "c.mv") and len(ops) == 2 and ops[1] == "sp":
            new = frozenset({ADDR})
        elif not ins.relocs:
            if op in ("li", "c.li") and len(ops) == 2 and const_of(ops[1]) is not None:
                new = frozenset({const_of(ops[1])})
            elif op in ("lui", "c.lui") and len(ops) == 2 and const_of(ops[1]) is not None:
                new = frozenset({(const_of(ops[1]) << 12) & 0xffffffff})
            elif op in ("mv", "c.mv") and len(ops) == 2:
                new = val(st, ops[1])
            elif op in ("addi", "c.addi") and len(ops) == 3 and const_of(ops[2]) is not None:
                src = val(st, ops[1])
                if src == frozenset({ADDR}):
                    new = src  # a field of a global or stack object: still an address
                elif UNKNOWN not in src and ADDR not in src:
                    new = frozenset((x + const_of(ops[2])) & 0xffffffff for x in src)
        if len(new) > MAX_CONSTS:
            new = frozenset({UNKNOWN})
        st[rd] = new
        return st

    ra._flow(fn, init, step, fn.text_labels)
    return sites


def public_names(idf):
    names = set()
    for h in Path(idf, "components").glob("*/include/**/*.h"):
        if "esp_private" in h.parts:
            continue
        names.update(re.findall(r"\b([A-Za-z_]\w*)\s*\(", h.read_text(errors="replace")))
    return names


def idf_source_names(idf, bodies):
    out = set()
    pat = re.compile(r"\b(" + "|".join(map(re.escape, sorted(bodies))) + r")\b")
    for path in Path(idf, "components").rglob("*"):
        if path.suffix not in (".c", ".cpp", ".cc") or "/lib/" in path.as_posix():
            continue
        out.update(pat.findall(path.read_text(errors="replace")))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    idf = os.environ.get("IDF_PATH") or sys.exit("IDF_PATH is not set (source export.sh)")
    archives = sorted(p for d in LIBDIRS for p in Path(idf, d).glob("*.a"))
    funcs, addr = [], set()
    for a in archives:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["riscv32-esp-elf-ar", "x", str(a)], cwd=d, check=True)
            for obj in sorted(Path(d).glob("*.o")):
                dis = subprocess.run(["riscv32-esp-elf-objdump", "-dr", str(obj)], capture_output=True, text=True, check=True).stdout
                rel = subprocess.run(["riscv32-esp-elf-objdump", "-r", str(obj)], capture_output=True, text=True, check=True).stdout
                sym = subprocess.run(["riscv32-esp-elf-readelf", "-sW", "-SW", str(obj)], capture_output=True, text=True, check=True).stdout
                tables = ra.jump_tables(rel, sym)
                fs = ra.parse(dis, obj.name)
                labels = {lb for f in fs for lb in f.labels}
                for f in fs:
                    f.jump_tables, f.text_labels, f.archive = tables, labels, a.name
                funcs += fs
                # an address taken in code (HI20/LO12 not followed by a call) or in data (R_RISCV_32)
                addr |= ra.address_refs(dis) | ra.address_refs(rel)
    bodies = {f.name for f in funcs if f.archive == "libmesh.a" and f.section.startswith(".text")}
    public = public_names(idf) & bodies
    source = idf_source_names(idf, bodies)
    sites = {b: [] for b in bodies}
    for f in funcs:
        for callee, off, regs in call_site_args(f, bodies):
            sites[callee].append({"caller": f.name, "archive": f.archive, "offset": off, "a": regs})
    out = {}
    for b in sorted(bodies):
        why = [w for w, hit in (("public", b in public), ("idf_source", b in source),
                                ("address_taken", b in addr), ("no_caller", not sites[b])) if hit]
        out[b] = {"unconstrained": why, "sites": sorted(sites[b], key=lambda s: (s["archive"], s["caller"], s["offset"]))}
    Path(args.out).write_text(json.dumps(out, indent=0, sort_keys=True) + "\n")
    free = sum(1 for v in out.values() if v["unconstrained"])
    print(f"mesh_caller_args: {len(out)} libmesh bodies; {free} unconstrained; "
          f"{sum(len(v['sites']) for v in out.values())} call sites")


if __name__ == "__main__":
    main()
