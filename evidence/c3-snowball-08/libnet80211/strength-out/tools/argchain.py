#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reaching definitions of a register at an instruction, followed through `mv` copies, and the
CFG predecessors of chosen instructions. A thin wrapper around review-05's rd.py (unmodified,
evidence/c3-snowball-08/infeasible-review-16/argaddr_verify/rd.py), which assumes the RISC-V psABI
(a call clobbers ra/t*/a*; s0-s11 are preserved). Set RD_NO_PSABI=1 to make calls clobber s* too.

    . $IDF_PATH/export.sh   # riscv32-esp-elf-objdump/readelf on PATH
    riscv32-esp-elf-ar p .../libnet80211.a ieee80211_output.o > ieee80211_output.o
    argchain.py ieee80211_output.o ieee80211_alloc_proberesp --reach 260:a1 --preds 26,2a

--reach ADDR:REG prints the definitions of REG reaching ADDR (before it executes): ENTRY (the
value at function entry), CALL@x (clobbered by the call at x) or DEF@x (an instruction), with mv
chains expanded. --preds lists each address's CFG predecessors (jump-table targets included).
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 3,
                                "infeasible-review-16", "argaddr_verify"))
import rd  # noqa: E402


def chain(ins, IN, addr, reg):
    out = []
    for kind, da in sorted(IN[addr].get(reg, frozenset([("ENTRY", 0)]))):
        if kind != "DEF":
            out.append(kind if kind == "ENTRY" else f"{kind}@{da:#x}")
            continue
        i = ins[da]
        text = f"DEF@{da:#x} {i['mn']} {i['ops']}"
        if i["mn"] == "mv":
            text += " <- " + " | ".join(chain(ins, IN, da, i["opsl"][1]))
        out.append(text)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("member")
    ap.add_argument("function")
    ap.add_argument("--reach", action="append", default=[], metavar="ADDR:REG")
    ap.add_argument("--preds", default="", metavar="ADDR[,ADDR...]")
    a = ap.parse_args()
    ins, IN, end, ind, _ = rd.analyse(a.member, a.function)
    print(f"{a.function}: end {end:#x}, indirect jumps {ind[0]}, jump-table targets {ind[1]}")
    for spec in a.reach:
        addr, reg = spec.split(":")
        addr = int(addr, 16)
        print(f"  reach {addr:#x} {reg}: " + " | ".join(chain(ins, IN, addr, reg)))
    if a.preds:
        preds = collections.defaultdict(list)
        addrs = list(ins)
        jt = rd.jumptable_labels(a.member).get(".text." + a.function, set())
        for k, x in enumerate(addrs):
            i = ins[x]
            nxt = addrs[k + 1] if k + 1 < len(addrs) else None
            if i["exit"]:
                succ = []
            elif i["indirect"]:
                succ = sorted(jt)
            elif i["succ_kind"] == "jump":
                succ = [i["target"]]
            elif i["succ_kind"] == "cbr":
                succ = [i["target"], nxt]
            else:
                succ = [nxt]
            for t in succ:
                preds[t].append(x)
        for x in a.preds.split(","):
            x = int(x, 16)
            ps = ", ".join(f"{p:#x} {ins[p]['mn']} {ins[p]['ops']}" for p in preds[x]) or "none (function entry)"
            print(f"  preds {x:#x} ({ins[x]['mn']} {ins[x]['ops']}): {ps}")


if __name__ == "__main__":
    main()
