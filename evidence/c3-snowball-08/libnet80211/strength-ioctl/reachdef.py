#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reaching definitions of one register at one site of a retail RV32 body.

Reads `riscv32-esp-elf-objdump -d --disassemble=NAME MEMBER.o` output (relocations optional) for
one function and prints every instruction whose write to REG reaches SITE, plus the predecessors of
every block on the way. Used by the proofs in this directory to show that a compare at SITE sees a
register whose possible values are already fixed by earlier tests.

    python3 -B reachdef.py LISTING.txt REG SITE [--entry-defined]

Model (conservative): control flows by fall-through, conditional branches, `j`/`jal x0`; `ret`, `jr`
and self-jumps end a path; a call (`jal ra`, or `jalr rs` with one operand, objdump's spelling of `jalr ra,0(rs)`) is treated as writing
every caller-saved register (ra, t0-t6, a0-a7) and preserving s0-s11, sp, gp, tp, as the psABI
requires of every callee. Any instruction whose first operand is REG writes it (stores and
branches excluded). An indirect jump other than `ret` makes the script refuse (exit 2).
"""
import re
import sys

ABI_CALLER_SAVED = {"ra"} | {f"t{i}" for i in range(7)} | {f"a{i}" for i in range(8)}
BRANCHES = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz",
            "bgt", "ble", "bgtu", "bleu"}
NO_DEST = BRANCHES | {"sw", "sh", "sb", "j", "ret", "jr", "nop", "fence", "ecall", "ebreak", "c.sw"}
LINE = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{4,8}\s+)+([a-z.]+)\s*(.*)$")


def parse(path):
    insns = []
    for raw in open(path):
        m = LINE.match(raw.rstrip())
        if m:
            off, op, args = int(m.group(1), 16), m.group(2), m.group(3).split("#")[0].strip()
            insns.append((off, op, args, raw.strip()))
    return insns


def successors(i, insns):
    off, op, args, _ = insns[i]
    nxt = [insns[i + 1][0]] if i + 1 < len(insns) else []
    target = None
    t = re.search(r"\b([0-9a-f]+) <", args) or re.search(r",\s*([0-9a-f]+)$", args) or re.match(r"([0-9a-f]+)$", args)
    if t:
        target = int(t.group(1), 16)
    if op in BRANCHES:
        return nxt + [target]
    if op == "j" or (op == "jal" and args.startswith("zero")):
        return [] if target == off else [target]
    if op in ("ret",):
        return []
    if op == "jalr" and "," in args and not args.startswith("ra"):
        raise SystemExit(f"indirect jump at {off:#x}: {insns[i][3]} (refusing)")
    if op == "jr":
        if args.startswith("t1"):  # tail call (auipc t1 + jr t1): leaves the body
            return []
        raise SystemExit(f"indirect jump at {off:#x}: {insns[i][3]} (refusing)")
    return nxt


def writes(reg, op, args):
    if op in NO_DEST or op.startswith("s") and op in ("sw", "sh", "sb"):
        return False
    dest = args.split(",")[0].strip() if args else ""
    return dest == reg


def is_call(op, args):
    # `jalr rs` (one operand, objdump's spelling of jalr ra,0(rs)) and `jal ra,...` link through ra.
    return (op == "jalr" and ("," not in args or args.startswith("ra"))) or (op == "jal" and args.startswith("ra"))


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    insns = parse(sys.argv[1])
    reg, site = sys.argv[2], int(sys.argv[3], 16)
    index = {off: i for i, (off, *_rest) in enumerate(insns)}
    preds = {off: [] for off, *_rest in insns}
    for i in range(len(insns)):
        for s in successors(i, insns):
            if s not in index:
                raise SystemExit(f"successor {s:#x} of {insns[i][0]:#x} is outside the listing")
            preds[s].append(insns[i][0])
    # Backward search from the site: every path back to the latest write of reg (or entry).
    found, seen, stack = set(), set(), list(preds[site])
    entry_reaches = False
    while stack:
        p = stack.pop()
        if p in seen:
            continue
        seen.add(p)
        i = index[p]
        off, op, args, text = insns[i]
        if writes(reg, op, args):
            found.add(text)
            continue
        if is_call(op, args) and reg in ABI_CALLER_SAVED:
            found.add(f"{text}   [call clobbers {reg}]")
            continue
        if i == 0:
            entry_reaches = True
        stack.extend(preds[p])
    print(f"site {site:#x}: definitions of {reg} that reach it:")
    for t in sorted(found, key=lambda s: int(s.split(":")[0], 16)):
        print("  " + t)
    if entry_reaches:
        print(f"  <function entry value of {reg}>")
    print(f"predecessors of {site:#x}: {[hex(p) for p in preds[site]]}")
    print(f"instructions visited on the backward search: {len(seen)}")


if __name__ == "__main__":
    main()
