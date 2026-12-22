#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Caller-side check for PROOF-guarded-args-bt.md (bt-sweep, 2026-12-22): at every real call site of
each body (BT screen (ii)'s site list: flash libbtdm_app.a callers, ROM rev3/rev101 callers), the
argument register the body NULL-tests holds a non-NULL address of a defined object.

For each call site it lists the caller (flash: from the pinned archive's member; ROM: from the ROM
ELF, whose function symbols are present), builds the caller's control-flow graph (an indirect jump that
is not a return or tail call goes to every instruction, which fails closed), takes every definition of
the register that reaches the call, and resolves each one, following copies:
  stack   `addi r, sp, k` or a copy of sp: an address in the caller's own frame (sp is a valid,
          non-NULL stack pointer; k is small);
  symbol  an upper/lower relocation pair naming a symbol (flash): the symbol must be defined in the
          pinned archive with a non-weak binding, or be a section or local anchor of the member, or be
          assigned an internal-memory address in esp32c3.rom.ld (always linked), so the linker cannot
          resolve it to 0;
  const   (ROM) an address formed from immediates, which must lie in the C3's internal DRAM/ROM.
Anything else (a load, a call result, the caller's own incoming argument, a computed value) is OPEN
and fails the check. Output: one row per call site, with the definition kinds and symbols (no
instruction text). Exit 1 if any site is open, or if a control passes.

    python3 -B addr_args.py LIBBTDM_APP_A ROM_REV3_ELF ROM_REV101_ELF SITES.json ESP32C3_ROM_LD HELD.json > addr-args.out.txt
SITES.json: {body: {"regs": [...], "sites": [{"via", "caller", "pc"}, ...]}}, taken from screen (ii)'s full
census (it names held callers, so it stays in local/embargo; README). HELD.json ({"names", "substrings"})
makes the output write "(held)" for a held caller (and no ROM address for it).
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BR = ("beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz", "bgt", "ble",
      "bgtu", "bleu")
NODEST = BR + ("sw", "sh", "sb", "j", "jr", "ret", "fence", "ecall", "ebreak", "nop")
CALLER_SAVED = {f"a{i}" for i in range(8)} | {f"t{i}" for i in range(7)} | {"ra"}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+(\S+)\s*([^#<]*)(?:<[^>]*>)?")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\S+)\s+(\S+)")
# C3 internal memory that can hold an object: DRAM 0x3fc80000-0x3fce0000 (and the ROM-reserved DRAM
# above it up to 0x3fd00000), data-bus ROM 0x3ff00000-0x3ff20000, instruction-bus ROM 0x40000000-0x40060000.
REGIONS = ((0x3FC80000, 0x3FD00000), (0x3FF00000, 0x3FF20000), (0x40000000, 0x40060000))


def objdump(path, name, reloc):
    out = subprocess.run(["riscv32-esp-elf-objdump", "-d" + ("r" if reloc else ""), "--no-show-raw-insn",
                          f"--disassemble={name}", str(path)], capture_output=True, text=True, check=True).stdout
    insns, relocs, start, labels = [], {}, None, set()
    on = False
    for line in out.splitlines():
        m = re.match(r"^([0-9a-f]{8}) <(.+)>:$", line)
        if m:
            if m.group(2) == name:
                on = True
            elif not m.group(2).startswith(".L"):
                on = False
            if on and start is None:
                start = int(m.group(1), 16)
            if on:
                labels.add(int(m.group(1), 16))
            continue
        if not on:
            continue
        r = RELOC.match(line)
        if r:
            if r.group(2) != "R_RISCV_RELAX":
                relocs.setdefault(int(r.group(1), 16), (r.group(2), r.group(3)))
            continue
        m = INSN.match(line)
        if m:
            insns.append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    if not insns:
        raise SystemExit(f"{path}:{name}: empty listing")
    # Relocatable members carry every branch/jump-table target as a .L label (jump tables are relocated
    # .rodata words naming them); the ROM ELF has no local labels, so there every instruction counts.
    relocs["__labels__"] = sorted(labels) if reloc else [o for o, _, _ in insns]
    return insns, relocs


def ops(s):
    return [x.strip() for x in s.split(",")] if s else []


def cfg(insns, relocs):
    offs = [o for o, _, _ in insns]
    every = list(relocs["__labels__"])
    succ = {}
    for i, (o, mn, op) in enumerate(insns):
        nxt = offs[i + 1] if i + 1 < len(insns) else None
        p = ops(op)
        tgt = None
        if mn in BR or mn == "j":
            try:
                tgt = int(p[-1], 16)
            except ValueError:
                tgt = None
        if mn in BR:
            succ[o] = [x for x in (nxt, tgt) if x is not None]
        elif mn == "j":
            succ[o] = [tgt] if tgt is not None and tgt in offs else []
        elif mn == "ret":
            succ[o] = []
        elif mn == "jr":
            # a jump through a register after the frame is released (sp raised just before) is a tail call
            k, tail = i - 1, False
            while k >= 0 and insns[k][1] not in BR + ("j", "jal", "jalr"):
                q = ops(insns[k][2])
                if insns[k][1] == "addi" and q[:2] == ["sp", "sp"] and int(q[2], 0) > 0:
                    tail = True
                    break
                k -= 1
            succ[o] = [] if tail else every   # unknown indirect jump: every label (fails closed)
        else:
            succ[o] = [nxt] if nxt is not None else []
    return succ


def dest(mn, op):
    if mn in NODEST:
        return None
    if mn in ("jal", "jalr", "call"):
        return "CALL"
    p = ops(op)
    return p[0] if p else None


def defs_at(insns, succ, at, reg):
    pred = {}
    for o, ss in succ.items():
        for s in ss:
            pred.setdefault(s, []).append(o)
    m = {o: (mn, op) for o, mn, op in insns}
    first = insns[0][0]
    out, seen, todo = set(), set(), list(pred.get(at, []))
    if at == first:
        out.add("ENTRY")
    while todo:
        o = todo.pop()
        if o in seen:
            continue
        seen.add(o)
        mn, op = m[o]
        d = dest(mn, op)
        if d == reg or (d == "CALL" and reg in CALLER_SAVED):
            out.add(o)
            continue
        if o == first:
            out.add("ENTRY")
        todo += pred.get(o, [])
    return out


def resolve(insns, succ, relocs, o, reg, depth=0):
    """A list of (kind, detail) for the value reg holds right after instruction o."""
    if o == "ENTRY":
        return [("OPEN", f"incoming {reg}")]
    if depth > 6:
        return [("OPEN", "deep")]
    mn, op = next((mn, op) for x, mn, op in insns if x == o)
    p = ops(op)

    def src(r):
        res = []
        for d in defs_at(insns, succ, o, r):
            res += resolve(insns, succ, relocs, d, r, depth + 1)
        return res or [("OPEN", "no definition")]

    rel = relocs.get(o)
    if mn == "mv":
        if p[1] == "sp":
            return [("stack", 0)]
        return src(p[1])
    if mn == "addi":
        if p[1] == "sp":
            return [("stack", int(p[2], 0))]
        if rel and rel[0].startswith("R_RISCV_LO12"):
            return [("symbol", rel[1])]
        out, imm = [], int(p[2], 0)
        for k, v in src(p[1]):
            if k in ("stack", "const"):
                out.append((k, v + imm))
            elif k in ("symbol", "symbol+"):
                out.append(("symbol+" if imm else k, v))
            else:
                out.append((k, v))
        return out
    if mn == "lui":
        if rel:
            return [("symbol", rel[1])]
        return [("const", int(p[1], 0) << 12)]
    if mn in ("li", "c.li"):
        return [("const", int(p[1], 0) & 0xFFFFFFFF)]
    return [("OPEN", f"{mn} result")]


def member_of(lib, d):
    """function name -> member file, and the archive's defined symbols with their binding."""
    out = subprocess.run(["riscv32-esp-elf-nm", "-A", str(lib)], capture_output=True, text=True, check=True).stdout
    func, syms = {}, {}
    for line in out.splitlines():
        m = re.match(r"^[^:]+:([^:]+):([0-9a-f]*)\s+(\S)\s+(\S+)$", line)
        if not m:
            continue
        mem, _, t, name = m.groups()
        if t in "Tt":
            func.setdefault(name, mem)
        syms.setdefault(name, set()).add(t)
    return func, syms


ROMLD = {}


def load_romld(path):
    for line in Path(path).read_text().splitlines():
        m = re.match(r"^\s*(?:PROVIDE\s*\(\s*)?(\w+)\s*=\s*(0x[0-9a-fA-F]+)", line)
        if m:
            ROMLD[m.group(1)] = int(m.group(2), 16)


def site_ok(kinds, syms):
    bad = []
    for k, v in kinds:
        if k == "stack":
            continue
        if k in ("symbol", "symbol+"):
            name = re.sub(r"\+0x[0-9a-f]+$", "", v)
            t = syms.get(name, set())
            if name.startswith(".") or name.startswith(".L"):
                continue
            if not t - {"U"} and any(lo <= ROMLD.get(name, 0) < hi for lo, hi in REGIONS):
                continue
            if not (t & set("DdBbRrTtGgSs")) or (t & set("wWvV") and not t & set("DdBbRrTt")):
                bad.append(f"{v}: not a strongly defined symbol ({''.join(sorted(t)) or 'undefined'})")
            continue
        if k == "const":
            if not any(lo <= v < hi for lo, hi in REGIONS):
                bad.append(f"{v:#x}: not an internal-memory address")
            continue
        bad.append(f"{k}: {v}")
    return bad


def main():
    lib, rom3, rom101, sites = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), json.load(open(sys.argv[4]))
    load_romld(sys.argv[5])
    held = json.load(open(sys.argv[6])) if len(sys.argv) > 6 else {"names": [], "substrings": []}

    def shown_name(n):
        return "(held)" if n in held["names"] or any(x in n for x in held["substrings"]) else n
    print("# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>")
    print("# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0")
    print("# python3 -B addr_args.py (pinned libbtdm_app.a, sdk/c3-radio-archives.sha256)")
    fails = 0
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ar", "x", str(lib.resolve())], cwd=d, check=True)
        func, syms = member_of(lib, d)
        rows = []
        for body, spec in sorted(sites.items()):
            for s in spec["sites"]:
                via, caller, pc = s["via"], s["caller"], int(s["pc"], 16)
                if via.startswith("flash"):
                    path = Path(d) / func[caller]
                    insns, relocs = objdump(path, caller, True)
                    base = insns[0][0]
                    at = base + pc
                else:
                    path = {"rev3": rom3, "rev101": rom101}[via.split(":")[0]]
                    insns, relocs = objdump(path, caller, False)
                    at = pc
                succ = cfg(insns, relocs)
                if at not in succ:
                    rows.append((body, via, caller, s["pc"], "?", ["call site not found"]))
                    fails += 1
                    continue
                for reg in spec["regs"]:
                    kinds = []
                    for x in defs_at(insns, succ, at, reg):
                        kinds += resolve(insns, succ, relocs, x, reg)
                    bad = site_ok(kinds, syms) if kinds else ["no definition"]
                    fails += bool(bad)
                    shown = sorted({f"{k}:{v:#x}" if isinstance(v, int) and k == "const" else f"{k}:{v}" for k, v in kinds})
                    rows.append((body, via, caller, s["pc"], reg, shown if not bad else ["FAIL"] + bad))
        for r in rows:
            pc = r[3] if r[1].startswith("flash") or shown_name(r[2]) != "(held)" else "?"
            print(f"{r[0]} {r[4]} <- {r[1]} {shown_name(r[2])}+{pc}: {', '.join(map(str, r[5]))}")
        # Controls (each must be refused): a register set by a load, a symbol that is only weakly
        # defined, an address constant outside internal memory, and the caller's incoming argument.
        ctl = [([("OPEN", "lw result")], {}), ([("symbol", "w_ctl")], {"w_ctl": {"w"}}),
               ([("const", 0x10)], {}), ([("OPEN", "incoming a0")], {}),
               ([("symbol", "u_ctl_not_in_rom_ld")], {"u_ctl_not_in_rom_ld": {"U"}})]
        for i, (k, sy) in enumerate(ctl):
            hit = bool(site_ok(k, sy))
            fails += not hit
            print(f"control k{i + 1}: " + ("refused as expected" if hit else "PASSED (control failed)"))
        # Caller-side mutants (each must be refused), applied to the parsed listing of a real caller and run
        # through the whole definition collection (review 91's m1, plus a NULL constant):
        #  m1  the address-type argument loaded from the stack slot instead of passing its address;
        #  m2  the object base register set to the constant 0 instead of the symbol's upper part.
        for name, caller, at, mut_mn, mut_ops, call, reg in (
                ("m1", "hci_le_add_dev_to_wlst_cmd_handler", 0x4c, "lbu", "a1,7(sp)", 0x52, "a1"),
                ("m2", "r_sch_arb_insert", 0x128, "li", "s1,0", 0x13e, "a0")):
            insns, relocs = objdump(Path(d) / func[caller], caller, True)
            assert any(o == at for o, _, _ in insns), (name, at)
            insns = [(o, mut_mn, mut_ops) if o == at else (o, mn, op) for o, mn, op in insns]
            relocs = {k: v for k, v in relocs.items() if k != at}
            succ = cfg(insns, relocs)
            kinds = []
            for x in defs_at(insns, succ, call, reg):
                kinds += resolve(insns, succ, relocs, x, reg)
            bad = site_ok(kinds, syms) if kinds else ["no definition"]
            fails += not bad
            print(f"control {name} {caller}+{at:#x}: " + ("refused as expected: " + "; ".join(map(str, bad)) if bad
                                                          else "PASSED (control failed)"))
    print(f"failures: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
