#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Argument registers of retail RV32 bodies, from the pinned object code.

extern_arity_audit.py's default mode compares the reconstruction's C with itself (a caller's
extern declaration against the callee's C definition). It never looks at retail code, so a
catalog prototype (oracle/rv32/catalog.py) that is short on both sides, or that
lists a pointer as an integer, passes. Generic fixture cases derive their arguments from that
prototype: `_mesh_find_root_competitor` takes six registers in retail, the catalog listed two,
and a whole round of cases never passed the pointers its retail callers pass.

This module reads `objdump -dr` text of the pinned retail objects and recovers, per body:

  reads    the a-registers the body reads before writing them, on some path from entry
           (a forward taint analysis over the control-flow graph: entry value of ak, and any
           copy of it made with mv/addi, read by any instruction, stored, compared, or used as
           a load/store base);
  nullchecks the entry a-registers (or mv/addi copies) a beqz/bnez tests against zero;
  derefs   the entry a-registers used (directly or through mv/addi copies) as a load/store base:
           the parameter is a pointer;
           copies include a spill and reload through a stack slot (`sw a1,12(sp) ... lw a5,12(sp)`).
           Another store to the slot, an sp adjustment, and (when the body forms a stack address,
           `addi rX,sp,N`) a call or a store through a computed address at or below the slot
           forget it. A base formed by `add` from an entry pointer and an index counts too
           (see entry_taint for when the index is told apart);
  stack    arguments 8.. are the incoming stack words at entry sp+0, +4, ...: a `lw` from one
           (offsets tracked through `addi sp,sp,N`) reads it;
  forwards entry a-registers still holding the entry value at a call or tail call (direct,
           indirect, or a switch-free `jr rX`). They count as read only when the callee is
           known to take that register (its own derived arity, or a catalog prototype);
  sites    every direct call (R_RISCV_CALL/_PLT auipc+jalr, `jal` with R_RISCV_JAL to a
           function symbol, tail calls `auipc t1; jr t1` and `j sym`) with, per a-register,
           what the caller left in it: 'W' written and not read since (an argument set up for
           this call; a dead temporary would not survive the compiler), 'P' the same but an
           address (addi/mv from sp or a %lo(symbol) address), 'I' the same but a `li`
           constant, 'U' written and then read,
           'R' the previous call's a0, 'E<k>' the caller's own entry ak, 'X' clobbered by an
           earlier call or never written. A register is "set" at a site when every path left
           only W/P/I there.

Calls clobber a0-a7, t0-t6 and ra (a0 becomes 'R'). A `jr rX` whose target is formed from a
data label (`lui/addi .Lnn`) is a switch only when that label is a jump table: its entries
(R_RISCV_32 relocations from the label up to the next data label) name text labels of this
function, and those labels are the successors. A `jr` through any other data label (a
`.LANCHORn` table of function pointers, as in libnet80211 ieee80211_send_action) and any
other `jr rX` (X not ra) is an indirect tail call.

    python3 -B tools/retail_arity.py ARCHIVE.a [--function NAME]
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

AREGS = tuple(f"a{i}" for i in range(8))
CLOBBER = AREGS + tuple(f"t{i}" for i in range(7)) + ("ra",)
REG = re.compile(r"^(zero|ra|sp|gp|tp|fp|t[0-6]|s1[01]|s[0-9]|a[0-7])$")
MEM = re.compile(r"^(-?(?:0x)?[0-9a-f]*)\((\w+)\)$")
FUNC = re.compile(r"^([0-9a-f]+) <([^>]+)>:$")
SECTION = re.compile(r"^Disassembly of section (\S+):$")
INSN = re.compile(r"^\s+([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$")
RELOC = re.compile(r"^\s+([0-9a-f]+):\s+R_RISCV_(\w+)\s+(\S+)")
BRANCH2 = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "bgt", "ble", "bgtu", "bleu"}
BRANCH1 = {"beqz", "bnez", "blez", "bgez", "bltz", "bgtz"}
STORES = {"sb", "sh", "sw"}
NODEST = {"fence", "fence.i", "ecall", "ebreak", "nop", "unimp", "wfi", "mret", "csrw", "csrs", "csrc",
          "csrwi", "csrsi", "csrci", "c.unimp"}


class Insn:
    __slots__ = ("off", "op", "ops", "relocs")

    def __init__(self, off, op, ops):
        self.off, self.op, self.ops, self.relocs = off, op, ops, []

    def __repr__(self):
        return f"{self.off:#x} {self.op} {','.join(self.ops)}"


