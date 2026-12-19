#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reaching-definition and CFG-predecessor queries on one function of a retail object.

The snowball 07 proofs' "only definition" and "only predecessor / entered only from" claims come
from this tool:

    python3 cfgq.py MEMBER.o FUNC [OFF:REG ...] [--preds OFF ...]

- `OFF:REG` prints every definition of REG that reaches the instruction at OFF (before it runs),
  from review 05's rd.py `analyse()`:
  - (`DEF`, addr, operands) for an instruction that writes REG;
  - (`CALL`, addr) for a call that clobbers it;
  - `ENTRY` for the value on entry.
- `--preds OFF` prints every CFG predecessor of OFF:
  - a branch or jump that targets it;
  - a conditional branch whose fall-through it is;
  - a straight-line instruction directly before it.
  An instruction that ends the function (`ret`, a tail call) is no predecessor. Any indirect jump
  (`jr`/`jalr` through a register, not a call) in the function is reported as `INDIRECT@addr`,
  conservatively, for every OFF, since its targets are unknown.

rd.py comes from RD (a file path); the default is the tracked review-05 copy. Needs
riscv32-esp-elf-objdump and readelf on PATH. tools/test_cfgq.py checks a known fall-through
predecessor and an indirect jump.
"""
import argparse
import importlib.util
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
RD_DEFAULT = HERE.parents[1] / "logguards/tools/review-05/rd.py"


def load_rd():
    spec = importlib.util.spec_from_file_location("rd", os.environ.get("RD", str(RD_DEFAULT)))
    rd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rd)
    return rd


def reaching(rd, member, func, at, reg):
    ins, IN, *_ = rd.analyse(member, func)
    out = []
    for kind, d in sorted(IN[at].get(reg, frozenset([("ENTRY", 0)])), key=lambda x: x[1]):
        text = ins[d]["text"].split("\t")[-1] if d in ins else ""
        out.append((kind, hex(d), text))
    return out


def preds(rd, member, func, target):
    ins, _labels = rd.disasm(member, func)
    addrs = list(ins)
    for a in addrs:
        rd.semantics(ins[a], ins)
    out = []
    for k, a in enumerate(addrs):
        i = ins[a]
        nxt = addrs[k + 1] if k + 1 < len(addrs) else None
        if i["exit"]:
            continue
        if i["indirect"]:
            out.append(f"INDIRECT@{a:#x}")
        elif i["succ_kind"] == "jump":
            if i["target"] == target:
                out.append(hex(a))
        elif i["succ_kind"] == "cbr":
            if i["target"] == target or nxt == target:
                out.append(hex(a))
        elif i["succ_kind"] == "fall" and nxt == target:
            out.append(hex(a))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("member")
    ap.add_argument("func")
    ap.add_argument("queries", nargs="*", metavar="OFF:REG")
    ap.add_argument("--preds", nargs="*", default=[], metavar="OFF")
    a = ap.parse_args(argv)
    rd = load_rd()
    for q in a.queries:
        off, reg = q.split(":")
        print(f"{int(off, 16):#x} {reg}: {reaching(rd, a.member, a.func, int(off, 16), reg)}")
    for off in a.preds:
        print(f"preds of {int(off, 16):#x}: {preds(rd, a.member, a.func, int(off, 16))}")


if __name__ == "__main__":
    main()
