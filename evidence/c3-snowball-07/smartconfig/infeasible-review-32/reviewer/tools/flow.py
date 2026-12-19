#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 32; shipped unchanged otherwise.
"""Per-function abstract interpretation over objdump -dr output.
Tracks registers holding hi(SnifGlob+A) or &SnifGlob+off. Reports every
memory access through such a register, every escape (pointer in arg reg at a
call / indirect jump, or stored to memory), and unknown-offset derivations."""
import re, subprocess, sys
OBJDUMP = "riscv32-esp-elf-objdump"
LO, HI = 20, 24  # window of interest

def disasm(obj, fn):
    out = subprocess.run([OBJDUMP, "-dr", "--no-show-raw-insn", f"--disassemble={fn}", obj],
                         capture_output=True, text=True, check=True).stdout
    insns, cur = [], None
    infn = False
    for line in out.splitlines():
        m = re.match(r"^([0-9a-f]+) <(.+)>:$", line)
        if m:
            if m.group(2) == fn: infn = True
            elif not m.group(2).startswith(".L") and not m.group(2).startswith(fn): infn = False
            continue
        if line.startswith("Disassembly of section"):
            infn = infn and False if f".text.{fn}" not in line else infn
            continue
        if not infn: continue
        m = re.match(r"^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)", line)
        if m and cur is not None:
            cur["rel"].append((m.group(2), m.group(3))); continue
        m = re.match(r"^\s+([0-9a-f]+):\s+(\S+)\s*(.*?)\s*(#.*)?$", line)
        if m:
            ops = [o.strip() for o in m.group(3).split(",")] if m.group(3) else []
            cur = {"a": int(m.group(1), 16), "op": m.group(2), "ops": ops, "rel": []}
            insns.append(cur)
    return insns

def symadd(s, names):
    m = re.match(r"^([^+\-]+)([+\-]0x[0-9a-f]+)?$", s)
    if not m or m.group(1) not in names: return None
    return int(m.group(2), 16) if m.group(2) else 0

TOP = frozenset({("top", None)})
CALLER = ["ra"] + [f"t{i}" for i in range(7)] + [f"a{i}" for i in range(8)]
ARGS = [f"a{i}" for i in range(8)]
STORES = {"sb": 1, "sh": 2, "sw": 4}
LOADS = {"lb": 1, "lbu": 1, "lh": 2, "lhu": 2, "lw": 4}
BR = {"beq","bne","blt","bge","bltu","bgeu","beqz","bnez","blez","bgez","bltz","bgtz","bgt","ble","bgtu","bleu"}

def memop(s):
    m = re.match(r"^(-?\d+)\((\w+)\)$", s)
    return (int(m.group(1)), m.group(2)) if m else None

