#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (i), input 1 (C3 snowball 08, coordinator approval 2026-12-19).
    python3 tools/mesh_stub_callers.py MEMBER_DIR oracle/rv32/w5x_stub_callers.json CALLEES.txt
(MEMBER_DIR: libmesh.a extracted with ar x; needs riscv32-esp-elf-objdump; run from the repository root.)

w50/w51 stub callers: for each libmesh body graded in wave50/wave51, the CALLBACKS names it calls
directly (R_RISCV_CALL/CALL_PLT/JAL relocations in its own section), and whether the body reads
the callee's result (a0) after any of its call sites: straight-line scan from the return point
until a0 is written (not used) or read (used); anything else (branch target, jump, call, end of
scan) counts as used, so the screen errs towards checking a result."""
import json, re, subprocess, sys, os, importlib.util
sys.path.insert(0, "oracle/rv32")
import wave50_callbacks as W50, wave51_callbacks as W51
spec = importlib.util.spec_from_file_location("rv32_verify", "oracle/rv32/verify.py")
V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
mdir = sys.argv[1]
INS = re.compile(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$")
def regs(ops):
    return re.findall(r"\b(zero|ra|sp|gp|tp|t[0-6]|s[0-9]|s1[01]|a[0-7])\b", ops.split("#")[0].split("<")[0])
def used_after(ins, k):
    for mn, ops in ins[k + 1:k + 40]:
        r = regs(ops)
        if mn.startswith(("j", "b", "c.j")) and mn not in ("bnez", "beqz", "bne", "beq", "blt", "bge", "bltu", "bgeu", "blez", "bgez", "bltz", "bgtz"):
            return True
        if mn in ("ret", "jr"):
            return True   # a0 may be returned
        if not r:
            continue
        dst, srcs = (r[0], r[1:]) if not mn.startswith(("s", "b")) or mn in ("slli", "srli", "srai", "sub", "sll", "srl", "sra", "slt", "sltu", "slti", "sltiu", "seqz", "snez", "sext.b", "sext.h") else (None, r)
        if "a0" in srcs:
            return True
        if dst == "a0":
            return False
        if mn in ("jal", "jalr", "auipc") and "ra" in r:
            return True
        if mn.startswith("b"):
            return True
    return True
calls = {}
for f in sorted(os.listdir(mdir)):
    out = subprocess.run(["riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", os.path.join(mdir, f)], capture_output=True, text=True).stdout
    sec, ins, pend = None, [], []
    def flush():
        for k, callee in pend:
            calls.setdefault(sec, {}).setdefault(callee, False)
            calls[sec][callee] |= used_after(ins, k + 1)   # +1: the jalr after auipc
    for line in out.splitlines():
        m = re.match(r"^Disassembly of section \.text\.(\S+):", line)
        if m:
            if sec: flush()
            sec, ins, pend = m.group(1), [], []; continue
        if "R_RISCV_" in line:
            m = re.search(r"R_RISCV_(?:CALL|CALL_PLT|JAL)\s+(\S+)", line)
            if m and sec and ins: pend.append((len(ins) - 1, m.group(1)))
            continue
        m = INS.match(line)
        if m:
            ins.append((m.group(2), m.group(3)))
    if sec: flush()
res = {}
for name, t in V.TARGETS.items():
    fam = t[3]
    if fam not in ("wave50", "wave51"): continue
    cb = set((W50 if fam == "wave50" else W51).CALLBACKS)
    res[name] = {c: u for c, u in sorted(calls.get(name, {}).items()) if c in cb and c != name}
json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True)
allc = sorted({c for v in res.values() for c in v})
open(sys.argv[3], "w").write("\n".join(allc) + "\n")
print(len(res), "bodies;", len(allc), "callees;", sum(1 for v in res.values() for u in v.values() if not u), "call pairs with result unused")
