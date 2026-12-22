#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Body-side check for PROOF-constant-args.md class F (phy-sweep, 2026-12-22): at each listed
branch site, the register the branch tests still holds the incoming argument register's value.

For each (body, site, register, argument) it builds the body's control-flow graph from the
pinned libphy.a listing (fall-through, branch and jump targets from relocations or the encoded
target; an indirect jump other than a return or a relocated tail call goes to every label, which
fails closed) and checks:
  D  the entry copy (the one instruction that copies the argument into the register; none when
     the register is the argument itself) lies on every path from entry to the site: with the copy
     removed, the site is unreachable from entry; and (I, added after review 84) the argument is
     intact at the copy: no write of the argument register (a call counts) lies on a path from entry
     to the copy, and the copy lies on no cycle;
  K  no other write of the register reaches the site: from each other write (an instruction with
     the register as destination, and, for an a/t register, every call) the site is unreachable.
     Callee-saved s registers survive calls (RISC-V psABI; every callee is compiled code).
Output: one row per site with the copy's offset and the offsets of the other writes (no
instruction text). Exit 1 if any check fails.

    python3 -B site_regs.py LIBPHY_A > site-regs.out.txt     (riscv32-esp-elf-objdump on PATH)"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# (member, body, site, register tested at the site, incoming argument it must still hold)
# (member, body, site, register tested, incoming argument it must still hold, the argument's in-domain
# constant (callsite-args.out.txt), the in-domain successor (the outcome the regrade reached))
SITES = [
    ("phy_rx_gain.o", "gen_rx_gain_table", 0xd8, "s7", "a6", 0, 0x108),
    ("phy_rx_gain.o", "gen_rx_gain_table", 0x10c, "s7", "a6", 0, 0x122),
    ("phy_tx_cal.o", "get_power_atten", 0x98, "s4", "a4", 0, 0xb6),
    ("phy_rx_cal.o", "get_rfcal_rxiq_data", 0x4a, "s7", "a2", 0, 0x64),
    ("phy_rx_cal.o", "rxiq_get_mis", 0xfe, "s6", "a2", 0, 0x136),
    ("phy_rx_cal.o", "pbus_rx_dco_cal", 0x140, "s10", "a4", 0, 0x170),
    ("phy_rx_cal.o", "pbus_rx_dco_cal", 0x2f2, "s9", "a3", 0, 0x314),
    ("phy_rx_cal.o", "pbus_rx_dco_cal", 0x314, "s10", "a4", 0, 0x328),
    ("phy_rx_cal.o", "pbus_rx_dco_cal", 0x330, "s9", "a3", 0, 0x344),
    ("phy_init.o", "phy_rfcal_data_sub", 0x2c, "a1", "a1", 1, 0x2e),
    ("phy_rfpll.o", "ram2_rfpll_cap_correct", 0x8e, "s6", "a1", 1, 0x162),
    ("phy_rfpll.o", "ram2_rfpll_cap_correct", 0x108, "s6", "a1", 1, 0x10c),
    ("phy_tx_cal.o", "rfcal_pwrctrl", 0x12c, "s4", "a7", 0, 0x15a),
    ("phy_tx_cal.o", "rfcal_pwrctrl", 0x1ee, "s4", "a7", 0, 0x1f2),
    ("phy_tx_cal.o", "rfcal_txcap", 0xa2, "s6", "a2", 0, 0xba),
    ("phy_tx_cal.o", "rfcal_txcap", 0xf0, "s6", "a2", 0, 0x106),
    ("phy_rx_cal.o", "set_rx_gain_cal_dc", 0x15e, "s7", "a0", 0, 0x17a),
    ("phy_rx_cal.o", "set_rx_gain_cal_iq", 0x50, "a0", "a0", 0, 0x82),
    ("phy_rx_cal.o", "set_rx_gain_cal_iq", 0x1b6, "s5", "a3", 0, 0x206),
    ("phy_rx_cal.o", "set_rx_gain_cal_iq", 0x264, "s5", "a3", 0, 0x286),
    ("phy_rx_cal.o", "set_rx_gain_cal_iq", 0x2a4, "s8", "a0", 0, 0x2c0),
    ("phy_tx_cal.o", "txdc_cal_init", 0x76, "s3", "a3", 0, 0x9a),
]
# Controls, each of which must FAIL: a register the body rewrites in a loop before the site (s0, the
# outer loop index, starts at a1 and is incremented); a wrong constant for a real site (the outcome
# check must catch it); and review 84's mutants of gen_rx_gain_table, applied to the parsed listing:
# M1 clobbers the argument before its copy (0x3c, which copies a4, rewritten to write a6), M2
# writes the tested register inside the loop (0x9a rewritten to load a constant into s7).
CONTROLS = [("phy_rx_cal.o", "set_rx_gain_cal_dc", 0x10a, "s0", "a1", 0, 0x318, None),
            ("phy_rx_gain.o", "gen_rx_gain_table", 0xd8, "s7", "a6", 1, 0x108, None),
            ("phy_rx_gain.o", "gen_rx_gain_table", 0xd8, "s7", "a6", 0, 0x108, (0x3c, "mv", "a6,a4")),
            ("phy_rx_gain.o", "gen_rx_gain_table", 0xd8, "s7", "a6", 0, 0x108, (0x9a, "li", "s7,1"))]

