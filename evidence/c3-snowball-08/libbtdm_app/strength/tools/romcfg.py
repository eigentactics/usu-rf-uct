#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM address census, CFG-based and comment-free.

For each ROM function (nm text symbols bound the ranges), a forward dataflow over its CFG tracks
the set of constants each register may hold (lui/auipc/addi/add/mv/li/c.* forms; join = union;
calls clobber ra/t0-t6/a0-a7 to non-constant; sets over CAP become TOP). objdump's '<sym>' and
'#' comments are stripped and never read. Reported:
  store/load : a memory access whose effective address can fall in [LO, HI)
  materialise: an instruction whose result can be an address in [RLO, RHI) (the enclosing
               region), other than as the base of a load/store in the same instruction stream
  dataword   : a 32-bit ROM word whose value lies in [RLO, RHI)
  topbase    : (count only) accesses through a TOP register (more than CAP constants)
usage: romcfg.py ELF LO HI RLO RHI
"""
import bisect, collections, json, re, subprocess, sys

elf = sys.argv[1]
LO, HI, RLO, RHI = (int(x, 0) for x in sys.argv[2:6])
CAP = 64
TOP = None
dis = subprocess.run(["riscv32-esp-elf-objdump", "-d", "--no-show-raw-insn", elf], capture_output=True, text=True).stdout
nm = subprocess.run(["riscv32-esp-elf-nm", "-n", elf], capture_output=True, text=True).stdout
starts, names = [], {}
for line in nm.splitlines():
    p = line.split()
    if len(p) == 3 and p[1] in "tTwW":
        a = int(p[0], 16)
        if a not in names:
            starts.append(a)
            names[a] = p[2]
starts.sort()
INS = re.compile(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$")
code = []
for line in dis.splitlines():
    m = INS.match(line)
    if m:
        ops = re.sub(r"\s*#.*$", "", m.group(3))
        ops = re.sub(r"\s*<[^>]*>", "", ops).strip()
        code.append((int(m.group(1), 16), m.group(2), [o.strip() for o in ops.split(",")] if ops else []))
code.sort()
LOADS = {"lb", "lh", "lw", "lbu", "lhu", "c.lw", "c.lwsp", "flw"}
STORES = {"sb", "sh", "sw", "c.sw", "c.swsp", "fsw"}
BR = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "beqz", "bnez", "blez", "bgez", "bltz", "bgtz", "bgt", "ble", "bgtu", "bleu"}
CLOB = {"ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6", "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7"}
MEM = re.compile(r"^(-?(?:0x)?[0-9a-f]+)?\((\w+)\)$")


def imm(s):
    try:
        return int(s, 0)
    except (ValueError, TypeError):
        return None


def join(a, b):
    out = dict(a)
    for r, v in b.items():
        if r in out:
            if out[r] is TOP or v is TOP:
                out[r] = TOP
            else:
                u = out[r] | v
                out[r] = TOP if len(u) > CAP else u
        else:
            out[r] = v
    # a register absent on one side is non-constant there: keep the other side's constants (sound
    # for "may hold"), which is what union does
    return out


hits, topbase = [], 0
funcs = collections.defaultdict(list)
for pc, op, o in code:
    i = bisect.bisect_right(starts, pc) - 1
    funcs[starts[i] if i >= 0 else 0].append((pc, op, o))
for fa, ins in funcs.items():
    idx = {pc: i for i, (pc, _, _) in enumerate(ins)}
    state = {ins[0][0]: {}} if ins else {}
    work = [ins[0][0]] if ins else []
    seen_states = {}
    out_states = {}
    while work:
        pc = work.pop()
        i = idx[pc]
        st = dict(state[pc])
        _, op, o = ins[i]
        ea_regs = None

        def val(r):
            if r in ("zero", "x0"):
                return {0}
            return st.get(r, set()) if st.get(r, set()) is not TOP else TOP

        new = None
        dst = o[0] if o else None
        if op in ("lui", "c.lui") and len(o) == 2 and imm(o[1]) is not None:
            new = {(imm(o[1]) << 12) & 0xffffffff}
        elif op == "auipc" and len(o) == 2 and imm(o[1]) is not None:
            new = {(pc + (imm(o[1]) << 12)) & 0xffffffff}
        elif op in ("li", "c.li") and len(o) == 2 and imm(o[1]) is not None:
            new = {imm(o[1]) & 0xffffffff}
        elif op in ("addi", "c.addi", "c.addi16sp", "c.addi4spn") and len(o) == 3 and imm(o[2]) is not None:
            v = val(o[1])
            new = TOP if v is TOP else {(x + imm(o[2])) & 0xffffffff for x in v}
        elif op in ("addi", "c.addi") and len(o) == 2 and imm(o[1]) is not None:
            v = val(o[0])
            new = TOP if v is TOP else {(x + imm(o[1])) & 0xffffffff for x in v}
        elif op in ("mv", "c.mv") and len(o) == 2:
            new = val(o[1])
        elif op in ("add", "c.add") and len(o) in (2, 3):
            a, b = (o[0], o[1]) if len(o) == 2 else (o[1], o[2])
            va, vb = val(a), val(b)
            if va is TOP or vb is TOP:
                new = TOP if (va or vb) else set()
            else:
                new = {(x + y) & 0xffffffff for x in va for y in vb} if va and vb else set()
                # x + (non-constant) where x is a region address: report as materialise of the base
                for x in (va if not vb else set()) | (vb if not va else set()):
                    if RLO <= x < RHI:
                        hits.append(dict(kind="materialise-plus-var", func=names.get(fa, "?"), pc=hex(pc), ea=hex(x)))
                if len(new) > CAP:
                    new = TOP
        def region(r):
            v = val(r)
            return v is not TOP and any(RLO <= x < RHI for x in v)
        if op in STORES and o and region(o[0]):
            hits.append(dict(kind="escape-store", func=names.get(fa, "?"), pc=hex(pc), reg=o[0]))
        if op in ("jal", "c.jal", "jalr", "c.jalr", "call", "tail", "ret", "jr", "c.jr"):
            for r in ("a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7"):
                if region(r):
                    hits.append(dict(kind="escape-call-or-ret", func=names.get(fa, "?"), pc=hex(pc), op=op, reg=r,
                                     ea=",".join(hex(x) for x in sorted(val(r)) if RLO <= x < RHI)))
        m = MEM.match(o[-1]) if o else None
        if m and (op in LOADS or op in STORES):
            d = imm(m.group(1) or "0")
            v = val(m.group(2))
            if v is TOP:
                topbase += 1
            else:
                for x in v:
                    ea = (x + d) & 0xffffffff
                    if LO <= ea < HI:
                        hits.append(dict(kind="store" if op in STORES else "load", func=names.get(fa, "?"), pc=hex(pc), op=op, ea=hex(ea)))
            if op in LOADS:
                new = set()
        if new is not None and dst and op not in STORES:
            if new is not TOP and len(new) > CAP:
                new = TOP
            st[dst] = new
            if new is not TOP and op not in LOADS:
                for x in new:
                    if RLO <= x < RHI:
                        hits.append(dict(kind="materialise", func=names.get(fa, "?"), pc=hex(pc), op=op, ea=hex(x)))
        elif dst and op not in STORES and op not in BR and op not in ("j", "c.j", "jr", "c.jr", "ret", "jal", "jalr", "c.jal", "c.jalr", "call", "tail", "ecall", "ebreak", "fence", "nop", "c.nop", "mret", "wfi"):
            st[dst] = set()  # any other writer: non-constant
        succ = []
        nxt = ins[i + 1][0] if i + 1 < len(ins) else None
        tgt = imm("0x" + o[-1]) if o and re.fullmatch(r"[0-9a-f]+", o[-1] or "") else None
        if op in BR:
            succ = [s for s in (nxt, tgt) if s is not None]
        elif op in ("j", "c.j"):
            succ = [tgt] if tgt is not None else []
        elif op in ("jal", "c.jal", "jalr", "c.jalr", "call"):
            if op in ("jal", "c.jal") and o and o[0] in ("zero", "x0"):
                succ = [tgt] if tgt is not None else []
            elif op == "jalr" and o and o[0] in ("zero", "x0"):
                succ = []
            else:
                for r in CLOB:
                    st[r] = set()
                succ = [nxt] if nxt is not None else []
        elif op in ("ret", "jr", "c.jr", "tail", "mret"):
            succ = []
        else:
            succ = [nxt] if nxt is not None else []
        for s in succ:
            if s not in idx:
                continue
            old = state.get(s)
            nj = st if old is None else join(old, st)
            if old is None or nj != old:
                state[s] = nj
                work.append(s)
# data words over every section's contents
seg = subprocess.run(["riscv32-esp-elf-objdump", "-s", elf], capture_output=True, text=True).stdout
section = None
for line in seg.splitlines():
    if line.startswith("Contents of section"):
        section = line.split()[-1].rstrip(":")
        continue
    p = line.split()
    if len(p) >= 2 and re.fullmatch(r"[0-9a-f]{8}", p[0]):
        base = int(p[0], 16)
        raw = "".join(w for w in p[1:5] if re.fullmatch(r"[0-9a-f]+", w))
        b = bytes.fromhex(raw)
        for k in range(0, len(b) - 3):  # unaligned too
            v = int.from_bytes(b[k:k + 4], "little")
            if RLO <= v < RHI:
                hits.append(dict(kind="dataword", section=section, at=hex(base + k), ea=hex(v)))
uniq = {json.dumps(h, sort_keys=True) for h in hits}
for h in sorted(uniq):
    print(h)
print(json.dumps({"summary": collections.Counter(json.loads(h)["kind"] for h in uniq), "topbase_accesses": topbase}))
