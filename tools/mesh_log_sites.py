#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.32"]
# ///
"""List the log calls of each retail libble_mesh.a (standard build) function.

For every bt_mesh_lib_log_{error,warn,info,debug} call this finds the format
string loaded into a0 on the paths that reach it (from the LO12 relocation to
a .rodata string), so a reconstruction's placeholder log calls can be mapped
to retail text. A format load is followed forward (both branch edges and
unconditional jumps) until a0 is overwritten or a call is reached.

    python3 -B tools/mesh_log_sites.py --output local/meshlog/retail-sites.json
"""
import argparse
import io
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from elftools.elf.elffile import ELFFile

ARCH = Path.home() / "esp/esp-idf/components/bt/esp_ble_mesh/lib/lib/esp32c3/libble_mesh.a"
LEVELS = {"bt_mesh_lib_log_error": "error", "bt_mesh_lib_log_warn": "warn",
          "bt_mesh_lib_log_info": "info", "bt_mesh_lib_log_debug": "debug"}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)$")
SECTION = re.compile(r"^Disassembly of section (\S+):")
BRANCHES = ("beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz", "bgt", "ble", "bgtu", "bleu")


def strings(elf):
    """.LCn / .rodata symbol -> (section data, value)."""
    st = elf.get_section_by_name(".symtab")
    out = {}
    for s in st.iter_symbols():
        if s["st_shndx"] in ("SHN_UNDEF", "SHN_ABS", "SHN_COMMON"):
            continue
        sec = elf.get_section(s["st_shndx"])
        if s["st_info"]["type"] == "STT_SECTION":
            out[sec.name] = (sec, 0)
        elif sec.name.startswith(".rodata"):
            out[s.name] = (sec, s["st_value"])
    return out


def c_text(syms, target):
    name, _, add = target.partition("+")
    if name not in syms:
        return None
    sec, base = syms[name]
    if not sec.name.startswith(".rodata") or sec["sh_type"] == "SHT_NOBITS":
        return None
    blob = sec.data()
    off = base + (int(add, 16) if add else 0)
    end = blob.find(b"\0", off)
    raw = blob[off:end if end >= 0 else len(blob)]
    if not all(32 <= b < 127 or b in (9, 10) for b in raw):
        return None
    return raw.decode()


def parse(dump):
    """section -> ordered list of [addr, mnemonic, operands, relocs]."""
    secs = defaultdict(list)
    cur = None
    for line in dump.splitlines():
        m = SECTION.match(line)
        if m:
            cur = m.group(1)
            continue
        if cur is None:
            continue
        m = RELOC.match(line)
        if m and secs[cur]:
            secs[cur][-1][3].append((m.group(2), m.group(3)))
            continue
        m = INSN.match(line)
        if m:
            secs[cur].append([int(m.group(1), 16), m.group(2), m.group(3), []])
    return secs


def dest(insn):
    ops = insn[2].split(",")
    if not ops or insn[1] in BRANCHES or insn[1] in ("sw", "sh", "sb", "j", "jr", "ret", "fence", "ecall", "ebreak"):
        return None
    return ops[0].strip()


def sites_of(insns, syms):
    by_addr = {i[0]: k for k, i in enumerate(insns)}
    result = []
    for k, ins in enumerate(insns):
        fmt = lc = None
        for kind, target in ins[3]:
            if kind == "R_RISCV_LO12_I" and dest(ins) == "a0":
                fmt, lc = c_text(syms, target), target
        if fmt is None:
            continue
        # follow forward
        levels, stack, seen = set(), [(k + 1, 0)], set()
        while stack:
            j, depth = stack.pop()
            while j < len(insns) and depth < 60:
                if j in seen:
                    break
                seen.add(j)
                cur = insns[j]
                callee = next((t for kind, t in cur[3] if kind == "R_RISCV_CALL_PLT"), None)
                if callee is not None:
                    if callee in LEVELS:
                        levels.add((LEVELS[callee], insns[j][0]))
                    break
                if cur[1] in ("ret", "jr") or cur[1].startswith("tail"):
                    break
                if dest(cur) == "a0" and cur[1] not in ("auipc",):
                    break
                tgt = None
                m = re.search(r"\b([0-9a-f]+) <", cur[2])
                if m:
                    tgt = by_addr.get(int(m.group(1), 16))
                if cur[1] in ("j", "c.j"):
                    if tgt is None:
                        break
                    j = tgt
                    depth += 1
                    continue
                if cur[1] in BRANCHES and tgt is not None:
                    stack.append((tgt, depth + 1))
                j += 1
                depth += 1
        for level, call in sorted(levels):
            result.append(dict(load=ins[0], call=call, level=level, fmt=fmt, lc=lc))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", type=Path, default=ARCH)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    members = subprocess.run(["ar", "t", str(args.archive)], capture_output=True, text=True, check=True).stdout.split()
    out = {}
    with __import__("tempfile").TemporaryDirectory() as td:
        for member in members:
            data = subprocess.run(["ar", "p", str(args.archive), member], capture_output=True, check=True).stdout
            path = Path(td) / member
            path.write_bytes(data)
            elf = ELFFile(io.BytesIO(data))
            syms = strings(elf)
            dump = subprocess.run(["riscv32-esp-elf-objdump", "-dr", str(path)],
                                  capture_output=True, text=True).stdout
            for sec, insns in parse(dump).items():
                if not sec.startswith(".text."):
                    continue
                calls = sum(1 for i in insns for kind, t in i[3] if kind == "R_RISCV_CALL_PLT" and t in LEVELS)
                sites = sites_of(insns, syms)
                out[f"{member}:{sec[6:]}"] = dict(log_calls=calls, sites=sites)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    total = sum(v["log_calls"] for v in out.values())
    covered = sum(len({s["call"] for s in v["sites"]}) for v in out.values())
    print(f"{len(out)} functions, {total} log calls, {covered} with a resolved format -> {args.output}")


if __name__ == "__main__":
    main()