BRANCHES = ("beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz")
NODEST = BRANCHES + ("sw", "sh", "sb", "j", "jr", "ret", "jalr", "jal", "fence", "ecall", "ebreak")
CALLER_SAVED = {f"a{i}" for i in range(8)} | {f"t{i}" for i in range(7)} | {"ra"}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+(\S+)\s*([^#]*)")
RELOC = re.compile(r"^\s*([0-9a-f]+):\s+(R_RISCV_\S+)\s+(\S+)")
SYM = re.compile(r"^([0-9a-f]{8}) <(.+)>:$")


def listing(lib, member, body):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ar", "x", str(Path(lib).resolve()), member], cwd=d, check=True)
        out = subprocess.run(["riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", f"--disassemble={body}",
                              str(Path(d) / member)], capture_output=True, text=True, check=True).stdout
    insns, labels, relocs, start, on = [], set(), {}, None, False
    for line in out.splitlines():
        m = SYM.match(line)
        if m:
            if m.group(2) == body:
                start, on = int(m.group(1), 16), True
            if on:
                labels.add(int(m.group(1), 16) - start)
            continue
        if not on:
            continue
        r = RELOC.match(line)
        if r:
            if r.group(2) != "R_RISCV_RELAX":
                relocs.setdefault(int(r.group(1), 16) - start, (r.group(2), r.group(3)))
            continue
        m = INSN.match(line)
        if m:
            insns.append((int(m.group(1), 16) - start, m.group(2), m.group(3).strip()))
    return insns, labels, relocs


def cfg(insns, labels, relocs):
    offs = [o for o, _, _ in insns]
    succ = {}
    for i, (o, mn, ops) in enumerate(insns):
        nxt = offs[i + 1] if i + 1 < len(insns) else None
        tgt = None
        m = re.search(r"\b([0-9a-f]+) <", ops)
        if m:
            tgt = int(m.group(1), 16)
        if mn in BRANCHES:
            succ[o] = [x for x in (nxt, tgt) if x is not None]
        elif mn == "j":
            succ[o] = [tgt]
        elif mn == "ret":
            succ[o] = []
        elif mn == "jr":
            prev = insns[i - 1][0] if i else None
            tail = prev is not None and relocs.get(prev, ("",))[0] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT")
            # a jump through a register after the frame is released (sp raised in the same block) is a
            # tail call through a function pointer
            k = i - 1
            while not tail and k >= 0 and insns[k][0] not in labels and insns[k][1] not in BRANCHES + ("j",):
                tail = insns[k][1] == "addi" and insns[k][2].replace(" ", "").startswith("sp,sp,") \
                    and int(insns[k][2].split(",")[2], 0) > 0
                k -= 1
            succ[o] = [] if tail else sorted(labels)   # unknown indirect jump: every label (fails closed)
        else:
            succ[o] = [nxt] if nxt is not None else []
    return succ


def reaches(succ, src_succs, site, removed=None):
    seen, todo = set(), list(src_succs)
    while todo:
        x = todo.pop()
        if x == site:
            return True
        if x in seen or x == removed:
            continue
        seen.add(x)
        todo += succ.get(x, [])
    return False


def outcome(insns, site, const):
    """The successor a beqz/bnez at SITE takes when its register holds CONST (None: other shape)."""
    i = next(k for k, x in enumerate(insns) if x[0] == site)
    mn, ops = insns[i][1], insns[i][2]
    tgt = int(re.search(r"\b([0-9a-f]+) <", ops).group(1), 16)
    fall = insns[i + 1][0]
    if mn == "beqz":
        return tgt if const == 0 else fall
    if mn == "bnez":
        return tgt if const != 0 else fall
    return None


def check(lib, member, body, site, reg, arg, const, reached, mutate=None):
    insns, labels, relocs = listing(lib, member, body)
    if mutate:   # controls: replace one instruction (offset, mnemonic, operands) in the parsed listing
        insns = [(o, mutate[1], mutate[2]) if o == mutate[0] else (o, mn, ops) for o, mn, ops in insns]
    succ = cfg(insns, labels, relocs)
    # Induction: if the site always sees the constant, its other arm is never taken; so the check runs
    # on the graph without that edge (writes reachable only through it do not count).
    taken = outcome(insns, site, const)
    succ[site] = [x for x in succ[site] if x == reached]
    live = set()
    todo = [0]
    while todo:
        x = todo.pop()
        if x in live:
            continue
        live.add(x)
        todo += succ.get(x, [])
    copies, writes = [], []
    for o, mn, ops in insns:
        dst = ops.split(",")[0].strip() if ops else ""
        is_call = mn in ("jalr", "jal") or (mn == "jr" and False)
        if mn not in NODEST and dst == reg:
            src = [x.strip() for x in ops.split(",")]
            if mn == "mv" and len(src) == 2 and src[1] == arg and reg != arg:
                copies.append(o)
            else:
                writes.append(o)
        elif is_call and reg in CALLER_SAVED:
            writes.append(o)
    d_ok = True
    if reg != arg:
        d_ok = len(copies) == 1 and not reaches(succ, [0], site, removed=copies[0])
        if d_ok:
            c = copies[0]
            # I: the argument register is intact at the copy: no write of it (calls clobber every a
            # register) lies on a path from entry to the copy, and the copy is on no cycle (it runs once).
            arg_writes = [o for o, mn, ops in insns
                          if o != c and ((mn not in NODEST and ops and ops.split(",")[0].strip() == arg)
                                         or mn in ("jal", "jalr"))]
            d_ok = not reaches(succ, succ.get(c, []), c) and not any(
                (w == 0 or reaches(succ, [0], w, removed=c)) and reaches(succ, succ.get(w, []), c)
                for w in arg_writes)
    k_bad = [w for w in writes if w in live and reaches(succ, succ.get(w, []), site)]
    if taken != reached:
        k_bad.append(f"outcome {taken if taken is None else hex(taken)} != reached")
    return copies, writes, d_ok, k_bad


def main():
    lib = sys.argv[1]
    fails = 0
    for member, body, site, reg, arg, const, reached in SITES:
        copies, writes, d_ok, k_bad = check(lib, member, body, site, reg, arg, const, reached)
        ok = d_ok and not k_bad
        fails += not ok
        print(f"{body} 0x{site:x} {reg}<-{arg}={const} -> 0x{reached:x}: copy {[hex(c) for c in copies]} other writes "
              f"{[hex(w) for w in writes]} D={'ok' if d_ok else 'FAIL'} K={'ok' if not k_bad else 'FAIL ' + str([hex(w) if isinstance(w, int) else w for w in k_bad])}")
    for member, body, site, reg, arg, const, reached, mutate in CONTROLS:
        copies, writes, d_ok, k_bad = check(lib, member, body, site, reg, arg, const, reached, mutate)
        hit = bool(k_bad) or not d_ok
        if not d_ok:
            k_bad = k_bad + ["D/I"]
        fails += not hit
        print(f"control {body} 0x{site:x} {reg}<-{arg}={const}: {'fails as expected ' + str([hex(w) if isinstance(w, int) else w for w in k_bad]) if hit else 'PASSED (control failed)'}")
    print(f"failures: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
