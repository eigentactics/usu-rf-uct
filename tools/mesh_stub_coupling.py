#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (i), input 3 (coordinator 2026-12-19):
    python3 tools/mesh_stub_coupling.py FLAT_MEMBER_DIR oracle/rv32/w5x_stub_callers.json OUT.json [--args-only]
(FLAT_MEMBER_DIR: every member of the pinned Wi-Fi and PHY archives, extracted with ar x.)
Twin rules: (1) coupled callees: the body stores through a value derived from
an entry argument register (a0..a7) or into a global, or passes an argument-derived value to a
call that is coupled, external or indirect (transitively), on some path;
(2) per (caller, callee) call sites inside a loop of the caller (a backward branch or jump spans the
call site): iterator use."""
import json, re, subprocess, sys, os
mdir, callers_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
# --args-only: count only stores through an argument pointer, not stores into globals (the
# screen (iii) census: does a callee write through the pointer it is passed?)
ARGS_ONLY = "--args-only" in sys.argv[4:]
INS = re.compile(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$")
funcs = {}
for f in sorted(os.listdir(mdir)):
    txt = subprocess.run(["riscv32-esp-elf-objdump", "-dr", "--no-show-raw-insn", os.path.join(mdir, f)],
                         capture_output=True, text=True).stdout
    sec = None
    for line in txt.splitlines():
        m = re.match(r"^Disassembly of section \.text\.(\S+):", line)
        if m: sec = m.group(1); funcs.setdefault(sec, []); continue
        if sec is None: continue
        if "R_RISCV_" in line:
            m = re.search(r"R_RISCV_(?:CALL|CALL_PLT|JAL)\s+(\S+)", line)
            if m and funcs[sec]: funcs[sec][-1] = funcs[sec][-1] + (m.group(1),)
            elif re.search(r"R_RISCV_(HI20|LO12_S)\s", line) and funcs[sec]:
                g = funcs[sec][-1]
                funcs[sec][-1] = (g[0], g[1], g[2] + " @GLOBAL")
            continue
        m = INS.match(line)
        if m: funcs[sec].append((int(m.group(1), 16), m.group(2), m.group(3).split("#")[0].split("<")[0].strip()))
def scan(ins):
    """(direct store through an argument-derived register, [(callee or None for indirect) called
    while an argument-derived register sits in a0..a7])."""
    arg = {f"a{i}" for i in range(8)}   # entry argument registers and their copies
    touched = set()                      # a-registers written since entry
    calls, store = [], False
    gbase = set()
    for t in ins:
        a, mn, ops = t[0], t[1], t[2]
        glob = ops.endswith("@GLOBAL")
        ops = ops.replace(" @GLOBAL", "")
        o = [x.strip() for x in ops.split(",") if x.strip()]
        if mn == "lui" and glob and o:
            gbase.add(o[0]); continue
        if mn in ("sb", "sh", "sw"):
            mm = re.match(r"-?\d+\((\w+)\)", o[-1]) if o else None
            if mm and (mm.group(1) in arg or (not ARGS_ONLY and (mm.group(1) in gbase or glob))): store = True
            continue
        if mn in ("jal", "jalr") or len(t) > 3:
            live = {r for r in arg if r.startswith("a")}
            if live:
                calls.append(t[3] if len(t) > 3 else None)
            # caller-saved registers are clobbered by the call
            arg -= {f"a{i}" for i in range(8)} | {f"t{i}" for i in range(7)}
            continue
        if mn in ("mv", "addi", "add") and len(o) >= 2:
            if o[1] in arg or (len(o) > 2 and o[2] in arg): arg.add(o[0])
            else: arg.discard(o[0])
            if o[1] in gbase: gbase.add(o[0])
            elif o[0] != o[1]: gbase.discard(o[0])
            continue
        if o and re.fullmatch(r"[a-z]+[0-9]*", o[0]) and mn not in ("beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "j", "ret", "jr", "sb", "sh", "sw"):
            arg.discard(o[0])
    return store, calls
BULK = {"memset", "memcpy", "memmove", "strcpy", "strncpy", "strcat", "sprintf", "snprintf", "bzero"}
def coupled_set(funcs):
    info = {f: scan(ins) for f, ins in funcs.items()}
    co = {f for f, (st, calls) in info.items() if st or any(c is None or c in BULK or (c not in funcs) for c in calls)}
    changed = True
    while changed:
        changed = False
        for f, (st, calls) in info.items():
            if f not in co and any(c in co for c in calls if c):
                co.add(f); changed = True
    return co
def loop_calls(ins):
    spans = []
    for t in ins:
        mn, ops = t[1], t[2]
        if mn.startswith("b") or mn in ("j",):
            m = re.search(r"\b([0-9a-f]+)\s*$", ops)
            if m:
                tgt = int(m.group(1), 16)
                if tgt <= t[0]: spans.append((tgt, t[0]))
    res = set()
    for t in ins:
        if len(t) > 3 and any(lo <= t[0] <= hi for lo, hi in spans): res.add(t[3])
    return res
callers = json.load(open(callers_path))
coup = sorted(coupled_set(funcs))
loops = {b: sorted(c for c in loop_calls(funcs.get(b, [])) if c in callers.get(b, {})) for b in callers}
json.dump({"coupled": coup, "in_loop": {b: v for b, v in loops.items() if v}}, open(out, "w"), indent=0, sort_keys=True)
print("coupled", len(coup), "bodies with loop calls", sum(1 for v in loops.values() if v))