class Function:
    def __init__(self, name, section, member):
        self.name, self.section, self.member = name, section, member
        self.insns, self.labels = [], {}
        self.jump_tables, self.text_labels = {}, set()
        self._idx = None

    def index(self):
        if self._idx is None or len(self._idx) != len(self.insns):
            self._idx = {ins.off: i for i, ins in enumerate(self.insns)}
        return self._idx


def operands(text):
    text = re.sub(r"<[^>]*>", "", text.split("#")[0])
    return [x.strip() for x in text.split(",") if x.strip()]


def parse(text, member=""):
    """[Function] from `objdump -dr` text of one object."""
    funcs, fn, section = [], None, ""
    for line in text.splitlines():
        m = SECTION.match(line)
        if m:
            section, fn = m[1], None
            continue
        m = FUNC.match(line)
        if m:
            if m[2].startswith(".L"):
                if fn is not None:
                    fn.labels[m[2]] = int(m[1], 16)
            else:
                fn = Function(m[2], section, member)
                funcs.append(fn)
            continue
        if fn is None:
            continue
        m = RELOC.match(line)
        if m:
            if fn.insns and fn.insns[-1].off == int(m[1], 16):
                fn.insns[-1].relocs.append((m[2], m[3]))
            continue
        m = INSN.match(line)
        if m:
            fn.insns.append(Insn(int(m[1], 16), m[2], operands(m[3])))
    return funcs


def jump_tables(reloc_text, symtab_text):
    """{data label: text labels its entries name} of one object: jump tables.

    RELOC_TEXT is `objdump -r`, SYMTAB_TEXT `readelf -sW -SW` (section and symbol tables).
    A local `.L` symbol in a non-text section starts a table; its entries are the R_RISCV_32
    relocations of that section from the label's value up to the next such label. Only
    entries naming `.L` text labels count, so a table of function pointers (`.LANCHORn`
    holding handler addresses) has none and a `jr` through it is an indirect tail call."""
    secs, labels = {}, {}
    for line in symtab_text.splitlines():
        m = re.match(r"^\s*\[\s*(\d+)\]\s+(\S+)", line)
        if m:
            secs[m[1]] = m[2]
            continue
        m = re.match(r"^\s*\d+:\s+([0-9a-f]+)\s+\d+\s+\w+\s+LOCAL\s+\w+\s+(\d+)\s+(\.L\w+)$", line)
        if m:
            labels[m[3]] = (m[2], int(m[1], 16))
    relocs, sec = {}, None
    for line in reloc_text.splitlines():
        m = re.match(r"^RELOCATION RECORDS FOR \[(\S+)\]:", line)
        if m:
            sec = m[1]
            continue
        m = re.match(r"^([0-9a-f]+)\s+R_RISCV_32\s+(\.L\w+)", line)
        if m and sec:
            relocs.setdefault(sec, []).append((int(m[1], 16), m[2]))
    by_sec = {}
    for name, (ndx, value) in labels.items():
        sname = secs.get(ndx, "")
        if sname and not sname.startswith((".text", ".iram")):
            by_sec.setdefault(sname, []).append((value, name))
    out = {}
    for sname, starts in by_sec.items():
        starts.sort()
        for k, (value, name) in enumerate(starts):
            end = starts[k + 1][0] if k + 1 < len(starts) else float("inf")
            out[name] = {t for off, t in relocs.get(sname, ()) if value <= off < end}
    return out


def regs(ops):
    return [o for o in ops if REG.match(o)]


def base_of(ops):
    for o in ops:
        m = MEM.match(o)
        if m:
            return m[2]
    return None


