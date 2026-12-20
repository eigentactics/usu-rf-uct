#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Every reference to a data symbol, including those made through section anchors.

    python3 anchorrefs.py SYMBOL [SYMBOL ...] [--json OUT] --archives A.a [B.a ...]

(`--archives` takes every following argument, so put it last.)

A symbol-name relocation scan misses references that go through a local alias of the symbol's
section: `.LANCHORn`, or the section symbol itself. GCC emits these inside the defining member, as
with `g_offchan_packet_lifetime` (`wl_offchan.o` `.LANCHOR18`) and `lmacConfMib`. For each SYMBOL
this tool:
1. finds its definition(s): member, section index, value and size (`readelf -sW`);
2. lists every local symbol in that same section of that member (anchors and the section symbol);
3. lists every relocation, in every member of every archive, against SYMBOL by name or, in the
   defining member, against one of those local aliases whose relocation addend (alias value plus
   addend) falls inside [value, value + size), and every address computation (LO12 on addi) through such
   an alias whatever its addend ("addr-alias": a later memory offset can still reach the object;
   review 40). Relocations in code sections (flag X, so `.text.*` and the
   IRAM sections such as `.wifi0iram.*`) get the instruction at the relocated offset. Relocations in
   data sections (R_RISCV_32 and others) are listed as address escapes.

