#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reaching definitions of one register at one instruction, over a function's CFG built from
`riscv32-esp-elf-objdump -d --no-show-raw-insn --disassemble=FN OBJ` (whole function).

    python3 reachdef.py DISASM REG SITE_HEX

Prints every instruction whose write of REG reaches SITE (ENTRY when the incoming value does).
Edges: fall-through, conditional and unconditional branch targets, `j`; `ret`, a tail call (`auipc t1`
then `jr t1`) and `jalr zero` end a path; any other `jalr`/`call` falls through and, being a call, writes every
caller-saved register (ra, t0-t6, a0-a7). An indirect jump other than a return is refused."""
import re
import sys

CALLER = {"ra", *(f"t{i}" for i in range(7)), *(f"a{i}" for i in range(8))}
BR = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz"}


def parse(path):
    ins = {}
    for line in open(path):
        m = re.match(r"\s*([0-9a-f]+):\s+(\S+)\s*([^#<]*)(?:<([^>]*)>)?", line)
        if m:
            ops = [o.strip() for o in m.group(3).split(",") if o.strip()]
            ins[int(m.group(1), 16)] = (m.group(2), ops)
    return ins


def succ(ins, order, a):
    op, ops = ins[a]
    nxt = order[order.index(a) + 1] if order.index(a) + 1 < len(order) else None
    if op in BR:
        return [int(ops[-1], 16), nxt]
    if op in ("j",):
        return [int(ops[0], 16)]
    if op == "ret" or (op == "jr") or (op == "jalr" and ops and ops[0] == "zero"):
        return []
    return [nxt]


def writes(op, ops, reg):
    if op in ("jalr", "call") or (op == "jal" and ops and ops[0] == "ra"):
        return reg in CALLER
    if op in BR or op in ("j", "ret", "jr") or op.startswith("s") and op in ("sb", "sh", "sw"):
        return False
    return bool(ops) and ops[0] == reg


def main():
    path, reg, site = sys.argv[1], sys.argv[2], int(sys.argv[3], 16)
    ins = parse(path)
    order = sorted(ins)
    for k, a in enumerate(order):
        op, ops = ins[a]
        # a tail call is `auipc t1` (R_RISCV_CALL) then `jr t1`: the path ends; any other indirect jump
        # (a jump table) is refused
        if op == "jr" and ops and ops[0] != "ra" and not (
                ops[0] == "t1" and k and ins[order[k - 1]][0] == "auipc" and ins[order[k - 1]][1][0] == "t1"):
            sys.exit(f"indirect jump at {a:#x}: refused")
    # backward search from SITE: the defs reached first along each predecessor path
    preds = {a: [] for a in order}
    for a in order:
        for s in succ(ins, order, a):
            if s is not None:
                preds[s].append(a)
    seen, defs, work = set(), set(), list(preds[site])
    while work:
        a = work.pop()
        if a in seen:
            continue
        seen.add(a)
        op, ops = ins[a]
        if writes(op, ops, reg):
            defs.add(a)
            continue
        if a == order[0] and not preds[a]:
            defs.add("ENTRY")
        work.extend(preds[a])
        if a == order[0]:
            defs.add("ENTRY")
    for d in sorted(defs, key=lambda x: -1 if x == "ENTRY" else x):
        print(d if d == "ENTRY" else f"{d:#x} {ins[d][0]} {','.join(ins[d][1])}")


if __name__ == "__main__":
    main()
