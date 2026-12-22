#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BT function-pointer table slot-reader census for the ESP32-C3 (bt-slots lane).

Tables: the RAM pointers r_plf_funcs_p, r_osi_funcs_p, r_modules_funcs_p, r_ip_funcs_p and
r_hli_funcs_p (esp32c3.rom.ld, 0x3fcdff80..0x3fcdff90). btdm_controller_init copies the flash
r_{plf,modules,ip}_funcs_ro tables into malloc blocks and stores them there; the flash
ble_*_funcs_reset installers then overwrite single slots.

usage:
  btslots.py rom ELF OUT_JSON            mask-ROM census for one revision (comment-free)
  btslots.py flash OUT_JSON ARCHIVE...   flash census over pinned archives (relocation seeds),
                                         plus the slot map (r_*_funcs_ro words and installer stores)
  btslots.py apply CENSUS SLOTMAP_DIR OUT_JSON   join with bt-strength's census.json
  btslots.py selftest                    positive and mutation controls on synthetic listings

Dataflow (one engine for ROM and flash). Per function (ROM: nm text symbols bound the ranges;
flash: each disassembled section), a forward analysis over the CFG with two components:
  may  : per register and per sp-relative stack slot, a set of tags (union at joins):
         ('C',v) constant; ('A',T) = &T_p; ('P',T,k) = table pointer + k; ('S',T,k) = the value
         loaded from slot k; ('PI',T) = table pointer + a non-constant; ('E',r) = entry value
         of argument register r; ('F',name) = a flash symbol address; ('R',) = callee return;
         ('L',) = other load; ('SP',) = stack address; ('X',) = anything else.
         Sets over CAP constants fold the constants into X; table tags are never dropped.
  must : the set of locations known non-zero (intersection at joins), from non-zero constants,
         stack addresses, and zero tests (beqz/bnez/beq/bne with zero, blez/bgtz/bltz/bgez) on
         the arm that excludes zero, propagated to every location that holds a copy of the tested
         value (copy tokens, killed at each redefinition so loop iterations never alias).
Calls clobber ra, t0-t6 and a0-a7 (ABI); s0-s11 and stack slots survive. Objdump '#' and '<sym>'
comments are stripped and never read. Seeds:
  ROM   constant tracking (lui/auipc/addi/add/mv/li) to the five pointer addresses, and, as a
        base-agnostic over-approximation (--lo12 events are flagged), any lw rd,LO(rX) with LO the
        low 12 bits of a pointer address gives P, and any addi rd,rX,LO (rd != sp) gives A.
  flash HI20/LO12 relocations naming r_*_funcs_p (lw -> P, addi -> A); R_RISCV_CALL gives direct
        call events; HI20/LO12 address formation of any other symbol gives ('F',name).
An indirect jump that is not a return (jr rX, rX != ra) and does not carry a slot value is
treated as a switch: an edge to every instruction of the function. Instructions still unreached
afterwards are counted (`unreached`) and analysed from an all-unknown state.
Events (no instruction text is recorded):
  SLOT-READ T k pc func        lw from P(T,k)
  CALL T k pc func args        jalr/jr of S(T,k); args = per a0..a7 {nz, tags}
  SLOT-READ-INDEXED, CALL-INDEXED   through PI (any slot)
  SLOT-WRITE T k pc func value  store into P(T,k)
  ESC-ARG / ESC-STORE / ESC-RET  A or P leaves the function (argument register at a call, a
                                 non-stack store, a0/a1 at a return)
  DIRECT callee pc func args    (flash) R_RISCV_CALL
  LWCALL k pc func base          base-agnostic cross-check: the value of any lw rd,k(base) reaches
                                 a jalr/jr; base is the may-set of the base register