Each instruction-relocation line is classified by its mnemonic: `store` (sb/sh/sw with a LO12_S
relocation), `load`, `addr` (an address computation: lui/auipc/addi, whose result a later
instruction uses), or `other`. An `addr` line is not a store, but its register may be used for one,
so every `addr` line must be followed by hand or with a flow tool (review 29's nvsscan.py or review
32's flow.py, given the alias names printed here).
"""
import argparse
import json
import os
import re
import subprocess
import tempfile

OBJDUMP = "riscv32-esp-elf-objdump"
READELF = "riscv32-esp-elf-readelf"


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def symbols(obj):
    """[(num, value, size, type, bind, ndx, name)] from readelf -sW."""
    out = []
    for line in run(READELF, "-sW", obj).splitlines():
        m = re.match(r"\s*(\d+):\s+([0-9a-f]+)\s+(\d+)\s+(\w+)\s+(\w+)\s+\w+\s+(\w+)\s+(\S+)?", line)
        if m:
            out.append((int(m[1]), int(m[2], 16), int(m[3]), m[4], m[5], m[6], m[7] or ""))
    return out


def sections(obj):
    """{index: name} from readelf -SW."""
    return {k: v[0] for k, v in sections_flags(obj).items()}


def sections_flags(obj):
    """{index: (name, flags)} from readelf -SW; flags contain X for code."""
    out = {}
    for line in run(READELF, "-SW", obj).splitlines():
        m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)\s+\S+\s+[0-9a-f]+\s+[0-9a-f]+\s+[0-9a-f]+\s+[0-9a-f]+\s+([A-Za-z]*)\s", line)
        if m:
            out[m[1]] = (m[2], m[3])
    return out


def relocs(obj):
    """[(section_name, offset, type, symbol, addend)] from readelf -rW."""
    out, sec = [], None
    for line in run(READELF, "-rW", obj).splitlines():
        m = re.match(r"Relocation section '\.rela(\S+)'", line)
        if m:
            sec = m[1]
            continue
        m = re.match(r"([0-9a-f]+)\s+[0-9a-f]+\s+(R_RISCV_\w+)\s+([0-9a-f]+)\s+(\S+)\s*([+-])\s*([0-9a-f]+)", line)
        if m and sec:
            add = int(m[6], 16) * (1 if m[5] == "+" else -1)
            out.append((sec, int(m[1], 16), m[2], m[4], add))
    return out


def insns(obj, sec):
    """{offset: text} for one text section."""
    out = {}
    try:
        txt = run(OBJDUMP, "-d", "--no-show-raw-insn", "-j", sec, obj)
    except subprocess.CalledProcessError:
        return out
    for line in txt.splitlines():
        m = re.match(r"\s+([0-9a-f]+):\s+(.*)$", line)
        if m:
            out[int(m[1], 16)] = m[2].strip()
    return out


def classify(text, rtype):
    mn = text.split()[0] if text else ""
    if mn in ("sb", "sh", "sw") and rtype in ("R_RISCV_LO12_S", "R_RISCV_PCREL_LO12_S"):
        return "store"
    if mn in ("lb", "lbu", "lh", "lhu", "lw"):
        return "load"
    if mn in ("lui", "auipc", "addi", "mv", "c.lui", "c.addi"):
        return "addr"
    if mn in ("sb", "sh", "sw"):
        return "store"
    return "other"


def scan(archives, names):
    res = {n: {"definitions": [], "aliases": [], "refs": []} for n in names}
    with tempfile.TemporaryDirectory() as tmp:
        members = []
        for k, a in enumerate(archives):
            # numbered: two pinned archives share a basename (libble_mesh.a and log_compressed/)
            d = os.path.join(tmp, f"{k:02d}-{os.path.basename(a)}")
            os.makedirs(d)
            subprocess.run(["riscv32-esp-elf-ar", "x", os.path.abspath(a)], cwd=d, check=True)
            for m in sorted(os.listdir(d)):
                members.append((os.path.basename(a), m, os.path.join(d, m)))
        # definitions and their section aliases
        alias = {}  # (archive, member) -> {alias_name: (sym, value_lo, value_hi, alias_value)}
        for arch, mem, path in members:
            syms = symbols(path)
            secs = sections(path)
            for num, val, size, typ, bind, ndx, name in syms:
                if name in names and ndx not in ("UND", "ABS", "COM"):
                    res[name]["definitions"].append(
                        {"archive": arch, "member": mem, "section": secs.get(ndx, ndx), "value": val, "size": size})
                    for n2, v2, s2, t2, b2, x2, nm2 in syms:
                        if x2 == ndx and b2 == "LOCAL" and nm2 and nm2 != name:
                            alias.setdefault((arch, mem), {})[nm2] = (name, val, val + max(size, 1), v2)
                            res[name]["aliases"].append({"archive": arch, "member": mem, "alias": nm2, "value": v2})
        # references
        for arch, mem, path in members:
            rs = relocs(path)
            if not rs:
                continue
            code = {name for name, flags in sections_flags(path).values() if "X" in flags}
            am = alias.get((arch, mem), {})
            cache = {}
            for sec, off, rtype, sym, add in rs:
                hit = None
                if sym in names:
                    hit = (sym, sym)
                outside = False
                if sym in am and sym not in names:
                    target, lo, hi, av = am[sym]
                    if lo <= av + add < hi or rtype.endswith("_HI20"):
                        # HI20 addends name a page, so a HI20 through an alias is listed and paired
                        # with its LO12 by the reader; LO12 addends must land inside the object.
                        hit = (target, sym)
                    elif rtype.endswith("_LO12_I") and sec in code:
                        # An address formed from the alias with an addend outside the object can
                        # still reach it through a later memory offset (review 40's control:
                        # addi %lo(.LANCHOR0), then lw 8(a4)). Listed when it is an address
                        # computation ("addr-alias"), so it is followed by hand like any addr line.
                        hit, outside = (target, sym), True
                if not hit:
                    continue
                target, via = hit
                if sec in code:
                    if sec not in cache:
                        cache[sec] = insns(path, sec)
                    text = cache[sec].get(off, "")
                    kind = classify(text, rtype)
                    if outside:
                        if kind != "addr":
                            continue   # a load or store of another object in the section
                        kind = "addr-alias"
                else:
                    text, kind = "", "data-escape"
                res[target]["refs"].append({"archive": arch, "member": mem, "section": sec, "offset": hex(off),
                                            "reloc": rtype, "via": via, "addend": add, "insn": text, "kind": kind})
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archives", nargs="+", required=True)
    ap.add_argument("--json")
    ap.add_argument("names", nargs="+")
    a = ap.parse_args()
    res = scan(a.archives, set(a.names))
    for n in a.names:
        r = res[n]
        print(f"== {n}: defined {[(d['archive'], d['member'], d['section']) for d in r['definitions']]}")
        print(f"   aliases: {sorted({x['alias'] for x in r['aliases']})}")
        for x in r["refs"]:
            if x["kind"] in ("load",) and x["via"] == n:
                continue
            print(f"   {x['kind']:12s} {x['archive']}:{x['member']} {x['section']}+{x['offset']} "
                  f"{x['reloc']} via {x['via']}{x['addend']:+d}  {x['insn']}")
        nload = sum(1 for x in r["refs"] if x["kind"] == "load" and x["via"] == n)
        print(f"   ({nload} by-name loads not shown)")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(res, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