def classify(fn, i, text_labels):
    """(kind, rd, uses, base, callee, successors) of instruction I. kind: 'op', 'call', 'tail',
    'icall', 'itail', 'switch', 'ret', 'jump', 'branch'."""
    ins = fn.insns[i]
    op, ops = ins.op, ins.ops
    nxt = [i + 1] if i + 1 < len(fn.insns) else []
    idx = fn.index()

    def target(tok):
        try:
            return idx.get(int(tok, 16))
        except ValueError:
            return None

    if op in BRANCH2 or op in BRANCH1:
        n = 2 if op in BRANCH2 else 1
        t = target(ops[n]) if len(ops) > n else None
        return "branch", None, regs(ops[:n]), None, None, nxt + ([t] if t is not None else [])
    if op in ("j", "jal"):
        sym = next((s for t, s in ins.relocs if t in ("JAL", "RVC_JUMP")), None)
        link = op == "jal" and (len(ops) == 1 or ops[0] == "ra")
        if sym and not sym.startswith(".L"):
            return ("call" if link else "tail"), None, [], None, sym, (nxt if link else [])
        t = target(ops[-1]) if ops else None
        if link:
            return "call", None, [], None, None, nxt
        return "jump", None, [], None, None, [t] if t is not None else []
    if op == "ret" or (op == "jr" and ops == ["ra"]):
        return "ret", None, [], None, None, []
    if op in ("jalr", "jr"):
        prev = fn.insns[i - 1] if i else None
        sym = next((s for t, s in prev.relocs if t in ("CALL", "CALL_PLT")), None) if prev and prev.op == "auipc" else None
        link = op == "jalr"  # objdump prints jalr with rd=zero as jr
        if sym:
            return ("call" if link else "tail"), None, [], None, sym, (nxt if link else [])
        tgt = base_of(ops) or (ops[-1] if ops else None)
        if link:
            return "icall", None, [tgt] if tgt else [], None, None, nxt
        # switch: a jump table (a data label whose entries name this function's text labels)
        # formed in the last few instructions; a function-pointer table is not one
        for back in fn.insns[max(0, i - 16):i]:
            for t, s in back.relocs:
                if t in ("HI20", "LO12_I") and s.startswith(".L") and s not in text_labels:
                    inside = [fn.labels[lb] for lb in fn.jump_tables.get(s, ()) if lb in fn.labels]
                    succ = sorted({idx[o] for o in inside if o in idx})
                    if succ:
                        return "switch", None, [tgt] if tgt else [], None, None, succ
        return "itail", None, [tgt] if tgt else [], None, None, []
    if op in STORES:
        base = base_of(ops)
        return "op", None, regs(ops[:1]) + ([base] if base else []), base, None, nxt
    if op in NODEST or not ops:
        return "op", None, regs(ops), None, None, nxt
    rd = ops[0] if REG.match(ops[0]) else None
    rest = ops[1:]
    uses = regs(rest)
    base = base_of(rest)
    if base:
        uses.append(base)
    return "op", rd, uses, base, None, nxt