def analyze(obj, fn, names):
    ins = disasm(obj, fn)
    idx = {i["a"]: k for k, i in enumerate(ins)}
    rep = []
    def join(a, b):
        return {k: a.get(k, TOP) | b.get(k, TOP) for k in set(a) | set(b)}
    import os
    seed = {r: frozenset({("ptr", 0)}) for r in os.environ.get("SEED","").split(",") if r}
    states = {0: seed}
    work = [0]
    seen = {}
    while work:
        k = work.pop()
        st = states[k]
        i = ins[k]; op, ops, rel = i["op"], i["ops"], i["rel"]
        relsym = None
        for t, s in rel:
            a = symadd(s, names)
            if a is not None: relsym = (t, a)
        ns = dict(st)
        if relsym and relsym[0].startswith("R_RISCV_LO12"):
            b = ops[1] if op in ("addi","mv") else (memop(ops[1])[1] if len(ops)>1 and memop(ops[1]) else None)
            if b is None or not any(x[0]=="hi" for x in st.get(b, TOP)) or any(x[0]!="hi" for x in st.get(b, TOP)):
                rep.append((i["a"], "UNRESOLVED-LO12", op, None, True, ",".join(ops)))
        get = lambda r: st.get(r, TOP)
        succ = [k + 1] if k + 1 < len(ins) else []
        def setr(r, v):
            if r != "zero": ns[r] = frozenset(v) if v else TOP
        if op == "lui":
            setr(ops[0], {("hi", relsym[1])} if relsym and relsym[0] == "R_RISCV_HI20" else set())
        elif op in ("addi", "mv") and (op == "addi" or len(ops) == 2):
            rd, rs = ops[0], ops[1]; imm = int(ops[2]) if op == "addi" else 0
            v = set()
            if relsym and relsym[0] == "R_RISCV_LO12_I":
                if any(x[0] == "hi" for x in get(rs)): v = {("ptr", relsym[1])}
            else:
                for x in get(rs):
                    if x[0] == "ptr": v.add(("ptr", x[1] + imm if x[1] is not None else None))
                    if x[0] == "hi" and imm == 0: v.add(x)
            setr(rd, v)
        elif op in STORES or op in LOADS:
            reg, mo = ops[0], memop(ops[1])
            off, base = mo
            accs = []
            if relsym and relsym[0] in ("R_RISCV_LO12_I", "R_RISCV_LO12_S"):
                if any(x[0] == "hi" for x in get(base)): accs.append(relsym[1])  # LO12 field is replaced by S+A
            else:
                for x in get(base):
                    if x[0] == "ptr": accs.append(None if x[1] is None else x[1] + off)
            w = STORES.get(op) or LOADS.get(op)
            val = "{0}" if reg == "zero" else "{" + ",".join(sorted(str(x[1]) if x[0]=="const" else "?" for x in get(reg))) + "}"
            for o in accs:
                hit = o is None or (o < HI and o + w > LO)
                rep.append((i["a"], "STORE" if op in STORES else "load", op, o, hit, ",".join(ops) + (f" value={val}" if op in STORES else "")))
            if op in STORES and any(x[0] in ("ptr", "hi") for x in get(reg)):
                rep.append((i["a"], "ESCAPE-STORE", op, None, True, ",".join(ops)))
            if op in LOADS: setr(reg, set())
        elif op in ("add", "sub", "sh1add", "sh2add", "or", "xor", "and"):
            v = set()
            for r in ops[1:]:
                if any(x[0] == "ptr" for x in get(r)): v = {("ptr", None)}
            setr(ops[0], v)
            if v: rep.append((i["a"], "PTR-ARITH", op, None, True, ",".join(ops)))
        elif op == "li":
            try: setr(ops[0], {("const", int(ops[1], 0))})
            except ValueError: setr(ops[0], set())
        elif op in ("jal", "jalr") or (op == "auipc" and rel and rel[0][0] == "R_RISCV_CALL"):
            if op == "auipc":
                pass
            else:
                tgt = ops[-1] if ops else ""
                # call: tail jumps 'jr'/'j' handled below
                esc = [r for r in ARGS if any(x[0] in ("ptr", "hi") for x in get(r))]
                callee = None
                if k > 0 and ins[k-1]["op"] == "auipc" and ins[k-1]["rel"]:
                    callee = ins[k-1]["rel"][0][1]
                if esc: rep.append((i["a"], "ESCAPE-CALL", op, None, True, f"callee={callee or ops} args={esc} " + str({r: sorted(get(r), key=str) for r in esc})))
                for r in CALLER: ns[r] = TOP
        elif op in ("j",):
            succ = [idx[int(ops[0].split()[0], 16)]]
        elif op in ("jr", "ret"):
            if op == "jr":
                esc = [r for r in ARGS if any(x[0] in ("ptr","hi") for x in get(r))]
                if esc: rep.append((i["a"], "ESCAPE-TAILJR", op, None, True, str(esc)))
            succ = []
        elif op in BR:
            succ.append(idx[int(ops[-1].split()[0], 16)])
        elif op in ("tail",):
            succ = []
        else:
            if ops and re.match(r"^[a-z][a-z0-9]*$", ops[0]) and op not in ("fence",):
                setr(ops[0], set())
        for s in succ:
            old = states.get(s)
            new = ns if old is None else join(old, ns)
            if old != new:
                states[s] = new; work.append(s)
    return ins, sorted(set(rep))

if __name__ == "__main__":
    obj, names = sys.argv[1], sys.argv[2].split(",")
    for fn in sys.argv[3:]:
        ins, rep = analyze(obj, fn, names)
        print(f"## {obj} {fn} ({len(ins)} insns)")
        for r in rep:
            a, kind, op, o, hit, txt = r
            mark = "  <== WINDOW" if hit and kind in ("STORE",) else ("  <-- check" if hit and kind != "load" else "")
            if kind == "load" and not hit: mark = ""
            print(f"  {a:#06x} {kind:13s} {op:4s} off={o} {txt}{mark}" + ("  (window load)" if kind=="load" and hit else ""))