"""
import bisect, collections, json, os, re, subprocess, sys

TABLES = {0x3fcdff80: "plf", 0x3fcdff84: "osi", 0x3fcdff88: "modules", 0x3fcdff8c: "ip", 0x3fcdff90: "hli"}
TNAME = {f"r_{t}_funcs_p": t for t in TABLES.values()}
ROTAB = {f"r_{t}_funcs_ro": t for t in ("plf", "modules", "ip", "cca")}
LO12 = {}
for a, t in TABLES.items():
    lo = a & 0xfff
    LO12[lo - 0x1000 if lo >= 0x800 else lo] = t
CAP = 24
KEEP_LO, KEEP_HI = 0x3fcdff80 - 2048, 0x3fcdff94 + 2048   # folding a constant here is counted
FOLDED_NEAR = [0]
CALLER = {"ra"} | {f"t{i}" for i in range(7)} | {f"a{i}" for i in range(8)}
ARGS = [f"a{i}" for i in range(8)]
LOADS = {"lw", "lh", "lhu", "lb", "lbu", "flw"}
STORES = {"sw", "sh", "sb", "fsw"}
BR2 = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "bgt", "ble", "bgtu", "bleu"}
BR1 = {"beqz", "bnez", "blez", "bgez", "bltz", "bgtz"}
NOWRITE = STORES | BR1 | BR2 | {"j", "jr", "ret", "fence", "fence.i", "ecall", "ebreak", "nop", "wfi", "mret",
                                 "unimp", "c.nop", ".insn", ".short", "csrw", "csrs", "csrc", "csrwi", "csrsi",
                                 "csrci", "section", "format"}
X = ("X",)
TOOL = "objdump"
ALLEDGES = os.environ.get("BTSLOTS_ALLEDGES") == "1"
TRACK_ENTRY = False   # set by the 'livein' command: report reads of entry argument values
RWMODE = False        # set by btrw.py: memory read/write classification (argument, global, unknown)
# set by screen-2/btscreen2.py (bt-screen2): offset-exact global tags and a hook on every non-stack load and
# store. FO(sym, addend) = a flash symbol address plus a known offset; GPO(g, k) = a pointer loaded from
# global g plus k; FI/GPI = the same plus an unknown index. Off by default (no change to the census above).
GWMODE = False
GW_OFFSETS = 8        # distinct FO/GPO offsets kept per base before widening (fold)
GW_HOOK = None        # GW_HOOK(emit, pc, op, mnemonic, base_tags, displacement, lo_relocs, stored_value_tags)
DRAM = (0x3fc80000, 0x3fd00000)


def rw_base(t, d, lorel_sym=None):
    """Classify one base tag of a memory access for RWMODE -> (class, ident, result tag)."""
    k = t[0]
    if k in ("E", "ED", "EP"):
        return "arg", t[1], ("EP", t[1])
    if k == "G":
        return "glob", t[1], ("GP", t[1])
    if k in ("GP", "GPO", "GPI"):
        return "glob", "*" + (hex(t[1]) if isinstance(t[1], int) else str(t[1])), ("GP", t[1])
    if k in ("FO", "FI"):
        return ("const", t[1], None) if _is_const_sym(t[1]) else ("glob", t[1], ("GP", t[1]))
    if k == "F":
        return ("const", t[1], None) if _is_const_sym(t[1]) else ("glob", t[1], ("GP", t[1]))
    if k == "C":
        a = (t[1] + (d or 0)) & 0xffffffff
        if DRAM[0] <= a < DRAM[1]:
            return "glob", a, ("GP", a)
        if 0x60000000 <= a < 0x60100000:
            return "mmio", a & ~0xfff, None
        if 0x3ff00000 <= a < 0x40060000:
            return "const", a, None
        return "unknown", a, None
    if k == "SP":
        return "stack", None, None
    if k == "K":
        return "const", None, None
    if k in ("A", "AK", "P", "PI", "S", "SI", "H"):
        return "table", t[1] if len(t) > 1 else None, None
    if k in ("LK", "CP"):
        return "ignore", None, None
    if k == "R" and len(t) > 1:
        return "ret", hex(t[1]), ("RP", t[1])
    if k == "RP":
        return "ret", "*" + hex(t[1]), ("RP", t[1])
    return "unknown", k, None


def _is_const_sym(sym):
    return sym.startswith((".rodata", ".srodata", ".LC")) or sym.endswith("_ro")   # control: every indirect jump to every instruction


def tool(name):
    return os.environ.get("CROSS", "riscv32-esp-elf-") + name


def imm(s):
    try:
        return int(s, 0)
    except (ValueError, TypeError):
        return None


MEM = re.compile(r"^(-?(?:0x)?[0-9a-f]+)?\((\w+)\)$")


def norm(r):
    return "s0" if r == "fp" else r


# ---------------------------------------------------------------- listings

def parse_listing(text, mode):
    """-> list of streams: dict(name, member, ins=[(pc, mn, ops, rels)], entries={pc: name})."""
    streams, member, sec, cur, entries = [], "", None, None, {}

    def flush():
        if cur:
            streams.append(dict(name=f"{member}:{sec}", member=member, section=sec, ins=cur, entries=dict(entries)))

    for line in text.splitlines():
        m = re.match(r"^(\S+):\s+file format", line)
        if m:
            flush()
            member, cur, entries = os.path.basename(m.group(1)), None, {}
            continue
        m = re.match(r"^Disassembly of section (\S+):", line)
        if m:
            flush()
            sec, cur, entries = m.group(1), [], {}
            continue
        if cur is None:
            continue
        m = re.match(r"^([0-9a-f]+) <(.*)>:$", line)
        if m:
            if not m.group(2).startswith(".L"):
                entries[int(m.group(1), 16)] = m.group(2)
            continue
        m = re.match(r"^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*?)\s*$", line)
        if m:
            ops = re.sub(r"\s*#.*$", "", m.group(3))
            ops = re.sub(r"\s*<[^>]*>", "", ops).strip()
            mn = m.group(2)
            if mn.startswith("c.") and mn not in ("c.nop",):
                mn = mn[2:]
            cur.append([int(m.group(1), 16), mn, [norm(o.strip()) for o in ops.split(",")] if ops else [], []])
            continue
        m = re.match(r"^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)", line)
        if m and cur:
            sym, add = m.group(3), 0
            mm = re.match(r"^(.*?)([+-]0x[0-9a-f]+)$", sym)
            if mm:
                sym, add = mm.group(1), int(mm.group(2), 16)
            if m.group(2) not in ("R_RISCV_RELAX", "R_RISCV_ALIGN"):
                cur[-1][3].append((m.group(2), sym, add))
    flush()
    for st in streams:
        for x in st["ins"]:
            _mutate(x, NOPS.get((st["member"], st["section"], x[0])))
    return streams


def _mutate(x, how):
    if how == "nop":
        x[1], x[2] = "nop", []
    elif how == "j":
        # a conditional branch made unconditional: both arms keep their code reachable from
        # the dispatch, but the branch no longer proves anything about its register
        x[1], x[2], x[3] = "j", [x[2][-1]], []


def _nops():
    out = {}
    for item in filter(None, os.environ.get("BTSLOTS_NOP", "").split(",")):
        how = "nop"
        if item.endswith("=j"):
            item, how = item[:-2], "j"
        a, b, c = item.rsplit(":", 2)
        out[(a, b, int(c, 16))] = how
    return out


# mutation control: BTSLOTS_NOP=member:section:pc[=j][,...] (ROM: rom::pc). The instruction becomes
# a nop, or with =j a conditional branch becomes an unconditional jump to its target
NOPS = _nops()


def rom_streams(elf):
    dis = subprocess.run([tool("objdump"), "-d", "--no-show-raw-insn", elf], capture_output=True, text=True,
                         check=True).stdout
    nm = subprocess.run([tool("nm"), "-n", elf], capture_output=True, text=True, check=True).stdout
    starts, names = [], {}
    for line in nm.splitlines():
        p = line.split()
        if len(p) == 3 and p[1] in "tTwW":
            a = int(p[0], 16)
            if a not in names:
                starts.append(a)
                names[a] = p[2]
    starts.sort()
    ins = []
    for line in dis.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*$", line)
        if m:
            ops = re.sub(r"\s*#.*$", "", m.group(3))
            ops = re.sub(r"\s*<[^>]*>", "", ops).strip()
            mn = m.group(2)
            if mn.startswith("c.") and mn != "c.nop":
                mn = mn[2:]
            ins.append([int(m.group(1), 16), mn, [norm(o.strip()) for o in ops.split(",")] if ops else [], []])
    for x in ins:
        _mutate(x, NOPS.get(("rom", "", x[0])))
    inj = os.environ.get("BTSLOTS_INJECT")
    if inj:
        # mutation control: append a hand-written function (objdump text form) as a new symbol
        for line in open(inj):
            m = re.match(r"\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*$", line)
            if m:
                ins.append([int(m.group(1), 16), m.group(2), [norm(o.strip()) for o in m.group(3).split(",")] if m.group(3) else [], []])
                if not any(a == int(m.group(1), 16) for a in starts) and len([1 for x in ins if x[0] == int(m.group(1), 16)]) == 1 and "injected" not in names.values():
                    starts.append(int(m.group(1), 16))
                    names[int(m.group(1), 16)] = "injected"
        starts.sort()
    ins.sort()
    groups = collections.OrderedDict()
    for x in ins:
        i = bisect.bisect_right(starts, x[0]) - 1
        fa = starts[i] if i >= 0 else 0
        groups.setdefault(fa, []).append(x)
    streams = [dict(name=names.get(fa, hex(fa)), member="rom", section="", ins=v, entries={fa: names.get(fa, hex(fa))},
                    start=fa) for fa, v in groups.items()]
    return streams, starts, names


# ---------------------------------------------------------------- engine

def fold(s):
    s = frozenset(s) if s else frozenset([X])
    consts = [x for x in s if x[0] == "C"]
    if GWMODE:
        # bt-screen2: never fold a DRAM address into X (a global's address must stay visible to the escape
        # scan): past CAP, DRAM constants become G (address plus an unknown index) at both ends of their range.
        # Offset tags FO/GPO widen to FI/GPI past GW_OFFSETS distinct offsets per base, so loops terminate.
        dram = sorted(x[1] for x in consts if DRAM[0] <= x[1] < DRAM[1])
        out = set(s)
        if len(consts) > CAP:
            out = {x for x in out if x[0] != "C"} | {X}
            if len(dram) <= CAP:
                out |= {("C", v) for v in dram}
            else:
                out |= {("G", dram[0]), ("G", dram[-1])}
        for kind, wide in (("FO", "FI"), ("GPO", "GPI")):
            per = collections.Counter(x[1] for x in out if x[0] == kind)
            for base, n in per.items():
                if n > GW_OFFSETS:
                    out = {x for x in out if not (x[0] == kind and x[1] == base)} | {(wide, base)}
        return frozenset(out)
    if len(consts) > CAP:
        # fold constants into X; count any folded constant within a 12-bit displacement of a
        # table pointer (a load through it could have been a pointer load: reported, not hidden)
        if any(KEEP_LO <= x[1] < KEEP_HI for x in consts):
            FOLDED_NEAR[0] += 1
        s = frozenset(x for x in s if x[0] != "C") | {X}
    return s


class St:
    __slots__ = ("may", "nz", "tok", "spd")

    def __init__(self, may, nz, tok, spd):
        self.may, self.nz, self.tok, self.spd = may, nz, tok, spd

    def copy(self):
        return St(dict(self.may), set(self.nz), dict(self.tok), self.spd)

    def key(self):
        return (tuple(sorted((k, tuple(sorted(v))) for k, v in self.may.items())), tuple(sorted(self.nz)),
                tuple(sorted(self.tok.items())), self.spd)


def join(a, b):
    if a.spd != b.spd:
        # stack frames disagree: forget stack slots (counted by the caller)
        may = {k: v for k, v in a.may.items() if not k.startswith("stk")}
        bm = {k: v for k, v in b.may.items() if not k.startswith("stk")}
        a = St(may, {x for x in a.nz if not x.startswith("stk")}, {k: v for k, v in a.tok.items() if not k.startswith("stk")}, None)
        b = St(bm, {x for x in b.nz if not x.startswith("stk")}, {k: v for k, v in b.tok.items() if not k.startswith("stk")}, None)
    may = {}
    for k in set(a.may) | set(b.may):
        may[k] = fold(a.may.get(k, frozenset([X])) | b.may.get(k, frozenset([X])))
    return St(may, a.nz & b.nz, {k: v for k, v in a.tok.items() if b.tok.get(k) == v}, a.spd)


def entry_state():
    may = {r: frozenset([("E", r)]) for r in ARGS}
    may["sp"] = frozenset([("SP",)])
    may["zero"] = frozenset([("C", 0)])
    return St(may, {"sp"}, {r: ("entry", r) for r in ARGS}, 0)


def unknown_state():
    may = {"sp": frozenset([("SP",)]), "zero": frozenset([("C", 0)])}
    return St(may, {"sp"}, {}, None)


def table_of_const(v):
    return TABLES.get(v)


def run_stream(st_name, ins, entries, ev, mode, lo12=False, faddr=None, jt=None, probe=None):
    """Analyse one function/section. ev: list to append events to. faddr: pc -> function name."""
    if not ins:
        return dict(unreached=0, spd_conflicts=0)
    idx = {x[0]: i for i, x in enumerate(ins)}
    pcs = [x[0] for x in ins]
    state = {}
    work = []
    for e in sorted(entries) or [pcs[0]]:
        if e in idx:
            state[e] = entry_state()
            work.append(e)
    if not work:
        state[pcs[0]] = entry_state()
        work.append(pcs[0])
    stats = dict(unreached=0, spd_conflicts=0)
    seen_events = set()
    fname_of = (lambda pc: faddr(pc)) if faddr else (lambda pc: st_name)
    hi = {}  # flash: lui with HI20 reloc -> symbol (per pc)

    def emit(kind, pc, **kw):
        key = (kind, pc, json.dumps(kw, sort_keys=True, default=str))
        if key in seen_events:
            return
        seen_events.add(key)
        d = dict(kind=kind, pc=hex(pc), func=fname_of(pc))
        d.update(kw)
        ev.append(d)

    def process(pc, st_in, record):
        i = idx[pc]
        _, mn, o, rels = ins[i]
        st = st_in.copy()
        relsyms = {t: (s, a) for t, s, a in rels}

        def val(r):
            if r in ("zero", "x0"):
                return frozenset([("C", 0)])
            return st.may.get(r, frozenset([X]))

        def isnz(r):
            if r in st.nz:
                return True
            v = val(r)
            if all((t[0] == "C" and t[1] != 0) or t[0] in ("SP", "A") for t in v):
                return True
            return False

        def setreg(d, v, nz=False, tok=None):
            if d in ("zero", "x0") or d is None:
                return
            v = fold(v)
            st.may[d] = v
            newtok = tok if tok is not None else ("def", pc, d)
            if tok is None:
                for k in [k for k, t in st.tok.items() if t == newtok]:
                    del st.tok[k]
            st.tok[d] = newtok
            if nz or all((t[0] == "C" and t[1] != 0) or t[0] in ("SP", "A") for t in v):
                st.nz.add(d)
            else:
                st.nz.discard(d)

        def stk(off):
            return None if st.spd is None else f"stk{st.spd + off}"

        def argfacts():
            out = {}
            for r in ARGS:
                v = val(r)
                out[r] = dict(nz=isnz(r), tags=sorted(_tagstr(t) for t in v))
            return out

        def tags_of_tables(v):
            return [t for t in v if t[0] in ("A", "P", "PI")]

        succ_extra = None
        if record and TRACK_ENTRY:
            rd = set()
            if mn in ("jal", "jalr", "jr", "j", "ret"):
                if mn in ("jalr", "jr") and o:
                    mm0 = MEM.match(o[-1])
                    rd.add(mm0.group(2) if mm0 else o[-1])
                if mn in ("jal", "jalr") or (mn == "jr" and o and o[0] != "ra"):
                    rd |= set(ARGS)          # a call (or tail call) may read every argument register
                if mn == "ret" or (mn == "jr" and o and o[0] == "ra"):
                    rd |= {"a0", "a1"}
                if mn in ("j", "jal") and o and re.fullmatch(r"[0-9a-f]+", o[-1]) and int(o[-1], 16) not in idx:
                    rd |= set(ARGS)          # a jump out of the function is a tail call
            elif mn in STORES:
                rd.add(o[0])
                mm0 = MEM.match(o[-1]) if o else None
                if mm0:
                    rd.add(mm0.group(2))
            elif mn in BR1 or mn in BR2:
                rd |= set(o[:2])
            else:
                for x in o[1:]:
                    mm0 = MEM.match(x)
                    rd.add(mm0.group(2) if mm0 else x)
            if rels and any(r[0] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT") for r in rels):
                rd |= set(ARGS)
            hit = sorted({t[1] for r in rd for t in st.may.get(r, ()) if t[0] == "E"})
            if hit:
                emit("ENTRY-READ", pc, regs=hit)
        fall = True
        dst = o[0] if o else None
        # ---- calls and jumps
        if mn in ("jal", "jalr", "jr", "ret", "call", "tail") or (mn == "j"):
            is_ret = mn == "ret" or (mn == "jr" and o and o[0] == "ra") or (mn == "jalr" and o and o[-1] in ("0(ra)",) and o[0] == "zero")
            if mn in ("jalr", "jr") and not is_ret:
                if mn == "jr":
                    link = False
                    src = o[0]
                elif len(o) == 1:
                    link, src = True, o[0]
                else:
                    link, src = o[0] not in ("zero", "x0"), o[1]
                mm = MEM.match(src)
                tr = mm.group(2) if mm else src
                tv = val(tr)
                cps = [t for t in tv if t[0] == "CP"]
                if cps and link:
                    for r in CALLER:
                        st.may[r] = frozenset([_rtag(cps[0][1] if len(cps[0]) > 1 else pc)]) if r in ("a0", "a1") else frozenset([X])
                        st.nz.discard(r)
                        st.tok[r] = ("call", pc, r)
                    return st, None, None
                if True:
                    slot = [t for t in tv if t[0] == "S"]
                    for t in slot:
                        if record:
                            emit("CALL", pc, table=t[1], slot=t[2], tail=not link, args=argfacts())
                    if any(t[0] == "SI" for t in tv) and record:
                        emit("CALL-INDEXED", pc, tables=sorted({t[1] for t in tv if t[0] == "SI"}), tail=not link, args=argfacts())
                    for t in tv:
                        if t[0] == "LK" and record:
                            emit("LWCALL", pc, k=t[1], load_pc=hex(t[2]), tail=not link)
                    if not slot and record and not any(t[0] in ("SI", "LK") for t in tv):
                        emit("OPAQUE-CALL", pc, tail=not link)
                    is_switch = (not link and jt is not None and any(t in idx for t in jt))
                    if RWMODE and record and not slot and not is_switch:
                        cs = [t[1] for t in tv if t[0] == "C"]
                        if cs and all(t[0] == "C" for t in tv):
                            for c in cs:
                                emit("JAL", pc, target=hex(c), tail=not link, args=argfacts())
                        else:
                            emit("RW-OPAQUE", pc, tail=not link, args=argfacts(),
                                 target=sorted(_tagstr(t) for t in tv if t[0] != "LK"))
                    if not link:
                        # tail call through a register, or a switch jump: be conservative
                        if not slot:
                            if jt is None or ALLEDGES:
                                succ_extra = "all"
                                if record:
                                    emit("INDIRECT-JUMP", pc, targets="all")
                            else:
                                # targets: jump-table words and code-formed addresses inside this
                                # function; none means the jr is a tail call
                                tg = sorted(t for t in jt if t in idx)
                                succ_extra = ("set", tg)
                                if record:
                                    emit("INDIRECT-JUMP", pc, targets=len(tg))
                        fall = False
                for r in ARGS:
                    if record and tags_of_tables(val(r)):
                        emit("ESC-ARG", pc, reg=r, tags=sorted(_tagstr(t) for t in tags_of_tables(val(r))),
                             callee=sorted(_tagstr(t) for t in tv if t[0] in ("S", "SI", "F", "C")) or ["opaque"])
                if link:
                    for r in CALLER:
                        st.may[r] = frozenset([_rtag(pc)]) if r in ("a0", "a1") else frozenset([X])
                        st.nz.discard(r)
                        st.tok[r] = ("call", pc, r)
                return st, ([] if not fall else None), succ_extra
            if is_ret:
                if RWMODE and record:
                    emit("RET", pc, a0=sorted(_tagstr(t) for t in val("a0") if t[0] != "LK"))
                for r in ("a0", "a1"):
                    if record and tags_of_tables(val(r)):
                        emit("ESC-RET", pc, reg=r, tags=sorted(_tagstr(t) for t in tags_of_tables(val(r))))
                return st, [], None
            if mn == "jal":
                link = not (len(o) >= 2 and o[0] in ("zero", "x0"))
                tgt = imm("0x" + o[-1]) if o and re.fullmatch(r"[0-9a-f]+", o[-1]) else None
                if record:
                    for r in ARGS:
                        if tags_of_tables(val(r)):
                            emit("ESC-ARG", pc, reg=r, tags=sorted(_tagstr(t) for t in tags_of_tables(val(r))),
                                 callee=["jal:" + (hex(tgt) if tgt is not None else "?")])
                if RWMODE and record and (link or tgt not in idx):
                    emit("JAL", pc, target=hex(tgt) if tgt is not None else "?", tail=not link, args=argfacts())
                if not link:
                    return st, ([tgt] if tgt in idx else []), None
                for r in CALLER:
                    st.may[r] = frozenset([_rtag(pc)]) if r in ("a0", "a1") else frozenset([X])
                    st.nz.discard(r)
                    st.tok[r] = ("call", pc, r)
                return st, None, None
            if mn == "j":
                tgt = imm("0x" + o[-1]) if o and re.fullmatch(r"[0-9a-f]+", o[-1]) else None
                if RWMODE and record and tgt not in idx:
                    emit("JAL", pc, target=hex(tgt) if tgt is not None else "?", tail=True, args=argfacts())
                return st, ([tgt] if tgt in idx else []), None
        # ---- flash direct calls (auipc ra + jalr ra with R_RISCV_CALL on the auipc)
        callrel = [r for r in rels if r[0] in ("R_RISCV_CALL", "R_RISCV_CALL_PLT")]
        if callrel and mn == "auipc":
            if record:
                emit("DIRECT", pc, callee=callrel[0][1], addend=callrel[0][2], args=argfacts())
                for r in ARGS:
                    if tags_of_tables(val(r)):
                        emit("ESC-ARG", pc, reg=r, tags=sorted(_tagstr(t) for t in tags_of_tables(val(r))),
                             callee=["F:" + callrel[0][1]])
            # the paired jalr ra makes the call; mark ra so it is not taken for an indirect call
            st.may["ra"] = frozenset([("CP", pc)])
            return st, None, None
        # ---- branches (must facts)
        if mn in BR1 or mn in BR2:
            tgt = imm("0x" + o[-1]) if re.fullmatch(r"[0-9a-f]+", o[-1] or "") else None
            nxt = ins[i + 1][0] if i + 1 < len(ins) else None
            reg, nz_on = None, None
            if mn in BR1:
                reg = o[0]
                nz_on = {"beqz": "fall", "bnez": "tgt", "blez": "fall", "bgtz": "tgt", "bltz": "tgt", "bgez": "fall"}[mn]
            elif mn in ("beq", "bne") and ("zero" in o[:2]):
                reg = o[1] if o[0] == "zero" else o[0]
                nz_on = "fall" if mn == "beq" else "tgt"
            outs = []
            for arm, s in (("fall", nxt), ("tgt", tgt)):
                if s is None or s not in idx:
                    continue
                sst = st.copy()
                if reg and nz_on == arm:
                    t = sst.tok.get(reg)
                    sst.nz.add(reg)
                    if t is not None:
                        for k, tt in sst.tok.items():
                            if tt == t:
                                sst.nz.add(k)
                outs.append((s, sst))
            return None, outs, None
        # ---- data instructions
        hirel = [r for r in rels if r[0] == "R_RISCV_HI20"]
        lorel = [r for r in rels if r[0] in ("R_RISCV_LO12_I", "R_RISCV_LO12_S")]
        new = None
        nzflag = False
        tokv = None
        if mn == "lui" and len(o) == 2:
            if hirel:
                new = {("H", hirel[0][1], hirel[0][2])}
            elif imm(o[1]) is not None:
                new = {("C", (imm(o[1]) << 12) & 0xffffffff)}
        elif mn == "auipc" and len(o) == 2 and imm(o[1]) is not None and mode == "rom":
            new = {("C", (pc + (imm(o[1]) << 12)) & 0xffffffff)}
        elif mn == "li" and len(o) == 2 and imm(o[1]) is not None:
            new = {("C", imm(o[1]) & 0xffffffff)}
        elif mn in ("addi", "mv") and (lorel or mn == "addi" or mn == "mv"):
            if mn == "mv" and len(o) == 2 and not lorel:
                if o[1] in ("zero", "x0"):
                    new = {("C", 0)}
                else:
                    v = val(o[1])
                    tokv = st.tok.get(o[1])
                    if tokv is None:
                        tokv = ("def", pc, o[1])
                        for k in [k for k, t in st.tok.items() if t == tokv]:
                            del st.tok[k]
                        st.tok[o[1]] = tokv
                    if dst not in ("zero", "x0"):
                        st.may[dst] = v
                        st.tok[dst] = tokv
                        if o[1] in st.nz or isnz(o[1]):
                            st.nz.add(dst)
                        else:
                            st.nz.discard(dst)
                    new = "done"
            else:
                src = o[1] if len(o) >= 2 else o[0]
                k = imm(o[2]) if len(o) == 3 else (imm(o[1]) if len(o) == 2 and mn == "addi" else 0)
                if mn == "mv":
                    k = 0
                if lorel:
                    sym, add = lorel[0][1], lorel[0][2]
                    if sym in TNAME:
                        new = {("A", TNAME[sym])}
                    elif GWMODE:
                        new = {("FO", sym, add)}
                    else:
                        new = {("F", sym)}
                elif k is not None:
                    v = val(src)
                    out = set()
                    for t in v:
                        if t[0] == "C":
                            c = (t[1] + k) & 0xffffffff
                            out.add(("C", c))
                            if c in TABLES:
                                out.add(("A", TABLES[c]))
                        elif t[0] == "P":
                            out.add(("P", t[1], t[2] + k))
                        elif t[0] == "PI":
                            out.add(t)
                        elif t[0] == "SP":
                            out.add(("SP",))
                        elif t[0] == "A":
                            out.add(("AK", t[1], k) if k else t)
                        elif RWMODE and t[0] in ("E", "ED"):
                            out.add(("ED", t[1]))
                        elif GWMODE and t[0] == "FO":
                            out.add(("FO", t[1], t[2] + k))
                        elif GWMODE and t[0] in ("GP", "GPO"):
                            out.add(("GPO", t[1], (t[2] if t[0] == "GPO" else 0) + k) if k else t)
                        elif GWMODE and t[0] in ("FI", "GPI"):
                            out.add(t)
                        elif RWMODE and t[0] in ("EP", "G", "GP", "F", "R", "RP"):
                            out.add(t)
                        else:
                            out.add(X)
                    if lo12 and mode == "rom" and k in LO12 and dst != "sp":
                        out.add(("A", LO12[k]))
                    if src == "sp" and dst == "sp":
                        if st.spd is not None:
                            st.spd += k
                        return st, None, None
                    new = out
                    if src == "sp":
                        nzflag = True
        elif mn == "add" and len(o) == 3:
            va, vb = val(o[1]), val(o[2])
            out = set()
            for t in va | vb:
                if t[0] in ("P", "PI"):
                    other = vb if t in va else va
                    if all(x[0] == "C" for x in other):
                        for x in other:
                            out.add(("P", t[1], (t[2] if t[0] == "P" else 0) + x[1]) if t[0] == "P" else t)
                    else:
                        out.add(("PI", t[1]))
            if all(x[0] == "C" for x in va) and all(x[0] == "C" for x in vb) and len(va) * len(vb) <= CAP:
                out |= {("C", (x[1] + y[1]) & 0xffffffff) for x in va for y in vb}
            elif RWMODE:
                for t in va | vb:
                    if GWMODE and t[0] in ("FO", "FI"):
                        out.add(("FI", t[1]))
                        continue
                    if GWMODE and t[0] in ("GP", "GPO", "GPI"):
                        out.add(("GPI", t[1]))
                        continue
                    if t[0] in ("E", "ED"):
                        out.add(("ED", t[1]))
                    elif t[0] in ("EP", "G", "GP", "F", "R", "RP"):
                        out.add(t)
                    elif t[0] == "C" and DRAM[0] <= t[1] < DRAM[1]:
                        out.add(("G", t[1]))
                    elif t[0] == "C" and 0x3ff00000 <= t[1] < 0x40060000:
                        out.add(("K",))          # indexed constant data (ROM DROM/IROM)
            if not out:
                out = {X}
            new = out
        elif mn in LOADS and len(o) == 2:
            m = MEM.match(o[1])
            d = imm(m.group(1) or "0") if m else None
            base = m.group(2) if m else None
            out = set()
            if base == "sp" and d is not None:
                loc = stk(d)
                if loc is not None and mn == "lw":
                    v = st.may.get(loc, frozenset([X]))
                    st.may[dst] = v
                    t = st.tok.get(loc)
                    if t is None:
                        t = ("def", pc, dst)
                        for kk in [kk for kk, tt in st.tok.items() if tt == t]:
                            del st.tok[kk]
                    st.tok[dst] = t
                    if loc in st.nz:
                        st.nz.add(dst)
                    else:
                        st.nz.discard(dst)
                    return st, None, None
                out.add(X)
            else:
                bv = val(base) if base else frozenset([X])
                if lorel and mn == "lw":
                    sym = lorel[0][1]
                    if sym in TNAME:
                        out.add(("P", TNAME[sym], 0))
                        if record:
                            emit("PTR-LOAD", pc, table=TNAME[sym])
                    else:
                        out.add(("L",))
                for t in bv:
                    if t[0] == "C" and d is not None and mn == "lw":
                        c = (t[1] + d) & 0xffffffff
                        if c in TABLES:
                            out.add(("P", TABLES[c], 0))
                            if record:
                                emit("PTR-LOAD", pc, table=TABLES[c])
                    elif t[0] == "A" and mn == "lw":
                        if d == 0:
                            out.add(("P", t[1], 0))
                            if record:
                                emit("PTR-LOAD", pc, table=t[1])
                        elif record:
                            emit("LOAD-A-OTHER", pc, table=t[1], off=d)
                    elif t[0] == "AK" and mn == "lw":
                        if d + t[2] == 0:
                            out.add(("P", t[1], 0))
                            if record:
                                emit("PTR-LOAD", pc, table=t[1])
                    elif t[0] == "P" and d is not None:
                        k = t[2] + d
                        if mn == "lw":
                            out.add(("S", t[1], k))
                        if record:
                            emit("SLOT-READ", pc, table=t[1], slot=k, width=mn)
                    elif t[0] == "PI":
                        out.add(("SI", t[1]))
                        if record:
                            emit("SLOT-READ-INDEXED", pc, table=t[1], width=mn)
                if lo12 and mode == "rom" and mn == "lw" and d in LO12:
                    out.add(("P", LO12[d], 0))
                    if record:
                        emit("PTR-LOAD-LO12", pc, table=LO12[d])
                if mn == "lw" and d is not None:
                    out.add(("LK", d, pc))
                out.add(("L",))
                if RWMODE:
                    out.discard(("L",))
                    out |= _rw_access(emit if record else None, pc, "R", bv, d, lorel)
                if GW_HOOK is not None and record:
                    GW_HOOK(emit, pc, "R", mn, bv, d, lorel, None)
            new = out
        elif mn in STORES and len(o) == 2:
            m = MEM.match(o[1])
            d = imm(m.group(1) or "0") if m else None
            base = m.group(2) if m else None
            sv = val(o[0])
            if base == "sp" and d is not None and mn == "sw":
                loc = stk(d)
                if loc is not None:
                    st.may[loc] = sv
                    t = st.tok.get(o[0])
                    if t is None and o[0] not in ("zero",):
                        t = ("def", pc, o[0])
                        for kk in [kk for kk, tt in st.tok.items() if tt == t]:
                            del st.tok[kk]
                        st.tok[o[0]] = t
                    if t is not None:
                        st.tok[loc] = t
                    else:
                        st.tok.pop(loc, None)
                    if isnz(o[0]):
                        st.nz.add(loc)
                    else:
                        st.nz.discard(loc)
                elif record and tags_of_tables(sv):
                    emit("ESC-STORE", pc, untracked_stack=True, tags=sorted(_tagstr(t) for t in tags_of_tables(sv)))
            else:
                bv = val(base) if base else frozenset([X])
                if base == "sp" and record and tags_of_tables(sv):
                    emit("ESC-STORE", pc, untracked_stack=True, tags=sorted(_tagstr(t) for t in tags_of_tables(sv)))
                for t in bv:
                    if t[0] == "P" and d is not None and record:
                        emit("SLOT-WRITE", pc, table=t[1], slot=t[2] + d, width=mn,
                             value=sorted(_tagstr(x) for x in sv))
                    elif t[0] == "PI" and record:
                        emit("SLOT-WRITE-INDEXED", pc, table=t[1], value=sorted(_tagstr(x) for x in sv))
                    elif t[0] in ("A", "AK") and record:
                        emit("PTR-WRITE", pc, table=t[1], value=sorted(_tagstr(x) for x in sv))
                    elif t[0] == "C" and d is not None and ((t[1] + d) & 0xffffffff) in TABLES and record:
                        emit("PTR-WRITE", pc, table=TABLES[(t[1] + d) & 0xffffffff], value=sorted(_tagstr(x) for x in sv))
                if lorel and lorel[0][1] in TNAME and record:
                    emit("PTR-WRITE", pc, table=TNAME[lorel[0][1]], value=sorted(_tagstr(x) for x in sv))
                if record and tags_of_tables(sv) and base != "sp":
                    emit("ESC-STORE", pc, tags=sorted(_tagstr(t) for t in tags_of_tables(sv)))
                if RWMODE and base != "sp":
                    _rw_access(emit if record else None, pc, "W", bv, d, lorel)
                if GW_HOOK is not None and record and base != "sp":
                    GW_HOOK(emit, pc, "W", mn, bv, d, lorel, sv)
            return st, None, None
        if new == "done":
            return st, None, None
        if new is not None and dst:
            if any(t[0] == "H" for t in new) and mode == "flash":
                st.may[dst] = frozenset(new)
                st.nz.discard(dst)
                st.tok[dst] = ("def", pc, dst)
                return st, None, None
            setreg(dst, new, nz=nzflag)
            return st, None, None
        if dst and mn not in NOWRITE and not mn.startswith("b"):
            if mn in ("csrr", "csrrs", "csrrw", "csrrc", "csrrsi", "csrrci", "csrrwi") or True:
                setreg(dst, {X})
        return st, None, None

    def flow(record):
        for e in list(work):
            pass
        q = list(work)
        skip_next = set()
        while q:
            pc = q.pop()
            st_in = state[pc]
            res = process(pc, st_in, record=False)
            st_out, outs, extra = res
            i = idx[pc]
            succs = []
            if outs is None:
                nxt = ins[i + 1][0] if i + 1 < len(ins) else None
                succs = [(nxt, st_out)] if nxt is not None else []
            elif outs and isinstance(outs[0], tuple):
                succs = outs
            else:
                succs = [(s, st_out) for s in outs]
            if extra == "all":
                # no jump-table words known: every instruction with the same frame (a switch
                # target shares the frame of its dispatch), and any not yet reached
                succs = succs + [(p, st_out) for p in pcs]
                stats["switch_all_edges"] = stats.get("switch_all_edges", 0) + 1
            elif isinstance(extra, tuple) and extra[0] == "set":
                succs = succs + [(p, st_out) for p in extra[1]]
            for s, sst in succs:
                if s not in idx:
                    continue
                old = state.get(s)
                if old is None:
                    state[s] = sst.copy()
                    q.append(s)
                else:
                    nj = join(old, sst)
                    if old.spd != sst.spd and old.spd is not None:
                        stats["spd_conflicts"] += 1
                    if nj.key() != old.key():
                        state[s] = nj
                        q.append(s)

    flow(False)
    # unreached instructions: analyse from an all-unknown state (sound for 'may' only w.r.t. tags
    # that originate inside the unreached region; counted so a reviewer sees them)
    unreached = [p for p in pcs if p not in state]
    set_un = set(unreached)
    stats["unreached"] = len(unreached)
    if unreached:
        ev.append(dict(kind="UNREACHED", func=st_name, count=len(unreached), first=hex(unreached[0]), pc=hex(unreached[0])))
    if unreached:
        # each maximal run of unreached instructions is taken as an unnamed function entry
        work[:] = []
        prev = None
        for p in unreached:
            i = idx[p]
            state[p] = entry_state() if (i == 0 or pcs[i - 1] not in set_un) else None
            if state[p] is None:
                del state[p]
            else:
                work.append(p)
        flow(False)
        for p in unreached:
            if p not in state:
                state[p] = unknown_state()
                work[:] = [p]
                flow(False)
    # final recording pass over the fixed point
    stats["spd_unknown_pcs"] = sum(1 for p in pcs if p in state and state[p].spd is None)
    if probe is not None:
        for p in list(probe):
            probe[p] = state.get(p)
    e0 = len(ev)
    for pc in pcs:
        if pc in state:
            process(pc, state[pc], record=True)
    for e in ev[e0:]:
        if e["kind"] == "LWCALL":
            lp = int(e["load_pc"], 16)
            _, _, o, rels = ins[idx[lp]]
            m = MEM.match(o[1]) if len(o) == 2 else None
            b = m.group(2) if m else None
            bv = state[lp].may.get(b, frozenset([X])) if b and b != "zero" else frozenset([("C", 0)])
            e["base"] = sorted(_tagstr(t) for t in bv if t[0] != "LK")[:12]
            e["base_reloc"] = [r[1] for r in rels if r[0].startswith("R_RISCV_LO12")]
    return stats


def _rtag(pc):
    return ("R", pc) if RWMODE else ("R",)


def _rw_access(emit, pc, op, bv, d, lorel):
    """RWMODE: record one memory access (op R/W) per base class; return result tags for loads."""
    res = set()
    seen = set()
    if lorel and lorel[0][1] not in TNAME:
        sym = lorel[0][1]
        cls = "const" if _is_const_sym(sym) else "glob"
        seen.add((cls, sym))
        if cls == "glob":
            res.add(("GP", sym))
    else:
        for t in bv:
            cls, ident, rt = rw_base(t, d)
            seen.add((cls, ident))
            if rt:
                res.add(rt)
    if emit:
        for cls, ident in sorted(seen, key=str):
            if cls not in ("stack", "table", "const", "ignore"):
                emit("RW", pc, op=op, cls=cls, ident=hex(ident) if isinstance(ident, int) else ident)
    if any(c in ("unknown", "stack", "const", "mmio") for c, _ in seen) or (not res and not any(c == "table" for c, _ in seen)):
        res.add(("L",))
    return res


def _tagstr(t):
    if t[0] == "C":
        return "C:" + hex(t[1])
    return ":".join(str(x) for x in t)


# ---------------------------------------------------------------- ROM reachability

def ld_bindings(idf):
    """name -> address for every uncommented assignment in the C3 ROM scripts a default
    (minimum revision 3) BT image may link, plus the eco7 scripts reported separately."""
    d = os.path.join(idf, "components/esp_rom/esp32c3/ld")
    out, eco7 = {}, {}
    for f in sorted(os.listdir(d)):
        if not f.endswith(".ld"):
            continue
        txt = re.sub(r"/\*.*?\*/", "", open(os.path.join(d, f)).read(), flags=re.S)
        for m in re.finditer(r"(?:PROVIDE\s*\(\s*)?([A-Za-z_][\w.$]*)\s*=\s*(0x[0-9a-fA-F]+)\s*\)?\s*;", txt):
            (eco7 if "eco7" in f else out).setdefault(m.group(1), (int(m.group(2), 16), f))
    return out, eco7


def code_consts(ins, lo, hi):
    """Addresses in [lo, hi) formed by lui/auipc + addi in the function (computed jump targets)."""
    regs, out = {}, set()
    for pc, mn, o, _ in ins:
        if mn == "lui" and len(o) == 2 and imm(o[1]) is not None:
            regs[o[0]] = (imm(o[1]) << 12) & 0xffffffff
        elif mn == "auipc" and len(o) == 2 and imm(o[1]) is not None:
            regs[o[0]] = (pc + (imm(o[1]) << 12)) & 0xffffffff
        elif mn == "addi" and len(o) == 3 and o[1] in regs and imm(o[2]) is not None:
            regs[o[0]] = (regs[o[1]] + imm(o[2])) & 0xffffffff
            if lo <= regs[o[0]] < hi:
                out.add(regs[o[0]])
        elif o and mn not in STORES and mn not in BR1 and mn not in BR2:
            regs.pop(o[0], None)
    return out


def rom_words(elf):
    """value -> [section@address] for every 32-bit word (any byte offset) of every section that
    lies in the ROM text range: function pointers and jump-table entries."""
    seg = subprocess.run([tool("objdump"), "-s", elf], capture_output=True, text=True, check=True).stdout
    sec, buf = None, []
    for line in seg.splitlines():
        if line.startswith("Contents of section"):
            sec = line.split()[-1].rstrip(":")
            continue
        p = line.split()
        if len(p) >= 2 and re.fullmatch(r"[0-9a-f]{8}", p[0]):
            buf.append((sec, int(p[0], 16), bytes.fromhex("".join(w for w in p[1:5] if re.fullmatch(r"[0-9a-f]+", w)))))
    bysec = collections.defaultdict(list)
    for s, base, b in buf:
        bysec[s].append((base, b))
    words = collections.defaultdict(list)
    for s, parts in bysec.items():
        parts.sort()
        run_base, run, chunks = None, b"", []
        for base, b in parts:
            if run_base is not None and base == run_base + len(run):
                run += b
            else:
                if run:
                    chunks.append((run_base, run))
                run_base, run = base, b
        if run:
            chunks.append((run_base, run))
        for base, b in chunks:
            for k in range(0, len(b) - 3):
                v = int.from_bytes(b[k:k + 4], "little")
                if 0x40000000 <= v < 0x40060000:
                    words[v].append(f"{s}@{hex(base + k)}")
    return words


def rom_reach(streams, starts, names, elf, idf, ev_by_func):
    binds, eco7 = ld_bindings(idf)
    fset = set(starts)
    func_of = lambda a: starts[bisect.bisect_right(starts, a) - 1] if a >= starts[0] else None
    roots = {}
    for n, (a, f) in binds.items():
        if a in fset:
            roots.setdefault(a, f"ld:{f}:{n}")
        elif 0x40000000 <= a < 0x40060000:
            fa = func_of(a)
            if fa is not None:
                roots.setdefault(fa, f"ld-interior:{f}:{n}")
    # data words (any byte offset) equal to a function start, anywhere in the ELF's sections
    words = {v: w for v, w in rom_words(elf).items() if v in fset}
    for v, w in words.items():
        roots.setdefault(v, f"dataword:{w[0]}")
    for a, n in names.items():
        if n == "injected":
            roots[a] = "injected (mutation control)"
    # edges: direct jal/j/branch targets and constants formed in code (may-sets of the engine are
    # not reused here: a separate pair scan over lui/auipc + addi/jalr within the function)
    edges = collections.defaultdict(set)
    for s in streams:
        fa = s["start"]
        regs = {}
        for pc, mn, o, _ in s["ins"]:
            tgt = None
            if mn in ("jal", "j") or mn in BR1 or mn in BR2:
                if o and re.fullmatch(r"[0-9a-f]+", o[-1]):
                    tgt = int(o[-1], 16)
            if tgt is not None:
                f2 = func_of(tgt)
                if f2 is not None and f2 != fa:
                    edges[fa].add(f2)
                if tgt in fset and tgt != fa:
                    edges[fa].add(tgt)
            if mn == "lui" and len(o) == 2 and imm(o[1]) is not None:
                regs[o[0]] = (imm(o[1]) << 12) & 0xffffffff
            elif mn == "auipc" and len(o) == 2 and imm(o[1]) is not None:
                regs[o[0]] = (pc + (imm(o[1]) << 12)) & 0xffffffff
            elif mn == "addi" and len(o) == 3 and o[1] in regs and imm(o[2]) is not None:
                v = (regs[o[1]] + imm(o[2])) & 0xffffffff
                regs[o[0]] = v
                if v in fset:
                    edges[fa].add(v)
            elif mn == "jalr" and len(o) >= 1:
                mm = MEM.match(o[-1])
                if mm and mm.group(2) in regs:
                    v = (regs[mm.group(2)] + imm(mm.group(1) or "0")) & 0xffffffff
                    f2 = func_of(v)
                    if f2 is not None:
                        edges[fa].add(f2)
            elif o and mn not in STORES and mn not in BR1 and mn not in BR2:
                regs.pop(o[0], None)
    reach = {}
    q = list(roots)
    for r in roots:
        reach[r] = roots[r]
    while q:
        a = q.pop()
        for b in edges.get(a, ()):
            if b not in reach:
                reach[b] = f"from:{names.get(a, hex(a))}"
                q.append(b)
    return reach, roots, binds, eco7


# ---------------------------------------------------------------- commands

def livein_summary(ev):
    """Pull the ENTRY-READ events out: function -> argument registers whose entry value it reads."""
    li = collections.defaultdict(set)
    keep = []
    for e in ev:
        if e["kind"] == "ENTRY-READ":
            li[e["func"]] |= set(e["regs"])
        else:
            keep.append(e)
    ev[:] = keep
    return {f: sorted(r) for f, r in sorted(li.items())}


def cmd_rom(elf, out):
    global TRACK_ENTRY
    idf = os.environ["IDF_PATH"]
    streams, starts, names = rom_streams(elf)
    words = rom_words(elf)
    wl = sorted(words)
    for s in streams:
        lo, hi = s["ins"][0][0], s["ins"][-1][0] + 4
        s["jt"] = set(wl[bisect.bisect_left(wl, lo):bisect.bisect_left(wl, hi)]) | code_consts(s["ins"], lo, hi)
    ev, stats = [], collections.Counter()
    TRACK_ENTRY = True
    for s in streams:
        fa = s["start"]
        r = run_stream(s["name"], s["ins"], {fa: s["name"]}, ev, "rom", lo12=False, jt=s["jt"])
        stats.update(r)
    TRACK_ENTRY = False
    livein = livein_summary(ev)
    ev_lo, stats_lo = [], collections.Counter()
    for s in streams:
        fa = s["start"]
        r = run_stream(s["name"], s["ins"], {fa: s["name"]}, ev_lo, "rom", lo12=True, jt=s["jt"])
        stats_lo.update(r)
    reach, roots, binds, eco7 = rom_reach(streams, starts, names, elf, idf, None)
    addr_of = {v: k for k, v in names.items()}
    key = lambda e: (e["kind"], e["pc"], json.dumps(e, sort_keys=True))
    base = {json.dumps(e, sort_keys=True) for e in ev}
    lo_only = [e for e in ev_lo if json.dumps(e, sort_keys=True) not in base]
    for e in ev + lo_only:
        fa = addr_of.get(e["func"])
        e["reachable"] = fa in reach
        e["reach_why"] = reach.get(fa, "")
    for e in lo_only:
        e["lo12_only"] = True
    res = dict(
        schema="bt-slots-rom/1", elf=os.path.basename(elf),
        elf_sha256=subprocess.run(["sha256sum", elf], capture_output=True, text=True).stdout.split()[0],
        stats=dict(stats), stats_lo12=dict(stats_lo), functions=len(streams), folded_near_table=FOLDED_NEAR[0],
        reachable_functions=len(reach), roots=len(roots),
        events=sorted(ev, key=key), lo12_only_events=sorted(lo_only, key=key),
        counts=dict(collections.Counter(e["kind"] for e in ev)),
        counts_lo12_only=dict(collections.Counter(e["kind"] for e in lo_only)),
        reach={names.get(a, hex(a)): w for a, w in sorted(reach.items())},
        livein=livein, func_addr={n: hex(a) for a, n in names.items()},
    )
    json.dump(res, open(out, "w"), indent=0, sort_keys=True)
    print(json.dumps(dict(elf=res["elf"], counts=res["counts"], lo12_only=res["counts_lo12_only"], stats=res["stats"],
                          reachable=len(reach), functions=len(streams))))


def cmd_flash(out, archives):
    global TRACK_ENTRY
    TRACK_ENTRY = True
    ev, stats = [], collections.Counter()
    ro = collections.defaultdict(dict)
    sizes = {}
    for ar in archives:
        txt = subprocess.run([tool("objdump"), "-dr", ar], capture_output=True, text=True, check=True).stdout
        an = os.path.basename(ar)
        jts = flash_jumptargets(ar)
        for s in parse_listing(txt, "flash"):
            if not s["section"].startswith((".text", ".iram", ".literal")) and "text" not in s["section"] and "iram" not in s["section"]:
                continue
            e0 = len(ev)
            r = run_stream(s["name"], s["ins"], s["entries"] or {0: s["section"]}, ev, "flash",
                           faddr=_flash_faddr(s), jt=jts.get((s["member"], s["section"]), set()))
            stats.update(r)
            for e in ev[e0:]:
                e["archive"], e["member"], e["section"] = an, s["member"], s["section"]
        # slot map from the r_*_funcs_ro tables: R_RISCV_32 relocations in their .rodata sections
        rel = subprocess.run([tool("readelf"), "-rW", ar], capture_output=True, text=True, check=True).stdout
        member, sec = None, None
        for line in rel.splitlines():
            m = re.match(r"^File: .*\((.*)\)$", line)
            if m:
                member = m.group(1)
                continue
            m = re.match(r"Relocation section '\.rela(\S+)'", line)
            if m:
                sec = m.group(1)
                continue
            mm = re.match(r"\.rodata\.(r_\w+_funcs_ro)$", sec or "")
            if not mm or mm.group(1) not in ROTAB:
                continue
            f = line.split()
            if len(f) >= 5 and re.fullmatch(r"[0-9a-f]{8}", f[0]) and f[2] == "R_RISCV_32":
                sym = f[4]
                add = 0
                if len(f) >= 7 and f[5] in ("+", "-"):
                    add = int(f[6], 16) * (1 if f[5] == "+" else -1)
                ro[f"{an}:{ROTAB[mm.group(1)]}"][int(f[0], 16)] = (sym, add, member)
        sy = subprocess.run([tool("readelf"), "-sW", ar], capture_output=True, text=True, check=True).stdout
        for line in sy.splitlines():
            f = line.split()
            if len(f) >= 8 and f[7] in ROTAB and f[6] != "UND":
                sizes[f"{an}:{ROTAB[f[7]]}"] = int(f[2], 0)
    key = lambda e: (e.get("archive", ""), e["kind"], e["func"], e["pc"])
    li = collections.defaultdict(set)
    keep = []
    for e in ev:
        if e["kind"] == "ENTRY-READ":
            li[f"{e['archive']}:{e['func']}"] |= set(e["regs"])
        else:
            keep.append(e)
    ev = keep
    res = dict(schema="bt-slots-flash/1", livein={f: sorted(r) for f, r in sorted(li.items())}, archives={os.path.basename(a): subprocess.run(["sha256sum", a], capture_output=True, text=True).stdout.split()[0] for a in archives},
               stats=dict(stats), events=sorted(ev, key=key),
               counts=dict(collections.Counter(e["kind"] for e in ev)),
               ro_tables={k: {str(o): dict(sym=s, addend=a, member=m) for o, (s, a, m) in sorted(v.items())} for k, v in ro.items()},
               ro_sizes=sizes)
    json.dump(res, open(out, "w"), indent=0, sort_keys=True)
    print(json.dumps(dict(counts=res["counts"], stats=res["stats"], ro={k: len(v) for k, v in ro.items()}, sizes=sizes)))


def flash_jumptargets(ar):
    """(member, text section) -> offsets named by R_RISCV_32 words in any non-text section
    (switch tables in .rodata.*): the possible targets of an indirect jump."""
    out = collections.defaultdict(set)
    secs, syms, member = {}, {}, None
    txt = subprocess.run([tool("readelf"), "-SsW", ar], capture_output=True, text=True, check=True).stdout
    for line in txt.splitlines():
        m = re.match(r"^File: .*\((.*)\)$", line)
        if m:
            member = m.group(1)
            continue
        m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)", line)
        if m:
            secs[(member, m.group(1))] = m.group(2)
            continue
        f = line.split()
        if len(f) >= 8 and f[0].rstrip(":").isdigit() and f[6].isdigit():
            syms[(member, f[7])] = (secs.get((member, f[6])), int(f[1], 16))
    rel = subprocess.run([tool("readelf"), "-rW", ar], capture_output=True, text=True, check=True).stdout
    sec = None
    for line in rel.splitlines():
        m = re.match(r"^File: .*\((.*)\)$", line)
        if m:
            member = m.group(1)
            continue
        m = re.match(r"Relocation section '\.rela(\S+)'", line)
        if m:
            sec = m.group(1)
            continue
        f = line.split()
        if sec and not sec.startswith(".text") and len(f) >= 5 and re.fullmatch(r"[0-9a-f]{8}", f[0]) and f[2] == "R_RISCV_32":
            add = int(f[6], 16) * (1 if f[5] == "+" else -1) if len(f) >= 7 and f[5] in "+-" else 0
            tsec, val = syms.get((member, f[4]), (None, None))
            if tsec is None and f[4].startswith("."):
                tsec, val = f[4], 0
            if tsec is not None:
                out[(member, tsec)].add(val + add)
    return out


def _flash_faddr(s):
    ents = sorted(s["entries"].items())
    if not ents:
        return lambda pc: s["section"]
    keys = [a for a, _ in ents]

    def f(pc):
        i = bisect.bisect_right(keys, pc) - 1
        return ents[i][1] if i >= 0 else ents[0][1]
    return f


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # siblings under python3 -I
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    c = sys.argv[1]
    if c == "rom":
        cmd_rom(sys.argv[2], sys.argv[3])
    elif c == "flash":
        cmd_flash(sys.argv[2], sys.argv[3:])
    elif c == "apply":
        import btslots_apply
        btslots_apply.main(sys.argv[2:])
    elif c == "selftest":
        import btslots_selftest
        btslots_selftest.main()
    else:
        sys.exit(__doc__)