def _join(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = out.get(k, frozenset()) | v
    return out


def _flow(fn, init, step, text_labels):
    """Fixpoint of a may-analysis over FN. STEP(state, i, info, record) -> new state."""
    if not fn.insns:
        return
    infos = [classify(fn, i, text_labels) for i in range(len(fn.insns))]
    ins_state = {0: init}
    work = [0]
    while work:
        i = work.pop()
        out = step(ins_state[i], i, infos[i], None)
        for s in infos[i][5]:
            old = ins_state.get(s)
            new = out if old is None else _join(old, out)
            if new != old:
                ins_state[s] = new
                work.append(s)
    for i in sorted(ins_state):
        step(ins_state[i], i, infos[i], True)
    return infos


# Operations that treat an operand as a number: an entry value used by one of these (or by an
# mv/addi copy of it) is an index, not the base, when an `add` combines it with another value.
INT_OPS = {"slli", "srli", "srai", "sll", "srl", "sra", "mul", "mulh", "mulhu", "mulhsu", "div",
           "divu", "rem", "remu", "zext.b", "zext.h", "sext.b", "sext.h", "andi"}
STACK_ARGS = 8  # incoming stack words modelled: arguments 8..15 at entry sp+0..+28


def entry_taint(fn, text_labels, ret_regs=()):
    """{'reads': set k, 'derefs': set k, 'forwards': [(callee|None, j, frozenset k)]}.

    k 0..7 are a0..a7; k 8.. are the incoming stack words at entry sp+0, +4, ... (arguments
    9 and up). The state maps a register to the entry values it holds as a copy, ("sp", off)
    to a stack slot's, ("+", reg) to the entry pointers a register holds plus an index
    (`add rd,rs1,rs2`), and ("A", reg) to a possible non-entry address (a %lo(symbol) or
    sp-derived address, or a word loaded from memory: `lw a5,0(a1); add a5,a5,a2` is a
    buffer pointer plus the length a2)."""
    reads, derefs, forwards, returns, nullchecks = set(), set(), [], set(), set()
    # A varargs prologue spills a(n)..a7 to the stack; those spills are not reads.
    spills = set()
    head = fn.insns[:16]
    if any(i.op == "sw" and i.ops[:1] == ["a7"] and base_of(i.ops) == "sp" for i in head):
        spills = {id(i) for i in head if i.op == "sw" and i.ops[:1] and i.ops[0] in AREGS and base_of(i.ops) == "sp"}
    init = {r: frozenset() for r in ("zero",)}
    init.update({a: frozenset({k}) for k, a in enumerate(AREGS)})
    init.update({("sp", 4 * w): frozenset({8 + w}) for w in range(STACK_ARGS)})
    escape = stack_escape(fn)
    yes = frozenset({True})

    def run(int_use, collect):
        def step(st, i, info, record):
            kind, rd, uses, base, callee, _ = info
            ins = fn.insns[i]
            if record and collect is not None:
                if ins.op in INT_OPS:
                    for u in uses:
                        collect.update(st.get(u, ()))
            elif record and id(ins) not in spills:
                for u in uses:
                    reads.update(st.get(u, ()))
                if base:
                    derefs.update(st.get(base, ()))
                    derefs.update(st.get(("+", base), ()))
                if ins.op in ("beqz", "bnez") or (ins.op in ("beq", "bne") and "zero" in ins.ops[:2]):
                    for u in uses:
                        nullchecks.update(st.get(u, ()))
                if kind in ("call", "tail", "icall", "itail"):
                    for j, a in enumerate(AREGS):
                        if st.get(a):
                            forwards.append((callee, j, st[a]))
                if kind == "ret":
                    for r in ret_regs:
                        returns.update(st.get(r, ()))
                if rd and ins.op == "lw" and _sp_offset(ins.ops[1:]) is not None:
                    # loading an incoming stack word is reading that argument
                    reads.update(k for k in st.get(("sp", _sp_offset(ins.ops[1:])), ()) if k >= 8)
            st = dict(st)
            if kind in ("call", "icall"):
                for r in CLOBBER:
                    st[r] = frozenset()
                    st.pop(("+", r), None)
                    st.pop(("A", r), None)
                _kill_slots(st, escape)
            if ins.op in STORES:
                off = _sp_offset(ins.ops)
                if off is None:
                    _kill_slots(st, escape)  # through a computed address: may hit an escaped slot
                else:
                    width = {"sb": 1, "sh": 2, "sw": 4}[ins.op]
                    for k in [k for k in st if _slot(k) and k[1] < off + width and off < k[1] + 4]:
                        del st[k]
                    if ins.op == "sw" and st.get(ins.ops[0]):
                        st[("sp", off)] = st[ins.ops[0]]
            if rd:
                val, plus, addr = frozenset(), frozenset(), frozenset()
                if ins.op in ("mv", "addi") and uses and not ins.relocs:
                    val, plus = st.get(uses[0], frozenset()), st.get(("+", uses[0]), frozenset())
                    addr = yes if uses[0] == "sp" else st.get(("A", uses[0]), frozenset())
                elif ins.op == "lw" and _sp_offset(ins.ops[1:]) is not None:
                    val = st.get(("sp", _sp_offset(ins.ops[1:])), frozenset())
                elif ins.op in ("lui", "auipc", "addi", "mv") and ins.relocs:
                    addr = yes
                elif ins.op == "lw":
                    addr = yes  # a loaded word may be a pointer: an entry value added to it is an index
                elif ins.op == "add" and len(uses) == 2:
                    # base + index: the result carries the entry pointer of the one operand that
                    # holds one, unless the other is itself a known address (then the entry value
                    # is the index) or both do (ambiguous). Values used as numbers are indexes.
                    if any(u == "sp" or st.get(("A", u)) for u in uses):
                        addr = yes
                    else:
                        cand = [(st.get(u, frozenset()) | st.get(("+", u), frozenset())) - int_use for u in uses]
                        cand = [c for c in cand if c]
                        if len(cand) == 1:
                            plus = cand[0]
                if rd == "sp":
                    if ins.op == "addi" and uses == ["sp"]:
                        n = int(ins.ops[2], 0)  # slots keep their place: offsets shift by -n
                        moved = {("sp", k[1] - n): st.pop(k) for k in [k for k in st if _slot(k)]}
                        st.update(moved)
                    else:
                        _kill_slots(st, 0)
                    return st
                st[rd] = val
                for key, v in ((("+", rd), plus), (("A", rd), addr)):
                    if v:
                        st[key] = v
                    else:
                        st.pop(key, None)
            return st

        _flow(fn, init, step, text_labels)

    int_use = set()
    run(frozenset(), int_use)
    run(frozenset(int_use), None)
    return {"reads": reads, "derefs": derefs, "forwards": forwards, "varargs": bool(spills),
            "returns": returns, "nullchecks": nullchecks}


def _slot(k):
    return type(k) is tuple and k[0] == "sp"


def _sp_offset(ops):
    """Offset N of an `N(sp)` operand in OPS, else None."""
    for o in ops:
        m = MEM.match(o)
        if m:
            return int(m[1] or "0", 0) if m[2] == "sp" else None
    return None


def stack_escape(fn):
    """Lowest frame offset whose address FN forms in a register other than sp (`addi rX,sp,N`,
    `mv rX,sp`), 0 for any other non-base use of sp (`add rX,sp,rY`), None when no stack
    address escapes. A callee, or a store through a computed address, may write any slot at
    or above it (C reaches an object's bytes at non-negative offsets from its address)."""
    low = None
    for ins in fn.insns:
        if ins.op in STORES:
            if ins.ops[:1] == ["sp"]:
                return 0  # sp itself stored to memory
            continue
        if not ins.ops or ins.ops[0] == "sp" or "sp" not in ins.ops[1:]:
            continue
        if ins.op == "addi" and ins.ops[1] == "sp":
            n = int(ins.ops[2], 0)
        else:
            n = 0
        low = n if low is None else min(low, n)
    return low


def _kill_slots(st, low):
    """Forget the spill slots at frame offset LOW and above (all of them for LOW 0; none for
    None)."""
    if low is None:
        return
    for k in [k for k in st if _slot(k) and k[1] + 4 > low]:
        del st[k]


def call_sites(fn, text_labels, want=None):
    """[(callee, offset, kind, {aK: frozenset tags})] for direct calls in FN (callees in WANT
    when given)."""
    sites = []
    init = {a: frozenset({f"E{k}"}) for k, a in enumerate(AREGS)}

    def step(st, i, info, record):
        kind, rd, uses, base, callee, _ = info
        ins = fn.insns[i]
        if record and kind in ("call", "tail") and callee and (want is None or callee in want):
            sites.append((callee, ins.off if kind != "call" or ins.op in ("jal", "j") else fn.insns[i - 1].off,
                          kind, {a: st.get(a, frozenset({"X"})) for a in AREGS}))
        st = dict(st)
        for u in uses:
            t = st.get(u)
            if t and (t & {"W", "P", "I"}):
                st[u] = (t - {"W", "P", "I"}) | {"U"}
        if kind in ("call", "icall"):
            for r in CLOBBER:
                st[r] = frozenset({"X"})
            st["a0"] = frozenset({"R"})
        if rd:
            addr = (ins.op in ("addi", "mv") and (uses[:1] == ["sp"] or any(t == "LO12_I" for t, _ in ins.relocs)))
            if ins.op == "auipc" and ins.relocs:
                addr = True
            st[rd] = frozenset({"P" if addr else "I" if ins.op == "li" else "W"})
        return st

    _flow(fn, init, step, text_labels)
    return sites


def site_state(tags, caller_arity=None):
    """'set' (written for this call on every path), 'maybe' (defined on every path), 'unset'."""
    if tags <= {"W", "P", "I"}:
        return "set"
    ent = {int(t[1:]) for t in tags if t.startswith("E")}
    if "X" in tags or (caller_arity is not None and ent and max(ent) >= caller_arity):
        return "unset"
    return "maybe"


def disassemble(archive, objdump="riscv32-esp-elf-objdump", ar="riscv32-esp-elf-ar", readelf="riscv32-esp-elf-readelf"):
    """{member: (dis text, jump tables)} of an archive."""
    out = {}
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([ar, "x", str(archive)], cwd=d, check=True)
        for obj in sorted(Path(d).glob("*.o")):
            dis = subprocess.run([objdump, "-dr", str(obj)], capture_output=True, text=True, check=True).stdout
            rel = subprocess.run([objdump, "-r", str(obj)], capture_output=True, text=True, check=True).stdout
            sym = subprocess.run([readelf, "-sW", "-SW", str(obj)], capture_output=True, text=True, check=True).stdout
            out[obj.name] = (dis, jump_tables(rel, sym))
    return out


def address_refs(text):
    """Function symbols whose address is taken in data (R_RISCV_32) or text (HI20/LO12 not
    followed by a call): `objdump -r` and `-dr` text of one object."""
    refs = set()
    for line in text.splitlines():
        m = re.match(r"^[0-9a-f]+\s+R_RISCV_32\s+([A-Za-z_][\w.]*)", line)
        if m:
            refs.add(m[1])
        m = RELOC.match(line)
        if m and m[2] in ("HI20", "LO12_I") and not m[3].startswith("."):
            refs.add(m[3])
    return refs


def load(archive, **kw):
    """[Function] of an archive with per-object jump tables and text labels."""
    funcs = []
    for member, (dis, tables) in disassemble(archive, **kw).items():
        fs = parse(dis, member)
        labels = {lb for f in fs for lb in f.labels}
        for f in fs:
            f.jump_tables = tables
            f.text_labels = labels
        funcs += fs
    return funcs


def analyse(funcs, ret_regs=lambda name: ()):
    """{(member, name): entry_taint result} for FUNCS."""
    return {(f.member, f.name): entry_taint(f, f.text_labels, ret_regs(f.name)) for f in funcs}


def derive_arity(taint, arity_of):
    """Derived register count per body: highest entry register read, or forwarded to a callee
    known (ARITY_OF(callee) or the fixpoint itself) to take it. Returns ({key: n}, {key: [unresolved
    forwards]})."""
    by_name = {}
    for key in taint:
        by_name.setdefault(key[1], []).append(key)
    derived = {k: (max(t["reads"]) + 1 if t["reads"] else 0) for k, t in taint.items()}
    changed = True
    while changed:
        changed = False
        for key, t in taint.items():
            n = derived[key]
            for callee, j, origins in t["forwards"]:
                if callee is None:
                    continue
                keys = [(key[0], callee)] if (key[0], callee) in taint else by_name.get(callee, [])
                cn = max([derived[k] for k in keys], default=None)
                ext = arity_of(callee)
                cn = max(x for x in (cn, ext, -1) if x is not None)
                if cn > j:
                    n = max(n, max(origins) + 1)
            if n != derived[key]:
                derived[key], changed = n, True
    return derived, _unresolved(taint, derived)


# Pointer parameters of the C library and allocator calls the radio blobs make.
LIBC_POINTERS = {"memcpy": {0, 1}, "memmove": {0, 1}, "memset": {0}, "memcmp": {0, 1}, "bcmp": {0, 1},
                 "strlen": {0}, "strnlen": {0}, "strcpy": {0, 1}, "strncpy": {0, 1}, "strcmp": {0, 1},
                 "strncmp": {0, 1}, "strcat": {0, 1}, "strchr": {0}, "strstr": {0, 1}, "free": {0},
                 "sprintf": {0, 1}, "snprintf": {0, 2}, "vsnprintf": {0, 2}}


def derive_pointers(taint, pointers_of=lambda name: set()):
    """{key: set k}: entry registers each body dereferences, or passes unchanged (directly or
    through mv/addi copies) as an argument a callee dereferences: the callee's own result of
    this fixpoint, POINTERS_OF(callee) (catalog pointer parameters) or LIBC_POINTERS."""
    by_name = {}
    for key in taint:
        by_name.setdefault(key[1], []).append(key)
    ptrs = {k: set(t["derefs"]) for k, t in taint.items()}
    changed = True
    while changed:
        changed = False
        for key, t in taint.items():
            for callee, j, origins in t["forwards"]:
                if callee is None:
                    continue
                keys = [(key[0], callee)] if (key[0], callee) in taint else by_name.get(callee, [])
                known = set(LIBC_POINTERS.get(callee, ())) | set(pointers_of(callee) or ())
                for k in keys:
                    known |= ptrs[k]
                if j in known and not origins <= ptrs[key]:
                    ptrs[key] |= origins
                    changed = True
    return ptrs


def _unresolved(taint, derived):
    unresolved = {}
    for key, t in taint.items():
        for callee, j, origins in t["forwards"]:
            if callee is None and max(origins) >= derived[key]:
                unresolved.setdefault(key, []).append(j)
    return unresolved


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archive", type=Path)
    ap.add_argument("--function", action="append")
    args = ap.parse_args()
    funcs = load(args.archive)
    taint = analyse(funcs)
    derived, unresolved = derive_arity(taint, lambda name: None)
    for f in funcs:
        if args.function and f.name not in args.function:
            continue
        t = taint[(f.member, f.name)]
        print(json.dumps({"member": f.member, "name": f.name, "derived": derived[(f.member, f.name)],
                          "reads": sorted(t["reads"]), "derefs": sorted(t["derefs"]),
                          "unresolved_indirect": sorted(set(unresolved.get((f.member, f.name), [])))}))


if __name__ == "__main__":
    sys.exit(main())
