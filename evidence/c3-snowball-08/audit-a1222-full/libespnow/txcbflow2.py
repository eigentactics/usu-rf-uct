#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Interprocedural reader census of pp TX-callback slot 7 (pTxRx + 888, mt_send_cb): follows the values
txcbflow.py reported as escape rows (espnow-res, 2026-12-22; PROOF-mt_send_cb-0x24.md).

txcbflow.py (review 72's condition) is intraprocedural: each pTxRx-object pointer that leaves a function
(stored, passed, spilled) is an "escape row" to class by hand. This tool follows those values over the
flash listings plus one C3 ROM revision, and prints what it cannot follow.

Abstract values
- P(c, m): TxRxCxt + c + m*k for some integer k (a congruence; m = 0 means exactly +c). `pTxRx` holds
  &TxRxCxt (wdev_data_init), so a word-0 load of pTxRx gives P(0, 0). Adding an integer known to be a
  multiple of n gives P(c, gcd(m, n)); adding anything else gives P(c, 1), i.e. any offset.
- C(site): a word loaded where the address set of the load contains TxRxCxt + 888 (an aligned `lw`).
- integers: K(c) constants and I(n) multiples of n (from li, slli, mul by a constant), only to keep
  array strides (e.g. the 48-byte TX queues at +32) as congruences.
- the frame: sp-relative slots of each function (strong update on exact slots); a frame address passed
  to a call or stored while a slot holds a tracked value is a row (`frame-esc`).
- sets of more than 6 P atoms are merged into one congruence (gcd of strides and differences), which is
  also what makes loops converge; nothing else widens.

Memory and calls
- in-object cells: a tracked value (P or C) stored at TxRxCxt + (c, m) is recorded in that cell; every
  load whose address set meets the cell's also yields the stored values. Global fixpoint.
- a direct call (flash R_RISCV_CALL/JAL relocation, ROM jal to a ROM function start) passes the tracked
  a0..a7 values into the callee's entry state; the callee's a0/a1 return summary flows back. Flash names
  bound to ROM by --rom-ld scripts are analysed on both bodies. Tail calls likewise.

Rows printed (what is not followed): `load888` (a load whose address set contains +888), `jalr`/`jr`
through a C value (an invoker), `esc-store` (a tracked value stored through a base that is not the object
or the frame, or stored as bytes), `esc-ext` (tracked value in a0..a7 of a call to a name with no body
here), `esc-ind` (tracked value in a0..a7 of an indirect call), `frame-esc`, `ret-ent` (returns a tracked
value but is entered from code not followed: ROM body, address taken, or no direct caller), `entry`
(entered with a tracked argument; informational).

    python3 -B txcbflow2.py --flash lst/libpp.s ... [--rom lst/rom_rev3.s --rom-ld esp32c3.rom.ld ...]
    python3 -B txcbflow2.py --self-test

Addresses, names and offsets only; no instruction text is printed.

Options added by espnow-ranges (2026-12-22; PROOF-mt_send_cb-0x24.md, "Integer ranges ..."). All are opt-in;
without them the output is the 12-22 espnow-res output (same rows; rows of one address are now sorted).
- --ranges: P atoms also carry offset bounds [lo, hi]. The bounds come from class Ranges, a per-function
  interval analysis of the integer registers (masks, shifts, byte loads, compare-and-branch refinement on each
  edge, loop counters with delayed widening, frame slots) whose a0..a7 at entry are joined over the known call
  sites up to --range-depth callers up; open functions (rangeopen.py --open-names/--open-rom, address-taken
  names, no known call site) get "any". A load is a slot reader only if 888 is in both the congruence and the
  bounds. Rows are emitted from the fixpoint states only. Two liveness fixes apply under --ranges: an indirect
  call's target register is a use, and an indirect tail call passes the caller's returned a1 on.
- --wdev-slots: the pp_wdev_funcs table (filled only by flash wdev_funcs_init) is tracked through every
  function; a jalr/jr whose target is a slot value on every path calls exactly the functions stored in that
  slot, provided the census finds no other use of the table pointer or of that slot's values (a value in an
  argument register at a call counts only if the call's targets read the register). The census starts
  optimistic and alternates with liveness until the set of bad slots is stable.
- --rom-reach LD...: only ROM bodies reachable from the linker-script names, the ROM-image words and formed
  addresses (rangeopen.py) and literal ROM addresses in ESP-IDF sources are analysed (rom_reach()).
- --wifi-log-fixed: wifi_log reads a0..a3 only (livein.py's rule: its variadic registers are only formatted).
- --global-ranges FILE: ROM data words proved to lie in [lo, hi] (each needs its own writer proof).

Review-85 fixes (espnow-ranges2, 2026-12-22):
- CFG: an indirect jr that is not a return (is_ijr) used to have no successor, which dropped jump-table case
  blocks. Now (World._cfg; every analysis uses it): a ROM jr whose table romjr's positive-evidence rule reads
  (--rom-elf) gets the table's targets; a jr whose target is a pp_wdev_funcs (--wdev-slots) or g_osi_funcs_p slot
  value on every path is a tail call to a function start (no intra-function successor; the run refuses if such a
  slot's contents are not only wdev_funcs_init's function values); every other indirect jr gets every instruction
  of its function as successor (globflow's ROM jr rule), and keeps its tail-call reading.
- Review 93: a computed target set is accepted only if every even address in its interval is an instruction start,
  or at the two pinned ROM memset sites (COMPUTED_PINS, hand-checked stride); --flash-labels refuses a label that is
  not an instruction start; per-edge slot sets are reset each census pass.
- R4: a NULL-only slot site calls nothing only if the call is behind a NULL test of the same value on every path
  (checked; else unresolved).
- divu by an interval containing 0 gives any (RISC-V: 0xffffffff); canon() guards I(0).
- --global-ranges lines carry a width; only loads of that width are bounded; the run refuses to compute rows
  unless every bound is shown (initial value cleared at reset in each --rom-elf-clear ELF, every exact-address
  store within).
- --rom-reach follows fall-through into the next function and prints the cross-function transfers.
- with --wdev-slots the header reports R5's premises as checks: reads of caller-saved registers after a call
  (ipa-ra) and pointer-word accesses through a formed base; --elf-text adds the R2a/R2b linked-ELF cross-check.
"""
import argparse
import math
import re
import sys
from collections import defaultdict

PTXRX_ROM = 0x3fcdf968
SLOT = 888
CAP = 6
import os
DEBUG = os.environ.get('TXCB_DEBUG')
ANY = set()
FN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:')
MEMBER = re.compile(r'^(\S+\.o):\s+file format')
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
REL = re.compile(r'^\s*([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)')
MEM = re.compile(r'(-?(?:0x)?[0-9a-f]+)\((\w+)\)')
W = {'sw', 'sh', 'sb', 'c.sw', 'c.swsp'}
WORDLOAD = {'lw', 'c.lw', 'c.lwsp'}
LOADS = WORDLOAD | {'lh', 'lhu', 'lb', 'lbu'}
BR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz',
      'bgt', 'ble', 'bgtu', 'bleu', 'c.beqz', 'c.bnez'}
NOWRITE = W | BR | {'j', 'jr', 'ret', 'fence', 'fence.i', 'ecall', 'ebreak', 'mret', 'wfi', 'nop', 'c.nop',
                    'unimp', 'c.j', 'c.jr'}
CALLER = ['ra', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 't0', 't1', 't2', 't3', 't4', 't5', 't6']
ARGS = CALLER[1:9]
TRK = ('P', 'C', 'G')


def ops(o):
    return [x.strip() for x in o.split(',')] if o else []


def target(o):
    m = re.search(r'\b([0-9a-f]+)\s*<', o) or re.search(r'\b([0-9a-f]{8})\b', o)
    return int(m[1], 16) if m else None


LIM = 1088          # offset bounds outside [-LIM, LIM] are dropped (TxRxCxt is 960 bytes); also what bounds growth
RANGES = False      # set by --ranges: bounds are kept when exact atoms merge, and rows come from the fixpoint only


def P(c, m, lo=None, hi=None):
    """('P', c, m, lo, hi): TxRxCxt + x with x = c (mod m) (m = 0: x = c) and, under --ranges, lo <= x <= hi.
    Bounds are None when unknown; without --ranges they are always None for m > 0 (txcbflow2 as before)."""
    m = abs(m)
    if not m:
        return ('P', c, 0, c, c)
    if lo is not None and hi is not None:
        lo2, hi2 = lo + ((c - lo) % m), hi - ((hi - c) % m)
        if lo2 > hi2:                            # no value: keep the congruence only (sound)
            return ('P', c % m, m, None, None)
        if lo2 == hi2:
            return ('P', lo2, 0, lo2, lo2)
        if lo2 >= -LIM and hi2 <= LIM:
            return ('P', c % m, m, lo2, hi2)
    return ('P', c % m, m, None, None)


def Pshift(v, d):
    return P(v[1] + d, v[2], None if v[3] is None else v[3] + d, None if v[4] is None else v[4] + d)


def meets(c1, m1, c2, m2):
    g = math.gcd(m1, m2)
    return (c1 - c2) % g == 0 if g else c1 == c2


def ameets(a, b):
    """may two P atoms share an offset (congruence compatible and bounds overlapping; an over-approximation)"""
    if not meets(a[1], a[2], b[1], b[2]):
        return False
    if a[3] is not None and b[4] is not None and a[3] > b[4]:
        return False
    if b[3] is not None and a[4] is not None and b[3] > a[4]:
        return False
    return True


def hits(a, off):
    return ameets(a, P(off, 0))


def hull(atoms):
    if any(v[3] is None for v in atoms):
        return None, None
    return min(v[3] for v in atoms), max(v[4] for v in atoms)


def canon(vs):
    ps = [v for v in vs if v[0] == 'P']
    rest = {v for v in vs if v[0] != 'P'}
    groups = defaultdict(list)
    for v in ps:
        if v[2]:
            groups[(v[1], v[2])].append(v)
    cong = [P(c, m, *hull(g)) for (c, m), g in groups.items()]
    exact = [v for v in ps if not v[2]]
    exact = [v for v in exact if not any(w[2] and ameets(v, w) for w in cong)]
    ps = set(cong) | set(exact)
    if len(ps) > CAP:
        ps = sorted(ps)
        g = 0
        for v in ps:
            g = math.gcd(g, v[2])
            g = math.gcd(g, abs(v[1] - ps[0][1]))
        ps = {P(ps[0][1], g, *(hull(ps) if RANGES else (None, None)))}
    ks = [v for v in rest if v[0] == 'K']
    if len(ks) > CAP:
        g = 0
        for v in ks:
            g = math.gcd(g, abs(v[1]))
        rest = {v for v in rest if v[0] != 'K'} | ({('I', g)} if g else {('K', 0)})
    is_ = [v for v in rest if v[0] == 'I']
    if len(is_) > 1:
        g = 0
        for v in is_:
            g = math.gcd(g, v[1])
        rest = {v for v in rest if v[0] != 'I'} | {('I', g)}
    is_ = [v for v in rest if v[0] == 'I']
    if is_:                                      # I(m) covers every K(c) with m | c (no merge/re-add cycle)
        m = is_[0][1]
        # I(0) is the constant 0 (review 85: guard the modulus)
        rest = {v for v in rest if not (v[0] == 'K' and (v[1] % m == 0 if m else v[1] == 0))}
    ss = [v for v in rest if v[0] == 'S']
    if len(ss) > CAP or ('S', None) in rest:
        rest = {v for v in rest if v[0] != 'S'} | {('S', None)}
    gs = [v for v in rest if v[0] == 'G']
    if len(gs) > CAP:                            # addresses inside pTxRx's own word only matter at +0
        rest = {v for v in rest if v[0] != 'G'} | ({('G', 0)} if ('G', 0) in rest else set()) | {('G', None)}
    return frozenset(ps) | frozenset(rest)


class Fn:
    def __init__(self, unit, member, name, addr):
        self.unit, self.member, self.name, self.addr = unit, member, name, addr
        self.section = None
        self.ins = []
        self.key = (unit, member, name, addr)


SECTION = re.compile(r'^Disassembly of section (\S+):')


def parse(path, unit):
    fns, cur, member, last, section = [], None, None, None, None
    for line in open(path, errors='replace'):
        m = MEMBER.match(line)
        if m:
            member = m[1]
            continue
        m = SECTION.match(line)
        if m:
            section = m[1]
            continue
        m = FN.match(line)
        if m:
            if m[2].startswith('.L') and cur is not None:
                continue
            cur = Fn(unit, member, m[2], int(m[1], 16))
            cur.section = section
            fns.append(cur)
            last = None
            continue
        m = REL.match(line)
        if m and cur is not None and last is not None:
            sym, add = m[3], 0
            if '+' in sym:
                sym, a = sym.split('+', 1)
                add = int(a, 16)
            a, mn, o, rel, ct = cur.ins[last]
            if m[2] in ('R_RISCV_HI20', 'R_RISCV_LO12_I', 'R_RISCV_LO12_S'):
                rel = ('HI' if 'HI20' in m[2] else 'LO', sym, add)
            elif m[2] in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL') and not sym.startswith('.L'):
                ct = sym                     # a relocation against a local label is an intra-function jump
            cur.ins[last] = (a, mn, o, rel, ct)
            continue
        m = INS.match(line)
        if m and cur is not None:
            o = m[3].split('#')[0].strip()
            ct = None
            if unit != 'flash' and m[2] in ('jal', 'c.jal', 'j', 'c.j'):
                mm = re.search(r'<([^>+]+)>', m[3])
                t = target(m[3])
                if mm and not mm[1].startswith('.L') and t is not None and t != cur.addr:
                    ct = '@%x' % t
            cur.ins.append((int(m[1], 16), m[2], o, None, ct))
            last = len(cur.ins) - 1
    for f in fns:
        for i, (a, mn, o, rel, ct) in enumerate(f.ins):
            if mn == 'auipc' and ct and i + 1 < len(f.ins):
                b, mn2, o2, rel2, ct2 = f.ins[i + 1]
                if mn2 in ('jalr', 'jr', 'c.jalr', 'c.jr'):
                    f.ins[i + 1] = (b, mn2, o2, rel2, ct)
                f.ins[i] = (a, mn, o, rel, None)
    return fns


# ---- indirect jr: jump table, slot tail call, or unknown (review 85) -------------------------------------------
# A ROM `jr` is a local jump table only on romjr.py's positive evidence (libnet80211/globals/romjr.py, the approved
# rule): R <- lw R,K(B) <- add B,X,Y with X or Y a constant C and the word at C+K inside the function; the targets
# are the consecutive in-function words from C+K (at most 512).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'libnet80211', 'globals'))
import romjr  # noqa: E402
RomImage = romjr.RomImage


def romjr_classify(insns, lo, hi, read_word):
    """insns: [(addr, mnemonic, operands)] up to and including the jr. ('table', [targets]) or ('unknown', None)."""
    c, tg = romjr.classify(insns, lo, hi, read_word)
    return ('table', tg) if c == 'table' and tg else ('unknown', None)


# Review 93: an interval has no stride, and a jr/jalr target can be any even address (RV32IMC). A computed target
# set is accepted only if every even address in the interval is an instruction start, or for the two ROM memset
# sites pinned below, whose stride review 93 checked by hand (both ROM images; same offsets): `jr 10(a3)` reaches
# +0x3a + 4k (the 15 byte stores and the ret), `jalr -88(a3)` reaches +0x3a + 4k (the 15 byte stores). For a pinned
# site the interval Ranges computes must equal the hand-checked one, and every stride point must be an instruction
# start.
COMPUTED_PINS = {('memset', 0x36): (4, 0x3a, 0x76), ('memset', 0x96): (4, 0x3a, 0x72)}


def computed_targets(f, off, u, idx):
    """instruction indices a computed jump at function offset off with target interval u may reach, or None"""
    lo = u[0] & ~1
    if all(a in idx for a in range(lo, u[1] + 1, 2)):
        return [idx[a] for a in range(lo, u[1] + 1, 2)]
    pin = COMPUTED_PINS.get((f.name, off))
    if f.unit != 'flash' and pin and (u[0] - f.addr, u[1] - f.addr) == pin[1:] and \
            all(a in idx for a in range(u[0], u[1] + 1, pin[0])):
        return [idx[a] for a in range(u[0], u[1] + 1, pin[0])]
    return None


def is_ijr(mn, p, ct):
    """an indirect jump that is not a return and has no relocation/known target"""
    if ct:
        return False
    if mn in ('jr', 'c.jr'):
        return bool(p) and p[0] != 'ra'
    return mn == 'jalr' and p[:1] in (['zero'], ['x0'])


def fmt(vs):
    out = []
    for v in sorted(vs, key=str):
        if v[0] == 'P':
            b = '' if v[2] == 0 or v[3] is None else '[%d..%d]' % (v[3], v[4])
            out.append(('P+%d' % v[1] if not v[2] else 'P+%d+%dk' % (v[1], v[2]) if v[2] > 1 else 'P+any') + b)
        elif v[0] == 'C':
            out.append('C@%x' % v[1])
        elif v[0] == 'G':
            out.append('&pTxRx+%s' % ('?' if v[1] is None else v[1]))
    return '{%s}' % ','.join(out)


# ---- integer intervals (--ranges) ---------------------------------------------------------------------------
# A register's interval [lo, hi] stands for the 32-bit values {x mod 2^32 : lo <= x <= hi}; None is "any".
# Canonical form: the signed window if it fits, else the unsigned window, else None. Add, sub and mul by a
# constant are exact mod 2^32; shifts right, masks and compares are applied in the unsigned or signed view.
M32, H31 = 1 << 32, 1 << 31


def inorm(lo, hi):
    if lo is None or hi is None or hi - lo >= M32 - 1:
        return None
    if lo > hi:
        return None
    k = (lo + H31) // M32
    l, h = lo - k * M32, hi - k * M32
    if h < H31:
        return (l, h)
    k = lo // M32
    l, h = lo - k * M32, hi - k * M32
    return (l, h) if h < M32 else None


def uview(v):
    if v is None:
        return (0, M32 - 1)
    k = v[0] // M32
    l, h = v[0] - k * M32, v[1] - k * M32
    return (l, h) if h < M32 else (0, M32 - 1)


def sview(v):
    if v is None:
        return (-H31, H31 - 1)
    k = (v[0] + H31) // M32
    l, h = v[0] - k * M32, v[1] - k * M32
    return (l, h) if h < H31 else (-H31, H31 - 1)


def ijoin(a, b):
    if a is None or b is None:
        return None
    return inorm(min(a[0], b[0]), max(a[1], b[1]))


def imm_of(x):
    try:
        return int(x, 0)
    except ValueError:
        return None


BR2 = {'beq': 'eq', 'bne': 'ne', 'blt': 'lt', 'bge': 'ge', 'bltu': 'ltu', 'bgeu': 'geu'}
BRSWAP = {'bgt': 'lt', 'ble': 'ge', 'bgtu': 'ltu', 'bleu': 'geu'}          # bgt a,b = blt b,a
BRZ = {'beqz': ('eq', 0), 'bnez': ('ne', 0), 'c.beqz': ('eq', 0), 'c.bnez': ('ne', 0),
       'blez': ('ge', 1), 'bgez': ('ge', 0), 'bltz': ('lt', 0), 'bgtz': ('lt', 1)}  # 1: zero is the left operand
NEG = {'eq': 'ne', 'ne': 'eq', 'lt': 'ge', 'ge': 'lt', 'ltu': 'geu', 'geu': 'ltu'}
LOADW = {'lbu': 1, 'lb': 1, 'lhu': 2, 'lh': 2, 'lw': 4, 'c.lw': 4, 'c.lwsp': 4}
TYPE = {'lbu': (0, 255), 'lhu': (0, 65535), 'lb': (-128, 127), 'lh': (-32768, 32767)}
IREGS = set(CALLER) | {'s%d' % k for k in range(12)} | {'gp', 'tp'}


class Ranges:
    """Per-instruction integer intervals of the registers of one function, on demand.

    ctx mode (what the rows use): a0..a7 at entry are the join, over every known call site (direct call, tail
    call, flash name bound to a ROM body), of the caller's ctx state at that site; the caller is analysed the
    same way, up to `depth` callers up. A function is open (entry = any) if it may be entered any other way:
    its name is address-taken in the listings (code relocation) or in --open-names (data relocations, other
    archives' undefined symbols, ESP-IDF source and build-file tokens), a ROM body whose address is in
    --open-rom (a word in the ROM image, or formed by lui/addi or auipc/addi in ROM code), or it has no known
    call site. A cycle or the depth cap also gives any.
    free mode: entry = any; used only for return summaries (a0 after a direct call), so that a callee's
    summary never waits on its own callers.
    Inside a function: registers, plus the frame's word slots (strong update at exact sp offsets; every slot
    is dropped at a call or a store through another base if the function ever forms an sp-derived address).
    Branches refine both operands on each edge (signed or unsigned view; beq/bne against a constant).
    Joins are hulls; after WIDEN growths at one instruction a growing register becomes any."""
    WIDEN = 48

    def __init__(self, world, open_names, open_rom, depth=10):
        self.w = world
        self.depth = depth
        self.memo = {}
        self.free = {}
        self.retm = {}
        self.stack = set()
        self.sites = defaultdict(list)
        self.stats = defaultdict(int)
        self.open_names, self.open_rom = open_names, open_rom
        self.globals = {}        # absolute address -> (lo, hi): --global-ranges (each needs its own writer proof)
        self.open = set()
        self.slot_closed = set()
        self.intra = None        # _jrclass's iteration: the jalr indices taken as intra-function calls

    def prepare(self):
        """call sites and open functions (after the pp_wdev_funcs census, if any)"""
        world = self.w
        skipped = defaultdict(list)
        for f in world.fns:
            bound = f.unit == 'flash' and f.name in world.rombound
            for i, (a, mn, o, rel, ct) in enumerate(f.ins):
                if ct:
                    for g in world.resolve(f, ct):
                        # a flash body whose name the linker binds to ROM does not run (the ROM-bound class),
                        # so its call sites are kept apart
                        (skipped if bound else self.sites)[g.key].append((f, i, None))
        # pp_wdev_funcs: every site that may load a slot (exact or not) is a call site of each function stored
        # in that slot; a name whose only address references are wdev_funcs_init's slot stores, all into good
        # slots, is then not open on account of its address being taken
        stored = defaultdict(set)
        if world.use_wdev:
            init = [g for g in world.fns if g.unit == 'flash' and g.name == 'wdev_funcs_init']
            for k, names in world.wdev_map().items():
                for n in names - {'0', '?'}:
                    stored[n].add(k)
            for f in world.fns:
                if f.unit == 'flash' and f.name in world.rombound:
                    continue
                for i, (ks, exact, guarded) in world.wdev_sites(f).items():
                    for k in ks:
                        for n in sorted(world.wdev_map().get(k, set()) - {'0', '?'}):
                            for g in world.resolve(init[0], n):
                                self.sites[g.key].append((f, i, world._wpreds.get((f.key, i), {}).get(k)))
            for n, ks in stored.items():
                if world.addr_refs.get(n, set()) <= {'wdev_funcs_init'} and \
                        all(world.wdev_names(k) is not None for k in ks):
                    self.slot_closed.add(n)
        self.dead = set()
        for f in world.fns:
            taken = f.name in world.addr_taken and f.name not in self.slot_closed
            outside = taken or f.name in self.open_names or (f.unit != 'flash' and f.addr in self.open_rom)
            if not outside and not self.sites[f.key] and skipped[f.key]:
                # only non-running bodies call it: it never runs, so any entry state is sound; take theirs
                self.dead.add(f.key)
                self.sites[f.key] = list(skipped[f.key])
            if outside or not self.sites[f.key]:
                self.open.add(f.key)

    def get(self, f, i, r):
        if r in ('zero', 'x0'):
            return (0, 0)
        IN = self.ctx(f, 0)
        if IN is None or IN[i] is None:
            return None
        return IN[i].get(r)

    def ctx(self, f, d):
        if f.key in self.memo:
            return self.memo[f.key]
        if f.key in self.stack or d > self.depth:
            self.stats['cut'] += 1
            return None
        self.stack.add(f.key)
        entry = {}
        if f.key not in self.open:
            first = True
            for g, i, pr in self.sites[f.key]:
                IN = self.ctx(g, d + 1)
                st = IN[i] if IN is not None else {}
                if IN is not None and st is None:
                    continue                  # call site unreachable in the caller
                if IN is not None and pr:
                    st = self.edge_state(g, IN, pr, i)   # only the edges on which the target is this slot
                    if st is None:
                        continue
                if first:
                    entry = {r: st[r] for r in ARGS if st.get(r) is not None}
                    first = False
                else:
                    entry = {r: ijoin(v, st.get(r)) for r, v in entry.items()}
                    entry = {r: v for r, v in entry.items() if v is not None}
                if not entry:
                    break
        self.stack.discard(f.key)
        IN = self.run(f, entry)
        if d == 0 or f.key not in self.memo:
            self.memo[f.key] = IN
        return IN

    def edge_state(self, g, IN, preds, i):
        """join of the states on the edges preds -> i of g (None if none is reachable)"""
        succ = self.w._cfg(g)
        idx = {a: k for k, (a, mn, o, r, c) in enumerate(g.ins)}
        esc = any(mn not in W and not (mn in LOADS) and 'sp' in ops(o)[1:] and ops(o)[:1] != ['sp']
                  for a, mn, o, rel, ct in g.ins)
        out = None
        for j in preds:
            if IN[j] is None:
                continue
            for s_, st in self.transfer(g, j, IN[j], esc, idx, succ):
                if s_ != i:
                    continue
                if out is None:
                    out = {r: v for r, v in st.items() if not isinstance(r, tuple)}
                else:
                    out = {r: ijoin(v, st.get(r)) for r, v in out.items()}
                    out = {r: v for r, v in out.items() if v is not None}
        return out

    def ret(self, g):
        if g.key in self.retm:
            return self.retm[g.key]
        if ('free', g.key) in self.stack:
            return None
        self.stack.add(('free', g.key))
        IN = self.run(g, {})
        self.stack.discard(('free', g.key))
        out, seen = None, False
        for i, (a, mn, o, rel, ct) in enumerate(g.ins):
            if IN[i] is None:
                continue
            p = ops(o)
            if mn == 'ret' or (mn in ('jr', 'c.jr') and p[:1] == ['ra']):
                v = IN[i].get('a0')
            elif (mn in ('jr', 'c.jr') and p[:1] != ['ra']) or (mn in ('j', 'c.j') and ct) or mn == 'mret':
                if not ct and self.w.jr_kind(g, i) in ('table', 'computed'):
                    continue                     # a jump table, not an exit
                tg = self.w.resolve(g, ct) if ct else []
                v = None
                if tg:
                    v = self.ret(tg[0])
                    for h in tg[1:]:
                        v = ijoin(v, self.ret(h))
            else:
                continue
            out = v if not seen else ijoin(out, v)
            seen = True
        self.retm[g.key] = out if seen else None
        return self.retm[g.key]

    def run(self, f, entry, succ=None):
        ins = f.ins
        n = len(ins)
        if not n:
            return []
        self.stats['runs'] += 1
        succ = succ if succ is not None else self.w._cfg(f)
        idx = {a: i for i, (a, mn, o, r, c) in enumerate(ins)}
        esc = any(mn not in W and not (mn in LOADS) and 'sp' in ops(o)[1:] and ops(o)[:1] != ['sp']
                  for a, mn, o, rel, ct in ins)
        IN = [None] * n
        IN[0] = dict(entry)
        cnt = [0] * n
        work = [0]
        while work:
            i = work.pop()
            for s_, st in self.transfer(f, i, IN[i], esc, idx, succ):
                old = IN[s_]
                if old is None:
                    IN[s_] = st
                    work.append(s_)
                    continue
                new = {}
                for r, v in old.items():
                    if isinstance(r, tuple):
                        if st.get(r) == v:
                            new[r] = v          # an idiom tag survives a join only if both sides carry it
                        continue
                    j = ijoin(v, st.get(r))
                    if j is None:
                        continue
                    if j != v and cnt[s_] >= self.WIDEN:
                        continue
                    new[r] = j
                if new != old:
                    IN[s_] = new
                    cnt[s_] += 1
                    work.append(s_)
        return IN

    def transfer(self, f, i, st, esc, idx, succ):
        a, mn, o, rel, ct = f.ins[i]
        p = ops(o)
        st = dict(st)

        def g(r):
            if r in ('zero', 'x0'):
                return (0, 0)
            return st.get(r)

        def put(r, v):
            if r in ('zero', 'x0'):
                return
            # a write to r ends every tag of r and every tag that names r as its source
            for k in [k for k in st if isinstance(k, tuple) and (k[1] == r or st[k][1] == r)]:
                del st[k]
            if v is None:
                st.pop(r, None)
            else:
                st[r] = v

        def kill_slots():
            for k in [k for k in st if isinstance(k, int)]:
                del st[k]

        # branches: refine per edge
        if mn in BR or mn in BRSWAP:
            t = target(o)
            ti = idx.get(t)
            if mn in BRZ:
                op, zl = BRZ[mn]
                x, y = ('zero', p[0]) if zl else (p[0], 'zero')
            elif mn in BRSWAP:
                op, x, y = BRSWAP[mn], p[1], p[0]
            else:
                op, x, y = BR2.get(mn), p[0], p[1]
            out = []
            for s_ in succ[i]:
                if ti is not None and s_ == ti and s_ != i + 1:
                    r = self.refine(st, op, x, y)
                elif s_ == i + 1 and s_ != ti:
                    r = self.refine(st, NEG[op], x, y)
                else:
                    r = dict(st)
                if r is not None:
                    out.append((s_, r))
            return out
        if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not (mn == 'jalr' and p[:1] in (['zero'], ['x0'])) and \
                not ct and (i in self.intra if self.intra is not None else
                            (f.unit != 'flash' and self.w.is_intra_call(f, i))):
            return [(s_, st) for s_ in succ[i]]     # an intra-function call: registers survive (its stores return)
        if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
            tg = self.w.resolve(f, ct) if ct else None
            rv = None
            if tg:
                rv = self.ret(tg[0])
                for h in tg[1:]:
                    rv = ijoin(rv, self.ret(h))
            for r in CALLER:
                put(r, None)
            if esc:
                kill_slots()
            put('a0', rv)
            return [(s_, st) for s_ in succ[i]]
        if mn in W:
            m = MEM.fullmatch(p[1]) if len(p) == 2 else None
            if m and m[2] == 'sp':
                off = int(m[1], 0)
                if mn in ('sw', 'c.sw', 'c.swsp') and off % 4 == 0:
                    put(off, g(p[0]))
                else:
                    st.pop(off - off % 4, None)
            elif esc:
                kill_slots()
            return [(s_, st) for s_ in succ[i]]
        if mn in NOWRITE or not p or p[0] not in IREGS and p[0] != 'sp':
            return [(s_, st) for s_ in succ[i]]
        rd = p[0]
        v = None
        if rd == 'sp':
            if mn in ('addi', 'c.addi', 'addi16sp', 'c.addi16sp') and len(p) == 3 and p[1] == 'sp':
                k = int(p[2], 0)
                sl = {kk - k: vv for kk, vv in st.items() if isinstance(kk, int)}
                kill_slots()
                st.update(sl)
            else:
                kill_slots()
            return [(s_, st) for s_ in succ[i]]
        if mn in ('li', 'c.li') and len(p) == 2:
            c = imm_of(p[1])
            v = inorm(c, c) if c is not None else None
        elif mn in ('lui', 'c.lui') and len(p) == 2:
            c = imm_of(p[1])
            v = None if (rel or c is None) else inorm((c << 12) & 0xffffffff, (c << 12) & 0xffffffff)
        elif mn == 'auipc' and len(p) == 2 and f.unit != 'flash':
            c = imm_of(p[1])                     # ROM code is not relocated: the value is exact
            v = None if c is None else inorm((a + (c << 12)) & 0xffffffff, (a + (c << 12)) & 0xffffffff)
        elif mn in ('addi', 'c.addi', 'c.addi4spn') and len(p) == 3:
            x, c = g(p[1]), imm_of(p[2])
            v = None if (x is None or c is None or rel or p[1] == 'sp') else inorm(x[0] + c, x[1] + c)
        elif mn in ('mv', 'c.mv') and len(p) == 2:
            v = None if p[1] == 'sp' else g(p[1])
        elif mn in ('add', 'c.add') and len(p) in (2, 3):
            x, y = (g(p[1]), g(p[2])) if len(p) == 3 else (g(p[0]), g(p[1]))
            v = None if x is None or y is None else inorm(x[0] + y[0], x[1] + y[1])
        elif mn == 'sub' and len(p) == 3:
            x, y = g(p[1]), g(p[2])
            v = None if x is None or y is None else inorm(x[0] - y[1], x[1] - y[0])
        elif mn == 'neg' and len(p) == 2:
            x = g(p[1])
            v = None if x is None else inorm(-x[1], -x[0])
        elif mn == 'not' and len(p) == 2:
            x = g(p[1])
            v = None if x is None else inorm(-1 - x[1], -1 - x[0])
        elif mn == 'mul' and len(p) == 3:
            x, y = g(p[1]), g(p[2])
            if x is not None and y is not None:
                pr = [x[0] * y[0], x[0] * y[1], x[1] * y[0], x[1] * y[1]]
                v = inorm(min(pr), max(pr))
        elif mn in ('slli', 'c.slli', 'sll') and len(p) == 3:
            x = g(p[1])
            if mn == 'sll':
                sh = uview(g(p[2]))
                sh = sh if sh[1] < 32 else None
            else:
                sh = (int(p[2], 0), int(p[2], 0))
            if x is not None and sh is not None:
                if sh[0] == sh[1]:
                    v = inorm(x[0] << sh[0], x[1] << sh[0])
                else:
                    u = uview(x)
                    v = inorm(u[0] << sh[0], u[1] << sh[1])
        elif mn in ('srli', 'srl', 'c.srli') and len(p) == 3:
            u = uview(g(p[1]))
            sh = (int(p[2], 0),) * 2 if mn != 'srl' else uview(g(p[2]))
            if sh[1] < 32:
                v = inorm(u[0] >> sh[1], u[1] >> sh[0])
            else:
                v = inorm(0, u[1])
        elif mn in ('srai', 'sra', 'c.srai') and len(p) == 3:
            sv = sview(g(p[1]))
            sh = (int(p[2], 0),) * 2 if mn != 'sra' else uview(g(p[2]))
            if sh[1] < 32:
                c = [sv[0] >> sh[0], sv[0] >> sh[1], sv[1] >> sh[0], sv[1] >> sh[1]]
                v = inorm(min(c), max(c))
        elif mn in ('andi', 'c.andi') and len(p) == 3:
            u, c = uview(g(p[1])), imm_of(p[2])
            if c is not None and c >= 0:
                v = inorm(0, min(u[1], c))
            elif c is not None:
                v = inorm(0, u[1]) if u[1] < M32 - 1 else None
        elif mn in ('and', 'c.and') and len(p) in (2, 3):
            x, y = (g(p[1]), g(p[2])) if len(p) == 3 else (g(p[0]), g(p[1]))
            h = min(uview(x)[1], uview(y)[1])
            v = inorm(0, h) if h < M32 - 1 else None
        elif mn in ('or', 'xor', 'ori', 'xori', 'c.or', 'c.xor') and len(p) in (2, 3):
            if mn in ('ori', 'xori'):
                c = imm_of(p[2])
                ys = (c, c) if c is not None and c >= 0 else None
                x = g(p[1])
            else:
                x, ys = (g(p[1]), g(p[2])) if len(p) == 3 else (g(p[0]), g(p[1]))
            if x is not None and ys is not None:
                h = max(uview(x)[1], uview(ys)[1])
                v = inorm(0, (1 << h.bit_length()) - 1) if h < M32 - 1 else None
        elif mn == 'zext.b' and len(p) == 2:
            u = uview(g(p[1]))
            v = inorm(*u) if u[1] <= 255 else inorm(0, 255)
        elif mn == 'zext.h' and len(p) == 2:
            v = inorm(0, min(65535, uview(g(p[1]))[1]))
        elif mn in ('sext.b', 'sext.h') and len(p) == 2:
            v = (-128, 127) if mn == 'sext.b' else (-32768, 32767)
        elif mn in ('slt', 'sltu', 'slti', 'sltiu', 'seqz', 'snez', 'sltz', 'sgtz'):
            v = (0, 1)
        elif mn == 'divu' and len(p) == 3:
            u, d = uview(g(p[1])), uview(g(p[2]))
            # RISC-V divu by 0 gives 0xffffffff (review 85): a divisor interval containing 0 gives "any"
            v = None if d[0] == 0 else inorm(u[0] // d[1], u[1] // d[0])
        elif mn == 'remu' and len(p) == 3:
            u, d = uview(g(p[1])), uview(g(p[2]))
            v = inorm(0, u[1] if d[0] == 0 else min(u[1], d[1] - 1))
        elif mn in LOADS and len(p) == 2:
            m = MEM.fullmatch(p[1])
            if mn in TYPE:
                v = TYPE[mn]
            elif m and m[2] == 'sp' and int(m[1], 0) % 4 == 0:
                v = st.get(int(m[1], 0))
            if m and m[2] != 'sp' and self.globals and f.unit != 'flash':
                b = g(m[2])
                if b is not None and b[0] == b[1] and ((b[0] + int(m[1], 0)) & 0xffffffff) in self.globals:
                    lo_g, hi_g, wd_g = self.globals[(b[0] + int(m[1], 0)) & 0xffffffff]
                    # only a load of the proved width is bounded (review 85: a lw/lh from a byte lemma reads
                    # the neighbouring bytes too)
                    if LOADW.get(mn) == wd_g:
                        gl = (lo_g, hi_g)
                        v = gl if v is None else (inorm(max(v[0], gl[0]), min(v[1], gl[1])) or gl)
        # conditional-zero idiom tags: t = x - c; t = (t != 0); t = -t; d = x & t  gives d = (x == c ? 0 : x)
        tag = None
        if mn in ('addi', 'c.addi') and len(p) == 3 and p[1] not in ('sp', 'zero') and imm_of(p[2]) is not None and \
                p[0] != p[1]:
            tag = ('sub', p[1], -imm_of(p[2]))
        elif mn == 'snez' and len(p) == 2 and st.get(('tag', p[1]), (None,))[0] == 'sub':
            tag = ('ne',) + st[('tag', p[1])][1:]
        elif mn == 'neg' and len(p) == 2 and st.get(('tag', p[1]), (None,))[0] == 'ne':
            tag = ('mask',) + st[('tag', p[1])][1:]
        elif mn in ('and', 'c.and') and len(p) == 3:
            for x_, m_ in ((p[1], p[2]), (p[2], p[1])):
                t_ = st.get(('tag', m_))
                if t_ and t_[0] == 'mask' and t_[1] == x_ and st.get(x_) is not None:
                    lo_, hi_ = st[x_]
                    c_ = t_[2]
                    if lo_ == c_:
                        lo_ += 1
                    if hi_ == c_:
                        hi_ -= 1
                    v = inorm(min(lo_, 0), max(hi_, 0)) if lo_ <= hi_ else (0, 0)
                    break
        put(rd, v)
        if tag is not None and rd != tag[1]:
            st[('tag', rd)] = tag
        return [(s_, st) for s_ in succ[i]]

    def global_stores(self):
        """inductive check of --global-ranges: in every ROM function that forms an address in the page of a
        global (lui of its page or the next one), each store to an exact constant address covering the global,
        with the stored value's interval under the assumed ranges (free mode: entry any). Stores through
        other bases are the writer census's (globflow.py) to find. Rows: (addr, fn, at, value, ok)."""
        out = []
        pages = {(ad >> 12) for ad in self.globals} | {(ad >> 12) + 1 for ad in self.globals}
        for f in self.w.fns:
            if f.unit == 'flash' or not any(mn in ('lui', 'c.lui') and len(ops(o)) == 2 and imm_of(ops(o)[1]) in pages
                                            for a, mn, o, rel, ct in f.ins):
                continue
            IN = self.run(f, {})
            for i, (a, mn, o, rel, ct) in enumerate(f.ins):
                p = ops(o)
                if mn not in W or len(p) != 2 or IN[i] is None:
                    continue
                m = MEM.fullmatch(p[1])
                if not m:
                    continue
                b = (0, 0) if m[2] in ('zero', 'x0') else IN[i].get(m[2])
                wd = 1 if mn == 'sb' else 2 if mn == 'sh' else 4
                if b is None or b[0] != b[1]:
                    continue                    # only exact addresses here; the writer census is globflow's
                for ad, (lo, hi, wd_g) in sorted(self.globals.items()):
                    lo_a, hi_a = b[0] + int(m[1], 0), b[1] + int(m[1], 0)
                    if hi_a + wd - 1 < ad or lo_a > ad + wd_g - 1:
                        continue
                    v = (0, 0) if p[0] in ('zero', 'x0') else IN[i].get(p[0])
                    # shown: a store of the lemma's width at its address with the value in range, or a wider
                    # store of 0 that covers it (when 0 is in range); any other overlap is NOT-SHOWN
                    ok = v is not None and ((wd == wd_g and lo_a == ad and lo <= v[0] and v[1] <= hi) or
                                            (v == (0, 0) and lo <= 0 <= hi and lo_a <= ad and ad + wd_g <= lo_a + wd))
                    out.append((ad, f.name, a, v, ok))
        return out

    def refine(self, st, op, x, y):
        st = dict(st)
        if x == y:
            return None if op in ('ne', 'lt', 'ltu') else st
        gx = (0, 0) if x in ('zero', 'x0') else st.get(x)
        gy = (0, 0) if y in ('zero', 'x0') else st.get(y)
        if op in ('lt', 'ge'):
            X, Y = sview(gx), sview(gy)
        elif op in ('eq', 'ne'):
            # equality is the same in every view: compare in each operand's own (canonical) window, with the
            # other side's singleton moved into that window mod 2^32
            X = gx if gx is not None else uview(None)
            Y = gy if gy is not None else uview(None)
            if Y[0] == Y[1]:
                c = X[0] + ((Y[0] - X[0]) % M32)
                Y = (c, c)
            elif X[0] == X[1]:
                c = Y[0] + ((X[0] - Y[0]) % M32)
                X = (c, c)
            elif op == 'eq':
                X, Y = uview(gx), uview(gy)
        else:
            X, Y = uview(gx), uview(gy)
        (xl, xh), (yl, yh) = X, Y
        if op in ('lt', 'ltu'):
            xh, yl = min(xh, yh - 1), max(yl, xl + 1)
        elif op in ('ge', 'geu'):
            xl, yh = max(xl, yl), min(yh, xh)
        elif op == 'eq':
            xl = yl = max(xl, yl)
            xh = yh = min(xh, yh)
        elif op == 'ne':
            for (al, ah), (bl, bh), side in (((xl, xh), (yl, yh), 0), ((yl, yh), (xl, xh), 1)):
                if bl == bh:
                    if al == bl:
                        al += 1
                    if ah == bl:
                        ah -= 1
                    if side == 0:
                        xl, xh = al, ah
                    else:
                        yl, yh = al, ah
        if xl > xh or yl > yh:
            return None                               # edge infeasible
        for r, l, h in ((x, xl, xh), (y, yl, yh)):
            if r not in ('zero', 'x0'):
                v = inorm(l, h)
                if v is None:
                    st.pop(r, None)
                else:
                    st[r] = v
        return st


class World:
    def __init__(self, fns, rombound, interproc=True):
        self.fns = fns
        self.interproc = interproc
        self.by_name = defaultdict(list)
        self.rom_by_addr = {}
        for f in fns:
            self.by_name[f.name].append(f)
            if f.unit != 'flash':
                self.rom_by_addr[f.addr] = f
        self.rombound = rombound
        self.entry = defaultdict(dict)
        self.ret = defaultdict(dict)
        self.callers = defaultdict(set)
        self.cells = {}                  # (c, m) -> frozenset of tracked values
        self.addr_taken = set()
        for f in fns:
            for a, mn, o, rel, ct in f.ins:
                if rel and rel[0] == 'HI':
                    self.addr_taken.add(rel[1])
        self.dirty = set()
        self.verbose = False
        self._own, self._callees = {}, {}
        self._cfgc = {}
        self._jrc = {}
        self.jr_exit_mutant = False
        self.jr_slot_uses = defaultdict(set)   # pp_wdev_funcs slot -> jr sites classified as slot tail calls
        self.rom_img = None                    # RomImage (--rom-elf): jump tables read by romjr's rule
        self.flash_labels = None               # --flash-labels: (member, section) -> interior code offsets formed
        self.livein, self.liveout = {}, {}
        self.use_live = True
        self.ret_read = {}
        self.ret64 = set()
        self._osic = {}
        self.osi_arity = {}
        self.use_cells = True
        self.ranges = None               # --ranges: a Ranges instance (integer intervals of index registers)
        self.romaddr = {}                # name -> address from --rom-ld
        self.use_wdev = False            # set once the census has run
        self.want_wdev = False           # --wdev-slots: resolve pp_wdev_funcs slot calls
        self.fix_target_use = False      # --ranges: an indirect call's target register is a use (liveness)
        self.wifi_log_fixed = False      # --wifi-log-fixed
        self._wmap = None
        self._wsites = {}
        self._wpreds = {}                # (fn key, site) -> {slot: predecessor indices carrying that slot}
        self.addr_refs = defaultdict(set)
        for f in fns:
            for a, mn, o, rel, ct in f.ins:
                if rel and rel[0] == 'HI':
                    self.addr_refs[rel[1]].add(f.name)

    def resolve(self, f, ct):
        if ct.startswith('@'):
            g = self.rom_by_addr.get(int(ct[1:], 16))
            return [g] if g else []
        cands = self.by_name.get(ct, [])
        flash = [g for g in cands if g.unit == 'flash']
        same = [g for g in flash if g.member == f.member]
        out = same or flash
        rom = [g for g in cands if g.unit != 'flash']
        if RANGES and ct in self.romaddr and self.romaddr[ct] in self.rom_by_addr:
            rom = [self.rom_by_addr[self.romaddr[ct]]]   # the linker binds the name to this ROM address (a stub)
        if f.unit == 'flash':
            if ct in self.rombound or not out:
                out = out + rom
        else:
            out = rom
        return out

    def _join_into(self, d, r, v):
        old = d.get(r, frozenset())
        new = canon(old | v)
        if new != old:
            d[r] = new
            return True
        return False

    def source(self, f):
        """A function can hold a tracked value only if it forms one itself (a pTxRx/TxRxCxt relocation, or in ROM
        a lui near pTxRx), is entered with one, or calls a function that returns one (direct or tail call).
        Every other function is skipped: its transfer can create no P, C or G value, so it has no rows."""
        if f.key in self.entry and any(self.entry[f.key].values()):
            return True
        if f.key not in self._own:
            own = False
            for a, mn, o, rel, ct in f.ins:
                if rel and rel[1] in ('pTxRx', 'TxRxCxt'):
                    own = True
                    break
                if f.unit != 'flash' and mn in ('lui', 'c.lui'):
                    pp = ops(o)
                    if len(pp) == 2 and abs((int(pp[1], 0) << 12) - PTXRX_ROM) < 0x1000:
                        own = True
                        break
            self._own[f.key] = own
            self._callees[f.key] = [g for a, mn, o, rel, ct in f.ins if ct for g in self.resolve(f, ct)]
            for g in self._callees[f.key]:
                self.callers[g.key].add(f)
        if self._own[f.key]:
            return True
        return any(self.ret[g.key] for g in self._callees[f.key])

    # ---- OS-adapter slot calls: a jalr/jr whose target holds exactly g_osi_funcs_p->slot[k] on every path ----
    OSI_ROM = 0x3fcdf954

    def osi_sites(self, f):
        if f.key in self._osic:
            return self._osic[f.key]
        ins = f.ins
        succ = self._cfg(f)
        U = frozenset({('U',)})
        IN = [None] * len(ins)
        IN[0] = {}
        work = [0]
        res = {}

        def get(st, r):
            return st.get(r, U)

        def tr(i, st):
            a, mn, o, rel, ct = ins[i]
            p = ops(o)
            st = dict(st)
            if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') or (mn in ('jr', 'c.jr', 'j', 'c.j') and ct):
                for r in CALLER:
                    st.pop(r, None)
                return st
            if mn in NOWRITE or not p:
                return st
            new = set()
            if mn in ('lui', 'c.lui') and len(p) == 2:
                if rel and rel[0] == 'HI' and rel[1] == 'g_osi_funcs_p' and rel[2] == 0:
                    new.add(('OH',))
                elif f.unit != 'flash' and (int(p[1], 0) << 12) == 0x3fce0000:
                    new.add(('ON',))
            elif mn in ('lw', 'c.lw') and len(p) == 2:
                m = MEM.fullmatch(p[1])
                if m:
                    imm, b = int(m[1], 0), m[2]
                    for v in get(st, b):
                        if v == ('OH',) and rel and rel[0] == 'LO' and rel[1] == 'g_osi_funcs_p' and imm == 0:
                            new.add(('O',))
                        elif v == ('ON',) and 0x3fce0000 + imm == self.OSI_ROM:
                            new.add(('O',))
                        elif v == ('O',):
                            new.add(('OS', imm))
                        else:
                            new.add(('U',))
            elif mn in ('mv', 'c.mv') and len(p) == 2:
                new |= get(st, p[1])
            if not new:
                new = {('U',)}
            st[p[0]] = frozenset(new)
            return st

        while work:
            i = work.pop()
            out = tr(i, IN[i])
            for s_ in succ[i]:
                if IN[s_] is None:
                    IN[s_] = dict(out)
                    work.append(s_)
                    continue
                ch = False
                for r in set(out) | set(IN[s_]):
                    nv = get(out, r) | get(IN[s_], r)
                    if nv != get(IN[s_], r):
                        IN[s_][r] = nv
                        ch = True
                if ch:
                    work.append(s_)
        for i, (a, mn, o, rel, ct) in enumerate(ins):
            p = ops(o)
            if IN[i] is None or ct:
                continue
            if mn in ('jalr', 'c.jalr', 'jr', 'c.jr') and p and p[0] not in ('ra', 'zero', 'x0'):
                tgt = p[0] if len(p) == 1 or mn in ('jr', 'c.jr') else p[1]
                mm = MEM.fullmatch(tgt)
                if mm:
                    tgt = mm[2]
                v = get(IN[i], tgt)
                if len(v) == 1 and next(iter(v))[0] == 'OS' and next(iter(v))[1] in self.osi_arity:
                    res[i] = next(iter(v))[1]
        self._osic[f.key] = res
        return res

    # ---- pp_wdev_funcs slot calls (--wdev-slots; espnow-ranges 2026-12-22) ---------------------------------------
    # The table is heap memory allocated and filled by flash wdev_funcs_init, whose pointer is the ROM-data word
    # pp_wdev_funcs (0x3fcdf958, `lw` at -1704 from `lui 0x3fce0`). wdev_map() reads the slot stores; wdev_census()
    # follows the table pointer (WT) and slot values (WS k) through every function and reports each use that is
    # not a load base (WT), a jalr/jr target (WS) or a copy/compare; wdev_sites() gives the call sites whose
    # target is exactly one slot on every path.
    WDEV_ROM = 0x3fcdf958

    def wdev_map(self):
        if self._wmap is not None:
            return self._wmap
        self._wmap = defaultdict(set)
        self.wdev_rows = []
        for f in self.fns:
            if f.unit != 'flash' or f.name != 'wdev_funcs_init':
                continue
            succ = self._cfg(f)
            IN = [None] * len(f.ins)
            IN[0] = {}
            work = [0]
            U = frozenset({('U',)})

            def tr(i, st, record):
                a, mn, o, rel, ct = f.ins[i]
                p = ops(o)
                st = dict(st)
                if mn in ('jal', 'jalr', 'c.jal', 'c.jalr'):
                    for r in CALLER:
                        st.pop(r, None)
                    return st
                if mn in W and len(p) == 2:
                    m = MEM.fullmatch(p[1])
                    if rel and rel[0] == 'LO' and rel[1] == 'pp_wdev_funcs':
                        st[p[0]] = frozenset({('T', 0)})          # the word stored to pp_wdev_funcs is the table
                        return st
                    if not m or m[2] == 'sp':
                        return st
                    base = st.get(m[2], U)
                    if not all(v[0] == 'T' for v in base):
                        if record and any(v[0] == 'T' for v in base):
                            self.wdev_rows.append('wdev_funcs_init %x store through a mixed base' % a)
                        elif record:
                            self.wdev_rows.append('wdev_funcs_init %x store through a non-table base' % a)
                        return st
                    if record:
                        for v in base:
                            k = v[1] + int(m[1], 0)
                            for x in st.get(p[0], U) if p[0] not in ('zero', 'x0') else {('K', 0)}:
                                self._wmap[k].add(x[1] if x[0] == 'F' else '0' if x == ('K', 0) else '?')
                    return st
                if mn in NOWRITE or not p:
                    return st
                new = set()
                if mn in ('lui', 'c.lui') and rel and rel[0] == 'HI':
                    new.add(('H', rel[1]))
                elif mn in ('addi', 'mv', 'c.mv', 'c.addi') and rel and rel[0] == 'LO':
                    new |= {('F', rel[1]) for v in st.get(p[1], U) if v == ('H', rel[1])}
                elif mn in ('addi', 'c.addi') and len(p) == 3:
                    new |= {('T', v[1] + int(p[2], 0)) for v in st.get(p[1], U) if v[0] == 'T'}
                elif mn in ('mv', 'c.mv') and len(p) == 2:
                    new |= st.get(p[1], U) if p[1] not in ('zero', 'x0') else {('K', 0)}
                elif mn in ('li', 'c.li') and len(p) == 2 and p[1] == '0':
                    new.add(('K', 0))
                st[p[0]] = frozenset(new or {('U',)})
                return st

            while work:
                i = work.pop()
                out = tr(i, IN[i], False)
                for s_ in succ[i]:
                    if IN[s_] is None:
                        IN[s_] = dict(out)
                        work.append(s_)
                        continue
                    ch = False
                    for r in set(out) | set(IN[s_]):
                        nv = out.get(r, U) | IN[s_].get(r, U)
                        if nv != IN[s_].get(r, U):
                            IN[s_][r] = nv
                            ch = True
                    if ch:
                        work.append(s_)
            for i in range(len(f.ins)):
                if IN[i] is not None:
                    tr(i, IN[i], True)
        return self._wmap

    def wdev_census(self):
        """raw rows: every use of the table pointer or a slot value other than the allowed ones (a value in an
        argument register at a call, or in a0/a1 at a return, is a row too); wdev_filter() then drops the
        register rows that liveness shows are not read"""
        self._wraw = []
        self.wdev_bad = set()
        self._wpreds = {}                     # review 93: per-edge slot sets are recomputed each pass
        for f in self.fns:
            sites, rows = self._wdev_fn(f)
            self._wsites[f.key] = sites
            for r in rows:
                self._wraw.append((f, r))
                self.wdev_bad.add(r[1])
        self.use_wdev = True
        return self._wraw

    def wdev_filter(self):
        """keep a register row only if the register is read: live-in at the call's targets (direct callees,
        resolved slot targets, OS-adapter arity; every a-register at any other indirect call), or a1 at a return
        of a function whose a1 some call site reads. Returns True if the set of bad slots changed."""
        self.wdev_crows = []
        bad = set()
        for f, (text, key, filt) in self._wraw:
            if filt is not None and filt[0] == 'call':
                fx = self.fix_target_use
                self.fix_target_use = False          # the callee's reads only, not the jump through the register
                try:
                    used = self._usedef(f, filt[1])[0]
                    tsl = self._target_slot_use(f, filt[1], filt[2], key)
                    if tsl is not None:
                        used = tsl
                finally:
                    self.fix_target_use = fx
                if filt[2] not in used:
                    continue
            elif filt is not None and filt[0] == 'ret':
                if filt[1] == 'a1' and not self.ret_read.get(f.key):
                    continue
            self.wdev_crows.append('%s %s %s' % (f.unit, f.name, text))
            bad.add(key)
        ch = bad != self.wdev_bad
        self.wdev_bad = bad
        return ch

    def _target_slot_use(self, f, i, r, k):
        """a slot-k value in the call's own target register r: on the paths where r holds it, the call goes to
        slot k's functions (wdev_funcs_init's values, as long as the table is not written elsewhere; R5), so the
        value is read only if one of them reads r. Other paths call something else with something else in r.
        None when this does not apply (other registers, unknown slot contents)."""
        a, mn, o, rel, ct = f.ins[i]
        p = ops(o)
        if ct or not isinstance(k, int) or mn not in ('jalr', 'c.jalr', 'jr', 'c.jr'):
            return None
        tgt = p[0] if len(p) == 1 or mn in ('jr', 'c.jr') else p[1]
        mm = MEM.fullmatch(tgt)
        if mm and int(mm[1], 0) != 0:
            return None
        if (mm[2] if mm else tgt) != r or 'all' in self.wdev_bad:
            return None
        names = self.wdev_map().get(k)
        if not names or '?' in names:
            return None
        init = [g for g in self.fns if g.unit == 'flash' and g.name == 'wdev_funcs_init']
        tg = [g for n in sorted(names - {'0'}) for g in self.resolve(init[0], n)]
        if len(tg) < len(names - {'0'}):
            return None                          # a stored name with no body here: unknown reads
        return set().union(*(self.livein.get(g.key, set()) for g in tg)) if tg else set()

    def wdev_sites(self, f):
        return self._wsites.get(f.key, {})

    def wdev_names(self, k):
        if 'all' in self.wdev_bad or k in self.wdev_bad:
            return None
        names = self.wdev_map().get(k)
        if not names or '?' in names:
            return None
        return names - {'0'}

    def wdev_targets(self, f, i):
        """functions a slot site whose target is a slot value on every path can call, or None"""
        if not self.use_wdev:
            return None
        ks, exact, guarded = self.wdev_sites(f).get(i, (None, False, False))
        if not exact:
            return None
        init = [g for g in self.fns if g.unit == 'flash' and g.name == 'wdev_funcs_init']
        out = []
        for k in sorted(ks):
            names = self.wdev_names(k)
            if names is None:
                return None
            if not names and not guarded:
                return None         # R4: a NULL-only slot calls nothing only behind a NULL test of the value
            for n in sorted(names):
                out += [g for g in self.resolve(init[0], n) if g not in out]
        return out

    def _wdev_fn(self, f):
        ins = f.ins
        if not ins:
            return {}, []
        own = any((rel and rel[1] == 'pp_wdev_funcs') or
                  (f.unit != 'flash' and mn in ('lui', 'c.lui') and len(ops(o)) == 2 and
                   (int(ops(o)[1], 0) << 12) == 0x3fce0000) for a, mn, o, rel, ct in ins)
        if not own:
            return {}, []
        succ = self._cfg(f)
        U = frozenset({('U',)})
        IN = [None] * len(ins)
        IN[0] = {}
        work = [0]
        rows = []

        def tr(i, st, record):
            a, mn, o, rel, ct = ins[i]
            p = ops(o)
            st = dict(st)
            regs = [r for x in p for r in self.REGRE.findall(x)]

            def val(r):
                return st.get(r, U)

            if record:
                m = MEM.fullmatch(p[-1]) if p else None
                # source operands: every operand of a store/branch/indirect jump, else all but the destination
                srcs = p if (mn in W or mn in BR or mn in ('jalr', 'jr', 'c.jalr', 'c.jr')) else p[1:]
                for x in {r for op_ in srcs for r in self.REGRE.findall(op_)}:
                    for v in val(x):
                        if v[0] == 'WN':
                            # the lui base is shared by many ROM globals: only a store to, or an address formed
                            # for, the pointer word itself matters (flash: init stores the table, deinit 0)
                            hit = (m is not None and m[2] == x and mn in W and (
                                (f.unit != 'flash' and 0x3fce0000 + int(m[1], 0) == self.WDEV_ROM) or
                                (f.unit == 'flash' and rel and rel[1] == 'pp_wdev_funcs'))) or \
                                (mn in ('addi', 'c.addi') and len(p) == 3 and (
                                    (f.unit != 'flash' and 0x3fce0000 + int(p[2], 0) == self.WDEV_ROM) or
                                    (f.unit == 'flash' and rel and rel[1] == 'pp_wdev_funcs')))
                            if hit and not (f.unit == 'flash' and f.name in ('wdev_funcs_init', 'wdev_funcs_deinit')):
                                rows.append(('%x pointer word written or its address formed (%s)' % (a, mn), 'all', None))
                            continue
                        if v[0] not in ('WT', 'WS'):
                            continue
                        ok = mn in ('mv', 'c.mv', 'beqz', 'bnez', 'c.beqz', 'c.bnez', 'beq', 'bne')
                        if v[0] == 'WT':
                            if mn in W and m is not None and m[2] == x:
                                if not (f.unit == 'flash' and f.name == 'wdev_funcs_init'):
                                    rows.append(('%x store into the table at +%s' % (a, m[1]), 'all', None))
                                continue
                            ok = ok or (mn in LOADS and m is not None and m[2] == x)
                        else:
                            ok = ok or (mn in ('jalr', 'jr', 'c.jalr', 'c.jr') and ct is None)
                        if not ok:
                            rows.append(('%x %s use (%s)' % (a, 'table pointer' if v[0] == 'WT' else 'slot %d value' % v[1],
                                                             mn), 'all' if v[0] == 'WT' else v[1], None))
            intra = mn in ('jalr', 'c.jalr') and not ct and f.unit != 'flash' and self.is_intra_call(f, i)
            call = (mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not intra) or (mn in ('jr', 'c.jr', 'j', 'c.j') and ct) or \
                (mn in ('jr', 'c.jr') and p[:1] != ['ra'] and self.jr_kind(f, i) not in ('table', 'computed'))
            if record and (call or mn == 'ret' or (mn in ('jr', 'c.jr') and p[:1] == ['ra'])):
                # a call passes a0..a7 (a return passes a0/a1) on: the table pointer or a slot value there escapes
                for r in (ARGS if call else ('a0', 'a1')):
                    for v in val(r):
                        if v[0] in ('WT', 'WS') and not (f.unit == 'flash' and f.name == 'wdev_funcs_deinit'):
                            rows.append(('%x %s in %s at a %s' % (a, 'table pointer' if v[0] == 'WT' else
                                                                   'slot %d value' % v[1], r, 'call' if call else 'return'),
                                         'all' if v[0] == 'WT' else v[1], ('call', i, r) if call else ('ret', r)))
            if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') or (mn in ('jr', 'c.jr', 'j', 'c.j') and ct):
                for r in CALLER:
                    st.pop(r, None)
                    st.pop(('nz', r), None)
                return st
            if mn in NOWRITE or not p:
                return st
            st.pop(('nz', p[0]), None)            # a write ends the register's non-zero test
            new = set()
            if mn in ('lui', 'c.lui') and len(p) == 2:
                if rel and rel[0] == 'HI' and rel[1] == 'pp_wdev_funcs':
                    new.add(('WN',))
                elif f.unit != 'flash' and (int(p[1], 0) << 12) == 0x3fce0000:
                    new.add(('WN',))
            elif mn in LOADS and len(p) == 2:
                m = MEM.fullmatch(p[1])
                if m:
                    imm, b = int(m[1], 0), m[2]
                    for v in val(b):
                        if v == ('WN',) and mn in WORDLOAD and (
                                (f.unit == 'flash' and rel and rel[0] == 'LO' and rel[1] == 'pp_wdev_funcs') or
                                (f.unit != 'flash' and 0x3fce0000 + imm == self.WDEV_ROM)):
                            new.add(('WT',))
                        elif v == ('WT',) and mn in WORDLOAD:
                            new.add(('WS', imm))
            elif mn in ('mv', 'c.mv') and len(p) == 2:
                new |= val(p[1])
            st[p[0]] = frozenset(new or {('U',)})
            return st

        Y = frozenset({('Y',)})

        def edge(i, out, s_):
            # R4 guard: on the non-zero edge of a test of R against zero, R is known non-zero (tag ('nz', R))
            a, mn, o, rel, ct = ins[i]
            p = ops(o)
            r = None
            if mn in ('beqz', 'bnez', 'c.beqz', 'c.bnez') and p:
                r, nzt = p[0], mn.endswith('nez')
            elif mn in ('beq', 'bne') and len(p) == 3 and ('zero' in p[:2] or 'x0' in p[:2]):
                r, nzt = (p[1] if p[0] in ('zero', 'x0') else p[0]), mn == 'bne'
            if r is None or r in ('zero', 'x0'):
                return out
            t = target(o)
            taken = t is not None and t == ins[s_][0] and s_ != i + 1
            fall = s_ == i + 1 and not (t is not None and t == ins[s_][0])
            if (taken and nzt) or (fall and not nzt):
                out = dict(out)
                out[('nz', r)] = Y
            return out

        while work:
            i = work.pop()
            out0 = tr(i, IN[i], False)
            for s_ in succ[i]:
                out = edge(i, out0, s_)
                if IN[s_] is None:
                    IN[s_] = dict(out)
                    work.append(s_)
                    continue
                ch = False
                for r in set(out) | set(IN[s_]):
                    nv = out.get(r, U) | IN[s_].get(r, U)
                    if nv != IN[s_].get(r, U):
                        IN[s_][r] = nv
                        ch = True
                if ch:
                    work.append(s_)
        sites = {}
        for i in range(len(ins)):
            if IN[i] is None:
                continue
            tr(i, IN[i], True)
            a, mn, o, rel, ct = ins[i]
            p = ops(o)
            if mn in ('jalr', 'c.jalr', 'jr', 'c.jr') and ct is None and p and p[0] not in ('ra', 'zero', 'x0'):
                tgt = p[0] if len(p) == 1 or mn in ('jr', 'c.jr') else p[1]
                mm = MEM.fullmatch(tgt)
                if mm:
                    tgt = mm[2]
                v = IN[i].get(tgt, U)
                ks = frozenset(x[1] for x in v if x[0] == 'WS')
                if ks:
                    # (slots, every path loads one of these slots, the value was tested non-zero on every path)
                    sites[i] = (ks, len(ks) == len(v), IN[i].get(('nz', tgt)) == Y)
                    if len(ks) > 1 and len(ks) == len(v):
                        # a site reached with different slots on different paths (tail-merged calls): if every
                        # predecessor edge carries exactly one slot, record which edges carry which slot, so that
                        # Ranges takes each slot's callee entry state from its own edges only
                        per, ok = defaultdict(list), True
                        for j in range(len(ins)):
                            if IN[j] is None or i not in succ[j]:
                                continue
                            vj = edge(j, tr(j, IN[j], False), i).get(tgt, U)
                            kj = {x[1] for x in vj if x[0] == 'WS'}
                            if len(kj) != 1 or len(vj) != 1:
                                ok = False
                                break
                            per[next(iter(kj))].append(j)
                        if ok:
                            self._wpreds[(f.key, i)] = dict(per)
        return sites, rows

    def osi_args(self, f, i):
        k = self.osi_sites(f).get(i)
        if k is None:
            return None
        n, var = self.osi_arity[k]
        return set(ARGS[:4] if var else ARGS[:n])

    # ---- register liveness (a0..a7), interprocedural; per call site --------------------------------------
    REGRE = re.compile(r'\b(ra|sp|gp|tp|t[0-6]|s[0-9]|s1[01]|a[0-7]|zero)\b')

    def _cfg(self, f):
        """successors per instruction. An indirect jr (is_ijr) gets (review 85): its jump-table targets when
        romjr's positive-evidence rule reads the table (ROM, --rom-elf); no successor when its target is a
        pp_wdev_funcs (under --wdev-slots) or g_osi_funcs_p slot value on every path (a tail call to a function
        start); otherwise every instruction of the function (globflow's ROM jr rule)."""
        if f.key in self._cfgc:
            return self._cfgc[f.key]
        succ = [list(x) for x in self._static_cfg(f)]
        if self.jr_exit_mutant:                # control only: the pre-review-85 rule (an indirect jr is an exit)
            self._cfgc[f.key] = succ
            return succ
        for i, (kind, extra) in self._jrclass(f).items():
            if kind == 'intracall':
                succ[i] = sorted(set(extra) | set(succ[i]))
                for j, x in enumerate(f.ins):
                    if (x[1] == 'ret' or (x[1] in ('jr', 'c.jr') and ops(x[2])[:1] == ['ra'])) and i + 1 < len(f.ins) \
                            and i + 1 not in succ[j]:
                        succ[j].append(i + 1)
                continue
            succ[i] = list(extra) if kind in ('table', 'labels', 'computed') else [] if kind == 'slot' else \
                list(range(len(f.ins)))
        self._cfgc[f.key] = succ
        return succ

    def is_intra_call(self, f, i):
        """a ROM jalr shown to call into its own function (kind 'intracall'): not a call"""
        c = self._jrclass(f).get(i)
        return bool(c) and c[0] == 'intracall'

    def jr_kind(self, f, i):
        """'table' / 'slot' / 'any' for an indirect jr, else None"""
        c = self._jrclass(f).get(i)
        return c[0] if c else None

    def _jrclass(self, f):
        if f.key in self._jrc:
            return self._jrc[f.key]
        ins = f.ins
        ij = {i for i, (a, mn, o, rel, ct) in enumerate(ins) if is_ijr(mn, ops(o), ct)}
        res = {}
        self._jrc[f.key] = res
        if not ij:
            return res
        idx = {a: i for i, (a, mn, o, r, c) in enumerate(ins)}
        tables = {}
        if f.unit == 'flash' and self.flash_labels is not None:
            # flash (--flash-labels): an intra-function target of an indirect jr is an interior code address, and
            # compiled code forms one only through a relocation (a jump table's words, a label address); the
            # jr's intra-function successors are the labels of this function that some relocation forms
            last = ins[-1][0]
            mine = [o for o in self.flash_labels.get((f.member, f.section), ()) if f.addr < o <= last]
            bad = [o for o in mine if o not in idx]
            if bad:                                # review 93: a label that is not an instruction start
                raise SystemExit('--flash-labels: %s %s: labels %s are not instruction starts; refusing (fail closed)'
                                 % (f.member, f.name, ' '.join('%x' % o for o in bad)))
            labs = sorted({idx[o] for o in mine})
            for i in ij:
                tables[i] = labs
        if f.unit != 'flash' and self.rom_img is not None:
            lst = [(a, mn, o) for a, mn, o, rel, ct in ins]
            for i in ij:
                c, tg = romjr_classify(lst[:i + 1], ins[0][0], ins[-1][0], self.rom_img.read_word)
                if c == 'table' and all(t in idx for t in tg):
                    tables[i] = sorted({idx[t] for t in tg})
        static = self._static_cfg(f)
        alls = list(range(len(ins)))
        U = frozenset({('U',)})

        def tgt_val(i, st):
            p = ops(ins[i][2])
            r = p[0] if ins[i][1] in ('jr', 'c.jr') else p[-1]
            mm = MEM.fullmatch(r)
            if mm:
                return None                     # jr K(R): not a plain slot value
            return st.get(r, U)

        def is_slot(v):
            return v is not None and bool(v) and all(x[0] == 'OS' or (x[0] == 'WS' and self.want_wdev) for x in v)

        def succ_of(i, st):
            if i in ij and f.unit == 'flash' and self.flash_labels is not None:
                return [] if is_slot(tgt_val(i, st)) else tables[i]
            if i in tables:
                return tables[i]
            if i in ij:
                return [] if is_slot(tgt_val(i, st)) else alls
            return static[i]

        def tr(i, st):
            a, mn, o, rel, ct = ins[i]
            p = ops(o)
            st = dict(st)
            if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') or (mn in ('jr', 'c.jr', 'j', 'c.j') and ct):
                for r in CALLER:
                    st.pop(r, None)
                return st
            if mn in NOWRITE or not p:
                return st
            new = set()
            if mn in ('lui', 'c.lui') and len(p) == 2:
                if rel and rel[0] == 'HI' and rel[1] == 'g_osi_funcs_p' and rel[2] == 0:
                    new.add(('OH',))
                elif rel and rel[0] == 'HI' and rel[1] == 'pp_wdev_funcs' and rel[2] == 0:
                    new.add(('WN',))
                elif f.unit != 'flash' and not rel and imm_of(p[1]) is not None and (imm_of(p[1]) << 12) == 0x3fce0000:
                    new.add(('N',))
            elif mn in ('lw', 'c.lw') and len(p) == 2:
                m = MEM.fullmatch(p[1])
                if m:
                    imm, b = int(m[1], 0), m[2]
                    for v in st.get(b, U):
                        if v == ('OH',) and rel and rel[0] == 'LO' and rel[1] == 'g_osi_funcs_p' and imm == 0:
                            new.add(('O',))
                        elif v == ('WN',) and rel and rel[0] == 'LO' and rel[1] == 'pp_wdev_funcs' and imm == 0:
                            new.add(('WT',))
                        elif v == ('N',) and 0x3fce0000 + imm == self.OSI_ROM:
                            new.add(('O',))
                        elif v == ('N',) and 0x3fce0000 + imm == self.WDEV_ROM:
                            new.add(('WT',))
                        elif v == ('O',):
                            new.add(('OS', imm))
                        elif v == ('WT',):
                            new.add(('WS', imm))
                        else:
                            new.add(('U',))
            elif mn in ('mv', 'c.mv') and len(p) == 2 and p[1] not in ('zero', 'x0'):
                new |= st.get(p[1], U)
            st[p[0]] = frozenset(new or {('U',)})
            return st

        IN = [None] * len(ins)
        IN[0] = {}
        work = [0]
        while work:
            i = work.pop()
            out = tr(i, IN[i])
            for s_ in succ_of(i, IN[i]):
                if IN[s_] is None:
                    IN[s_] = dict(out)
                    work.append(s_)
                    continue
                ch = False
                for r in set(out) | set(IN[s_]):
                    nv = out.get(r, U) | IN[s_].get(r, U)
                    if nv != IN[s_].get(r, U):
                        IN[s_][r] = nv
                        ch = True
                if ch:
                    work.append(s_)
        comp = {}
        if f.unit != 'flash':
            # a ROM jr whose target is an interval inside the function (e.g. memset's computed jump into its unrolled
            # stores): its successors are the instructions in that interval. Computed inductively: start each such
            # jr with no successor, take its target interval (Ranges, entry any, calls return any), give it the
            # instructions in the interval, and repeat until stable; a jr whose interval is unbounded or leaves the
            # function keeps every instruction. At the fixpoint, every execution of the jr (by induction over its
            # executions) goes to an instruction in its set.
            # The same for a jalr whose target interval lies inside the function (memset's computed call into its
            # own stores, which return with ret): while it is taken as such it is not a call (registers survive);
            # its successors are the targets and the next instruction, and every ret of the function also gets the
            # next instruction as successor (the return to its link).
            pend = [i for i in sorted(ij) if i not in tables and not (IN[i] is not None and is_slot(tgt_val(i, IN[i])))]
            jc = set()
            if any(x[1] == 'auipc' for x in ins):
                jc = {i for i, (a, mn, o, rel, ct) in enumerate(ins) if mn in ('jalr', 'c.jalr') and not ct and
                      ops(o)[:1] not in (['zero'], ['x0'])}
            cur = {i: [] for i in pend + sorted(jc)}
            rets = [j for j, x in enumerate(ins) if x[1] == 'ret' or (x[1] in ('jr', 'c.jr') and ops(x[2])[:1] == ['ra'])]
            lo_f, hi_f = ins[0][0], ins[-1][0]
            while cur:
                cfg_ = [list(x) for x in static]
                for i in ij:
                    cfg_[i] = tables[i] if i in tables else cur[i] if i in cur else [] if \
                        (IN[i] is not None and is_slot(tgt_val(i, IN[i]))) else alls
                for i in jc:
                    if i in cur:
                        cfg_[i] = sorted(set(cur[i]) | set(static[i]))
                        for j in rets:
                            if i + 1 < len(ins) and i + 1 not in cfg_[j]:
                                cfg_[j] = cfg_[j] + [i + 1]
                rg = Ranges(self, set(), set())
                rg.ret = lambda g: None
                rg.intra = {i for i in cur if i in jc}
                RIN = rg.run(f, {}, cfg_)
                ch = False
                for i in list(cur):
                    p = ops(ins[i][2])
                    if i in jc:
                        p = p[-1:]                # jalr [rd,] K(R) / jalr R
                    mm = MEM.fullmatch(p[0]) if p else None
                    r, k = (mm[2], int(mm[1], 0)) if mm else (p[0], 0)
                    if RIN[i] is None:
                        continue                 # not reached (yet)
                    v = RIN[i].get(r)
                    u = None if v is None else inorm(v[0] + k, v[1] + k)
                    u = None if u is None else uview(u)
                    pts = None if u is None or not (lo_f <= u[0] and u[1] <= hi_f) else \
                        computed_targets(f, ins[i][0] - f.addr, u, idx)
                    if pts is None:
                        del cur[i]
                        ch = True
                        continue
                    new = sorted(set(cur[i]) | set(pts))
                    if new != cur[i]:
                        cur[i] = new
                        ch = True
                if not ch:
                    break
            comp = {i: v for i, v in cur.items() if v and i not in jc}
            for i in jc:
                if i in cur and cur[i]:
                    res[i] = ('intracall', cur[i])
        for i in sorted(ij):
            if i in comp:
                res[i] = ('computed', comp[i])
                continue
            if f.unit == 'flash' and self.flash_labels is not None and not \
                    (IN[i] is not None and is_slot(tgt_val(i, IN[i]))):
                res[i] = ('labels', tables[i])       # jump table or tail call: label successors, tail reading
            elif i in tables and f.unit == 'flash':
                ks = frozenset(x[1] for x in tgt_val(i, IN[i]) if x[0] == 'WS')
                res[i] = ('slot', ks)
                for k in ks:
                    self.jr_slot_uses[k].add((f.unit, f.name, ins[i][0]))
            elif i in tables:
                res[i] = ('table', tables[i])
            elif IN[i] is not None and is_slot(tgt_val(i, IN[i])):
                ks = frozenset(x[1] for x in tgt_val(i, IN[i]) if x[0] == 'WS')
                res[i] = ('slot', ks)
                for k in ks:
                    self.jr_slot_uses[k].add((f.unit, f.name, ins[i][0]))
            else:
                res[i] = ('any', None)
        return res

    def _static_cfg(self, f):
        ins = f.ins
        idx = {a: i for i, (a, mn, o, r, c) in enumerate(ins)}
        succ = []
        for i, (a, mn, o, _, ct) in enumerate(ins):
            p = ops(o)
            if mn in ('j', 'c.j'):
                t = target(o)
                succ.append([] if ct else ([idx[t]] if t in idx else []))
                continue
            if mn in ('ret', 'jr', 'c.jr', 'mret') or (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
                succ.append([])
                continue
            s_ = []
            if mn in BR:
                t = target(o)
                if t in idx:
                    s_.append(idx[t])
            if i + 1 < len(ins):
                s_.append(i + 1)
            succ.append(s_)
        return succ

    def ext_use(self, name):
        """registers read by a call to a name with no body here: all a-registers, except wifi_log under
        --wifi-log-fixed, which reads a0..a3 (livein.py's approved rule: its variadic registers are only
        formatted; no %n in any pinned archive string)"""
        if self.wifi_log_fixed and name == 'wifi_log':
            return {'a0', 'a1', 'a2', 'a3'}
        return set(ARGS)

    def _usedef(self, f, i):
        a, mn, o, rel, ct = f.ins[i]
        p = ops(o)
        regs = [r for x in p for r in self.REGRE.findall(x)]
        A = set(ARGS)
        if mn in ('jalr', 'c.jalr') and ct is None and f.unit != 'flash' and self.is_intra_call(f, i):
            return set(regs[-1:]) & A, set()        # an intra-function call: reads its target only
        if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
            tg = self.resolve(f, ct) if ct else self.wdev_targets(f, i)
            use = set().union(*(self.livein.get(g.key, set()) for g in tg)) if tg else A
            if ct and not tg:
                use = self.ext_use(ct)
            if ct is None and tg == []:
                use = set()                         # a slot that only ever holds NULL: no callee
            if ct is None and tg is None and self.osi_args(f, i) is not None:
                use = self.osi_args(f, i)
            if ct is None and self.fix_target_use:
                use = use | (set(regs[-1:]) & A)    # the target register itself is read (espnow-ranges fix)
            return use, set(CALLER)
        if mn in ('jr', 'c.jr') and p and p[0] != 'ra':
            if ct:
                tg = self.resolve(f, ct)
                return set().union(*(self.livein.get(g.key, set()) for g in tg)) if tg else self.ext_use(ct), set()
            if self.jr_kind(f, i) in ('table', 'computed'):
                return set(regs[-1:]) & A, set()   # a jump table: only the target is read; cases are successors
            tg = self.wdev_targets(f, i)
            if tg is not None:
                return set().union(*(self.livein.get(g.key, set()) for g in tg)) | \
                    ((set(regs[-1:]) & A) if self.fix_target_use else set()), set()
            if self.osi_args(f, i) is not None:
                return self.osi_args(f, i) | ((set(regs[-1:]) & A) if self.fix_target_use else set()), set()
            return A, set()
        if mn in ('j', 'c.j') and ct:
            tg = self.resolve(f, ct)
            return set().union(*(self.livein.get(g.key, set()) for g in tg)) if tg else self.ext_use(ct), set()
        if mn == 'ret' or (mn in ('jr', 'c.jr') and p[:1] == ['ra']):
            return ({'a0', 'a1'} if self.ret_read.get(f.key) else {'a0'}), set()
        if mn in W or mn in BR or mn in NOWRITE:
            return set(regs) & A, set()
        if not p:
            return set(), set()
        d = {p[0]} if self.REGRE.fullmatch(p[0]) else set()
        return set(regs[1:]) & A, d & A

    def _liveness(self, f):
        """live-in (a-registers) per instruction for f, using the current callee live-in sets"""
        succ = self._cfg(f)
        n = len(f.ins)
        ud = [self._usedef(f, i) for i in range(n)]
        LIN = [set() for _ in range(n)]
        ch = True
        while ch:
            ch = False
            for i in range(n - 1, -1, -1):
                out = set()
                for s_ in succ[i]:
                    out |= LIN[s_]
                u, d = ud[i]
                li = u | (out - d)
                if li != LIN[i]:
                    LIN[i] = li
                    ch = True
        return LIN

    def compute_liveness(self):
        """a-register liveness. `ret` reads a1 only in functions whose a1 is read after some call to them
        (ret_read): the least fixpoint rooted in real reads. A call site reads the returned a1 if a1 is live
        after it; an indirect call site that does so marks every address-taken function; a tail call passes
        the caller's ret_read to the callee; outside entries declared in ESP-IDF with a 64-bit return
        (--ret64) are roots. This is the per-call-site check of the 2026-12-21 ruling (A-RET32 is a fact
        checked per call site, not an assumption)."""
        self.ret_read = {}
        for f in self.fns:
            if f.name in self.ret64:
                self.ret_read[f.key] = True
        taken = [f for f in self.fns if f.name in self.addr_taken or f.unit != 'flash']
        outer = True
        while outer:
            outer = False
            ch = True
            while ch:
                ch = False
                for f in self.fns:
                    if not f.ins:
                        continue
                    li = self._liveness(f)[0] & set(ARGS)
                    if self.wifi_log_fixed and f.name == 'wifi_log':
                        li = {'a0', 'a1', 'a2', 'a3'}   # livein.py's rule: the variadic registers are only formatted
                    if li != self.livein.get(f.key, set()):
                        self.livein[f.key] = li
                        ch = True
            for f in self.fns:
                if not f.ins:
                    continue
                LIN = None
                succ = self._cfg(f)
                for i, (a, mn, o, rel, ct) in enumerate(f.ins):
                    call = mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not (mn == 'jalr' and ops(o)[:1] in (['zero'], ['x0'])) \
                        and not (not ct and f.unit != 'flash' and self.is_intra_call(f, i))
                    tail = (mn in ('jr', 'c.jr') and ops(o)[:1] != ['ra'] and ct) or (mn in ('j', 'c.j') and ct)
                    itail = self.fix_target_use and mn in ('jr', 'c.jr') and ops(o)[:1] not in (['ra'], []) and not ct \
                        and self.jr_kind(f, i) not in ('table', 'computed')
                    if not (call or tail or itail):
                        continue
                    tg = self.resolve(f, ct) if ct else self.wdev_targets(f, i)
                    if itail:
                        # an indirect tail call passes the caller's returned a1 on (espnow-ranges fix): resolved
                        # slot targets, OS-adapter slots (outside), else every address-taken function
                        if self.ret_read.get(f.key) and not (tg is None and self.osi_args(f, i) is not None):
                            for g in (tg if tg is not None else taken):
                                if not self.ret_read.get(g.key):
                                    self.ret_read[g.key] = outer = True
                        continue
                    if tail:
                        if self.ret_read.get(f.key):
                            for g in tg or []:
                                if not self.ret_read.get(g.key):
                                    self.ret_read[g.key] = outer = True
                        continue
                    if LIN is None:
                        LIN = self._liveness(f)
                    if not any('a1' in LIN[s_] for s_ in succ[i]):
                        continue
                    if tg is None and self.osi_args(f, i) is not None:
                        continue            # OS-adapter slot: its target is ESP-IDF code, outside the set
                    if DEBUG and tg is None:
                        ANY.add(('a1read-ind', f.name, a))
                    if DEBUG and tg:
                        ANY.add(('a1read', f.name, a, tuple(g.name for g in tg)))
                    for g in (tg if tg is not None else taken):
                        if not self.ret_read.get(g.key):
                            self.ret_read[g.key] = outer = True
        self.liveout = {}
        for f in self.fns:
            if not f.ins:
                continue
            LIN = self._liveness(f)
            succ = self._cfg(f)
            for i, (a, mn, o, rel, ct) in enumerate(f.ins):
                if mn in ('jal', 'jalr', 'c.jal', 'c.jalr'):
                    out = set()
                    for s_ in succ[i]:
                        out |= LIN[s_]
                    self.liveout[(f.key, i)] = out

    def analyse(self, f, rows=None):
        ins = f.ins
        if not ins or not self.source(f):
            return
        idx = {a: i for i, (a, mn, o, r, c) in enumerate(ins)}

        def row(s):
            if rows is not None:
                rows.add(s)

        cfg = self._cfg(f)

        def succ(i):
            return cfg[i]

        def trk(st, r):
            return frozenset(v for v in st.get(r, ()) if v[0] in TRK)

        def slots_tracked(st):
            return any(isinstance(k, int) and any(x[0] in TRK for x in v) for k, v in st.items())

        def argrow(st):
            return ' '.join('%s=%s' % (r, fmt(trk(st, r))) for r in ARGS if trk(st, r))

        def do_call(a, st, ct, i=None):
            frame = [r for r in ARGS if any(v[0] == 'S' for v in st.get(r, ()))]
            if frame and slots_tracked(st):
                row('%x frame-esc to %s via %s' % (a, ct or 'indirect', ','.join(frame)))
            tg = self.resolve(f, ct) if ct else (self.wdev_targets(f, i) if i is not None else None)
            if tg is None:
                oa = self.osi_args(f, i) if i is not None else None
                if oa is not None:
                    hit = ' '.join('%s=%s' % (r, fmt(trk(st, r))) for r in ARGS if r in oa and trk(st, r))
                    if hit:
                        row('%x esc-osi +%d %s' % (a, self.osi_sites(f)[i], hit))
                elif argrow(st):
                    row('%x esc-ind %s' % (a, argrow(st)))
            elif not tg and ct is None:
                pass                                # a NULL-only pp_wdev_funcs slot: nothing is called
            elif not tg:
                eu = self.ext_use(ct)
                hit = ' '.join('%s=%s' % (r, fmt(trk(st, r))) for r in ARGS if r in eu and trk(st, r))
                if hit:
                    row('%x esc-ext %s %s' % (a, ct, hit))
            elif self.interproc:
                for g in tg:
                    self.callers[g.key].add(f)
                    lin = self.livein.get(g.key, set(ARGS)) if self.use_live else set(ARGS)
                    for r in ARGS:
                        v = trk(st, r)
                        if v and r not in lin:
                            continue        # dead at the callee's entry (per-callee liveness)
                        if v and self._join_into(self.entry[g.key], r, v):
                            self.dirty.add(g)
            for r in CALLER:
                st.pop(r, None)
            if tg and self.interproc:
                lo = self.liveout.get((f.key, i), set(ARGS)) if (self.use_live and i is not None) else set(ARGS)
                for g in tg:
                    for r, v in self.ret[g.key].items():
                        if r in lo:         # returned register read after this call site
                            st[r] = canon(st.get(r, frozenset()) | v)
            return st

        def tailret(ct, tg=None):
            for g in (self.resolve(f, ct) if ct else tg) or []:
                self.callers[g.key].add(f)
                for r, v in self.ret[g.key].items():
                    if self._join_into(self.ret[f.key], r, v):
                        self.ret_changed.add(f.key)

        def addr_set(st, base, imm, rel):
            """address atoms for imm(base): ('P',c,m) / ('G',k) / ('S',k)"""
            out = set()
            for v in st.get(base, ()):
                if v[0] == 'P':
                    out.add(Pshift(v, imm))
                elif v[0] == 'G':
                    out.add(('G', None if v[1] is None else v[1] + imm))
                elif v[0] == 'S' and base != 'sp':
                    out.add(('S', None if v[1] is None else v[1] + imm))
                elif v[0] == 'H' and rel and rel[0] == 'LO':
                    if v[1] == 'pTxRx':
                        out.add(('G', rel[2] + imm))
                    elif v[1] == 'TxRxCxt':
                        out.add(P(rel[2] + imm, 0))
                    else:
                        out.add(('X',))
                elif v[0] == 'N':
                    if v[1] + imm - PTXRX_ROM == 0:
                        out.add(('G', 0))
                    else:
                        out.add(('X',))
                else:
                    out.add(('X',))
            if base == 'sp':
                out.add(('S', imm))
            if not st.get(base) and base != 'sp':
                out.add(('X',))
            return out

        def transfer(i, st):
            a, mn, o, rel, ct = ins[i]
            p = ops(o)
            st = dict(st)
            new = set()
            if mn in ('li', 'c.li') and len(p) == 2:
                try:
                    new.add(('K', int(p[1], 0)))
                except ValueError:
                    pass
            elif mn in ('lui', 'c.lui') and len(p) == 2:
                if rel and rel[0] == 'HI':
                    new.add(('H', rel[1], rel[2]))
                elif f.unit != 'flash':
                    c = int(p[1], 0) << 12
                    if abs(c - PTXRX_ROM) < 0x1000:
                        new.add(('N', c))
            elif mn in ('addi', 'c.addi', 'mv', 'c.mv', 'addi16sp', 'c.addi4spn') and len(p) in (2, 3):
                src = p[1]
                imm = int(p[2], 0) if len(p) == 3 else 0
                if src == 'sp' and p[0] != 'sp':
                    new.add(('S', imm))
                for v in st.get(src, ()):
                    if v[0] == 'H' and rel and rel[0] == 'LO':
                        if v[1] == 'pTxRx':
                            new.add(('G', rel[2] + imm))
                        elif v[1] == 'TxRxCxt':
                            new.add(P(rel[2] + imm, 0))
                    elif v[0] == 'N' and v[1] + imm == PTXRX_ROM:
                        new.add(('G', 0))
                    elif v[0] == 'N':
                        pass
                    elif v[0] == 'G':
                        new.add(('G', None if v[1] is None else v[1] + imm))
                    elif v[0] == 'P':
                        new.add(Pshift(v, imm))
                    elif v[0] == 'K':
                        new.add(('K', v[1] + imm))
                    elif v[0] == 'I':
                        new.add(('I', math.gcd(v[1], abs(imm))) if imm else v)
                    elif v[0] == 'C' and imm == 0:
                        new.add(v)
                    elif v[0] == 'S' and src != 'sp':
                        new.add(('S', None if v[1] is None else v[1] + imm))
            elif mn in ('slli', 'c.slli') and len(p) == 3:
                k = int(p[2], 0)
                vs = st.get(p[1], ())
                got = False
                for v in vs:
                    if v[0] == 'K':
                        new.add(('K', (v[1] << k) & 0xffffffff)); got = True
                    elif v[0] == 'I':
                        new.add(('I', v[1] << k)); got = True
                    elif v[0] in ('P', 'G', 'S'):
                        new.add(P(0, 1)) if v[0] == 'P' else None
                if not got:
                    new.add(('I', 1 << k))
            elif mn == 'mul' and len(p) == 3:
                x, y = st.get(p[1], ()), st.get(p[2], ())
                kx = [v[1] for v in x if v[0] == 'K']
                ky = [v[1] for v in y if v[0] == 'K']
                if kx and len(kx) == len(x):
                    for c in kx:
                        new |= {('K', c * w[1]) for w in y if w[0] == 'K'} | \
                            {('I', abs(c) * w[1]) for w in y if w[0] == 'I'}
                        if not [w for w in y if w[0] in ('K', 'I')] or any(w[0] not in ('K', 'I') for w in y):
                            new.add(('I', abs(c)) if c else ('K', 0))
                elif ky and len(ky) == len(y):
                    for c in ky:
                        new |= {('K', c * w[1]) for w in x if w[0] == 'K'} | \
                            {('I', abs(c) * w[1]) for w in x if w[0] == 'I'}
                        if not [w for w in x if w[0] in ('K', 'I')] or any(w[0] not in ('K', 'I') for w in x):
                            new.add(('I', abs(c)) if c else ('K', 0))
                if any(v[0] in ('P', 'G') for v in list(x) + list(y)):
                    new.add(P(0, 1))
            elif mn in ('add', 'c.add', 'sub') and len(p) in (2, 3):
                x, y = (p[1], p[2]) if len(p) == 3 else (p[0], p[1])
                X, Y = st.get(x, frozenset()), st.get(y, frozenset())
                for A_, B_, neg in ((X, Y, False), (Y, X, True)):
                    if mn == 'sub' and neg:
                        # integer - pointer: not a pointer into the object
                        if any(v[0] in ('P', 'G') for v in A_):
                            new.add(P(0, 1))
                        continue
                    for v in A_:
                        if v[0] == 'G':
                            new.add(('G', None))
                        elif v[0] == 'P':
                            base_c, m0 = v[1], v[2]
                            ints = [w for w in B_ if w[0] in ('K', 'I')]
                            # --ranges: the integer operand's interval at this instruction bounds the offset
                            iv = self.ranges.get(f, i, y if not neg else x) if self.ranges else None
                            if iv is not None and v[3] is not None:
                                lo, hi = (v[3] - iv[1], v[4] - iv[0]) if mn == 'sub' else (v[3] + iv[0], v[4] + iv[1])
                            else:
                                lo = hi = None
                            if not B_ or len(ints) < len(B_):
                                new.add(P(base_c, 1, lo, hi))
                                if DEBUG and rows is None:
                                    ANY.add((f.name, a))
                            for w in ints:
                                if w[0] == 'K':
                                    new.add(Pshift(v, -w[1] if mn == 'sub' else w[1]))
                                else:
                                    new.add(P(base_c, math.gcd(m0, w[1]), lo, hi))
                        elif v[0] == 'S':
                            new.add(('S', None))
                        elif v[0] == 'C':
                            new.add(v)
                kx = [v for v in X if v[0] in ('K', 'I')]
                ky = [v for v in Y if v[0] in ('K', 'I')]
                if kx and ky and len(kx) == len(X) and len(ky) == len(Y):
                    for v in kx:
                        for w in ky:
                            if v[0] == 'K' and w[0] == 'K':
                                new.add(('K', v[1] - w[1] if mn == 'sub' else v[1] + w[1]))
                            else:
                                g = math.gcd(v[1] if v[0] == 'I' else abs(v[1]), w[1] if w[0] == 'I' else abs(w[1]))
                                new.add(('I', g) if g else ('K', 0))
            elif mn in ('or', 'xor', 'and', 'andi', 'ori', 'xori', 'c.or', 'c.and', 'c.andi', 'c.xor') and p:
                if any(v[0] in ('P', 'G') for r in p[1:] for v in st.get(r, ())):
                    new.add(P(0, 1))
                if any(v[0] == 'C' for r in p[1:] for v in st.get(r, ())):
                    new |= {v for r in p[1:] for v in st.get(r, ()) if v[0] == 'C'}
            elif mn in LOADS and len(p) == 2:
                m = MEM.fullmatch(p[1])
                if m:
                    imm, base = int(m[1], 0), m[2]
                    for ad in addr_set(st, base, imm, rel):
                        if ad[0] == 'S':
                            if mn in WORDLOAD:
                                if ad[1] is None:
                                    for k2, vv in st.items():
                                        if isinstance(k2, int):
                                            new |= {x for x in vv if x[0] in TRK}
                                else:
                                    new |= st.get(ad[1], frozenset())
                        elif ad[0] == 'G':
                            if ad[1] in (0, None) and mn in WORDLOAD:
                                new.add(P(0, 0))
                        elif ad[0] == 'P':
                            c, mm = ad[1], ad[2]
                            if mn in WORDLOAD:
                                if hits(ad, SLOT):
                                    row('%x load888 %s' % (a, fmt({ad})))
                                    new.add(('C', a))
                                for key, vv in self.cells.items():
                                    if ameets(ad, ('P',) + key):
                                        new |= vv
                if mn not in WORDLOAD:
                    new = set()
            if mn in W and len(p) == 2:
                val = trk(st, p[0])
                m = MEM.fullmatch(p[1])
                if not m:
                    return st
                imm, base = int(m[1], 0), m[2]
                ads = addr_set(st, base, imm, rel)
                if any(v[0] == 'S' for v in st.get(p[0], ())) and slots_tracked(st) and \
                        any(x[0] != 'S' for x in ads):
                    row('%x frame-esc frame address stored' % a)
                for ad in ads:
                    if ad[0] == 'S':
                        if ad[1] is None:
                            if val:
                                row('%x frame-esc store to unknown frame slot' % a)
                        elif mn in ('sw', 'c.sw', 'c.swsp') and val and len([x for x in ads if x[0] == 'S']) == 1 \
                                and len(ads) == 1:
                            st[ad[1]] = val
                        elif mn in ('sw', 'c.sw', 'c.swsp') and val:
                            st[ad[1]] = canon(st.get(ad[1], frozenset()) | val)
                        elif len(ads) == 1:
                            st.pop(ad[1] - ad[1] % 4, None)
                    elif ad[0] == 'P' and val:
                        if mn not in ('sw', 'c.sw', 'c.swsp'):
                            row('%x esc-store sub-word %s' % (a, fmt(val)))
                        if not self.use_cells:
                            row('%x cell-store %s at %s' % (a, fmt(val), fmt({ad})))
                            continue
                        key = ad[1:]
                        old = self.cells.get(key, frozenset())
                        nv = canon(old | val)
                        if nv != old:
                            self.cells[key] = nv
                            self.cells_changed = True
                    elif ad[0] == 'G' and val:
                        row('%x store-to-pTxRx+%d %s' % (a, ad[1], fmt(val)))
                    elif ad[0] == 'X' and val:
                        row('%x esc-store %s' % (a, fmt(val)))
                return st
            if mn in ('jalr', 'c.jalr') and ct is None and f.unit != 'flash' and self.is_intra_call(f, i):
                return st                           # an intra-function call (its targets are CFG successors)
            if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
                if ct is None and mn in ('jalr', 'c.jalr'):
                    tgt = p[0] if len(p) == 1 else p[1]
                    mm = MEM.fullmatch(tgt)
                    if mm:
                        tgt = mm[2]
                    cs = sorted('%x' % v[1] for v in st.get(tgt, ()) if v[0] == 'C')
                    if cs:
                        row('%x jalr through load(s) %s' % (a, ','.join(cs)))
                    return do_call(a, st, None, i)
                if ct is None:
                    row('%x esc-unresolved-jal' % a)
                    for r in CALLER:
                        st.pop(r, None)
                    return st
                return do_call(a, st, ct, i)
            if mn in ('jr', 'c.jr') and p and p[0] != 'ra':
                if ct:
                    do_call(a, st, ct)
                    tailret(ct)
                    return st
                if self.jr_kind(f, i) in ('table', 'computed'):
                    return st                       # a jump table: its case blocks are successors (_cfg)
                cs = sorted('%x' % v[1] for v in st.get(p[0], ()) if v[0] == 'C')
                if cs:
                    row('%x jr (tail) through load(s) %s' % (a, ','.join(cs)))
                wt = self.wdev_targets(f, i)
                if wt is not None:
                    do_call(a, st, None, i)
                    tailret(None, wt)
                    return st
                oa = self.osi_args(f, i)
                if oa is not None:
                    hit = ' '.join('%s=%s' % (r, fmt(trk(st, r))) for r in ARGS if r in oa and trk(st, r))
                    if hit:
                        row('%x esc-osi (tail) +%d %s' % (a, self.osi_sites(f)[i], hit))
                elif argrow(st):
                    row('%x esc-ind (tail) %s' % (a, argrow(st)))
                return st
            if mn in ('j', 'c.j') and ct:
                do_call(a, st, ct)
                tailret(ct)
                return st
            if mn == 'ret' or (mn in ('jr', 'c.jr') and p[:1] == ['ra']):
                for r in ('a0', 'a1'):
                    v = trk(st, r)
                    if r == 'a1' and self.use_live and not self.ret_read.get(f.key):
                        continue
                    if DEBUG and r == 'a1' and v and rows is None:
                        ANY.add(('reta1', f.name, a))
                    if v and self._join_into(self.ret[f.key], r, v):
                        self.ret_changed.add(f.key)
                return st
            if mn not in NOWRITE and p:
                st.pop(p[0], None)
                if new:
                    st[p[0]] = canon(new)
                    if DEBUG and p[0] == 'a1' and rows is None and any(v[0] in TRK for v in new):
                        ANY.add(('defa1', f.name, a))
            return st

        IN = [None] * len(ins)
        IN[0] = dict(self.entry[f.key])
        work = [0]
        final = rows
        if RANGES:
            rows = None                          # rows from the fixpoint states only (below)
        while work:
            i = work.pop()
            out = transfer(i, IN[i])
            for s in succ(i):
                if IN[s] is None:
                    IN[s] = dict(out)
                    work.append(s)
                    continue
                ch = False
                for r, v in out.items():
                    if self._join_into(IN[s], r, v):
                        ch = True
                if ch:
                    work.append(s)
        if RANGES and final is not None:
            rows = final
            for i in range(len(ins)):
                if IN[i] is not None:
                    transfer(i, IN[i])

    def run(self):
        if self.want_wdev:
            # optimistic start: only the rows that are not about a register are bad; then liveness and the row
            # filter alternate until the bad set is stable (it only grows, as fewer sites resolve)
            self.wdev_census()
            self.wdev_bad = {key for f, (text, key, filt) in self._wraw if filt is None}
            self.compute_liveness()
            it = 0
            while self.wdev_filter():
                it += 1
                if self.verbose:
                    print('# wdev iteration %d: %d rows, bad %s' % (it, len(self.wdev_crows), sorted(self.wdev_bad, key=str)),
                          file=sys.stderr, flush=True)
                    for r in self.wdev_crows:
                        print('#   %s' % r, file=sys.stderr)
                self.compute_liveness()
            # a jr classified as a slot tail call (no intra-function successor) relies on the table holding only
            # wdev_funcs_init's values: function addresses or NULL, never written elsewhere (R5's first violation)
            for f in self.fns:
                self._cfg(f)
            wm = self.wdev_map()
            badjr = sorted(k for k in self.jr_slot_uses if 'all' in self.wdev_bad or '?' in wm.get(k, {'?'}))
            if badjr:
                raise SystemExit('wdev: jr sites classified as slot tail calls use slots %s whose contents are not '
                                 'only wdev_funcs_init function values; refusing (fail closed)' % badjr)
        elif self.use_live:
            self.compute_liveness()
        if self.ranges is not None:
            self.ranges.prepare()
        rounds = 0
        while True:
            rounds += 1
            self.cells_changed = False
            self.dirty = set(self.fns)
            steps = 0
            while self.dirty:
                f = self.dirty.pop()
                steps += 1
                if self.verbose and steps % 2000 == 0:
                    print('# round %d steps %d dirty %d cells %d' % (rounds, steps, len(self.dirty), len(self.cells)),
                          file=sys.stderr, flush=True)
                self.ret_changed = set()
                self.analyse(f)
                for k in self.ret_changed:
                    self.dirty |= self.callers[k]
                if steps > 100 * len(self.fns) + 10000:
                    raise SystemExit('no fixpoint')
            if not self.cells_changed:
                break
        self.rounds = rounds
        out = {}
        self.ret_changed = set()
        for f in self.fns:
            rows = set()
            self.analyse(f, rows)
            e = {r: v for r, v in self.entry[f.key].items() if v}
            if e:
                rows.add('0 entry %s' % ' '.join('%s=%s' % (r, fmt(v)) for r, v in sorted(e.items())))
            rv = {r: v for r, v in self.ret[f.key].items() if v and (r == 'a0' or self.ret_read.get(f.key) or not self.use_live)}
            if rv and (f.name in self.addr_taken or f.unit != 'flash' or not self.callers[f.key]):
                rows.add('0 ret-ent %s' % ' '.join('%s=%s' % (r, fmt(v)) for r, v in sorted(rv.items())))
            if rows:
                out[f] = rows
        return out


NORETURN = {'abort', '__assert_func'}


def ipara_check(w, skip_any=False):
    """R5 premise 2 (review 85, after its ipara.py): a call kills a2..a7/t0..t6, i.e. no code reads a caller-saved
    register after a call before writing it (GCC -fipa-ra reliance). Returns [(unit, fn, call addr, callee, reg,
    read addr)] over the fixed CFG; a path stops at the next call or a write."""
    CS = ['a2', 'a3', 'a4', 'a5', 'a6', 'a7', 't0', 't1', 't2', 't3', 't4', 't5', 't6']
    hits = []
    for f in w.fns:
        if not f.ins:
            continue
        succ = w._cfg(f)
        if skip_any:                     # paths that use no every-instruction edge of an unclassified jr
            succ = [[] if w.jr_kind(f, k) == 'any' else s_ for k, s_ in enumerate(succ)]
        for i, (a, mn, o, rel, ct) in enumerate(f.ins):
            p = ops(o)
            if not (mn in ('jal', 'c.jal') or (mn in ('jalr', 'c.jalr') and p[:1] not in (['zero'], ['x0']))):
                continue
            if not ct and f.unit != 'flash' and w.is_intra_call(f, i):
                continue
            for r in CS:
                seen, st, found = set(), list(succ[i]), None
                while st and not found:
                    j = st.pop()
                    if j in seen:
                        continue
                    seen.add(j)
                    a2, mn2, o2, rel2, ct2 = f.ins[j]
                    q = ops(o2)
                    qq = q[:-1] if (mn2 in BR or mn2 in ('j', 'c.j')) else q
                    regs = [x for op_ in qq for x in w.REGRE.findall(op_)]
                    dst = None
                    if mn2 in ('jal', 'c.jal', 'jalr', 'c.jalr') and not \
                            (not ct2 and f.unit != 'flash' and w.is_intra_call(f, j)):
                        if mn2 in ('jalr', 'c.jalr') and r in regs[1:] + regs[:1] * (mn2 == 'c.jalr'):
                            found = a2
                        continue
                    if mn2 in W or mn2 in BR or mn2 in NOWRITE:
                        srcs = regs
                    else:
                        srcs, dst = regs[1:], (q[0] if q else None)
                    if r in srcs:
                        found = a2
                        break
                    if dst == r or mn2 == 'ret':
                        continue
                    st.extend(succ[j])
                if found is not None:
                    cn = ct or 'indirect'
                    if ct and ct.startswith('@') and int(ct[1:], 16) in w.rom_by_addr:
                        cn = w.rom_by_addr[int(ct[1:], 16)].name
                    hits.append((f.unit, f.name, a, cn, r, found))
    return hits


def ptrword_check(w, words):
    """R5 premise 3 (review 85): pointer words (pp_wdev_funcs, g_osi_funcs_p) are accessed only as
    lw/sw at their exact offset from lui 0x3fce0. Flow-insensitively per ROM function: an address formed by
    lui 0x3fce0 + addi (or auipc + addi) within 2 KiB below a word, and then used as a base with an offset that
    reaches the word, is a row."""
    rows = []
    for f in w.fns:
        if f.unit == 'flash':
            continue
        hi, formed = {}, defaultdict(set)
        for a, mn, o, rel, ct in f.ins:
            p = ops(o)
            if mn in ('lui', 'c.lui') and len(p) == 2 and imm_of(p[1]) is not None:
                hi[p[0]] = (imm_of(p[1]) << 12) & 0xffffffff
                continue
            if mn == 'auipc' and len(p) == 2 and imm_of(p[1]) is not None:
                hi[p[0]] = (a + (imm_of(p[1]) << 12)) & 0xffffffff
                continue
            if mn in ('addi', 'c.addi') and len(p) == 3 and p[1] in hi and imm_of(p[2]) is not None:
                ad = (hi[p[1]] + imm_of(p[2])) & 0xffffffff
                if any(wd - 2048 < ad <= wd + 3 for wd in words):
                    formed[p[0]].add(ad)
        for a, mn, o, rel, ct in f.ins:
            p = ops(o)
            if (mn in W or mn in LOADS) and len(p) == 2:
                m = MEM.fullmatch(p[1])
                if m and m[2] in formed:
                    for ad in formed[m[2]]:
                        x = (ad + int(m[1], 0)) & 0xffffffff
                        wd_ = 1 if mn in ('sb', 'lb', 'lbu') else 2 if mn in ('sh', 'lh', 'lhu') else 4
                        if any(x <= wd < x + wd_ or wd <= x < wd + 4 for wd in words):
                            rows.append((f.name, a, mn, ad))
    return rows


def globals_shown(rg, elfs):
    """fail closed (review 85): every --global-ranges bound must be shown before any row is computed: its initial
    value in a reset clear range of every --rom-elf-clear ELF (A-ROMBSS; 0 inside the bound) and every
    exact-address store within the bound (Ranges.global_stores). Returns (shown, header lines)."""
    lines = []
    shown = bool(elfs)
    if not shown:
        lines.append('# global-init: no --rom-elf-clear ELF given; initial values NOT-SHOWN')
    for elf in elfs or []:
        cl = rom_clear_ranges(elf)
        for ad, (lo_g, hi_g, wd_g) in sorted(rg.globals.items()):
            hit = [(lo, hi) for lo, hi in cl if lo <= ad and ad + wd_g <= hi]
            ok_ = bool(hit) and lo_g <= 0 <= hi_g
            shown = shown and ok_
            lines.append('# global-init %x in %s: %s' % (ad, os.path.basename(elf), 'cleared at reset [%x, %x) (A-ROMBSS)' %
                                                         hit[0] if ok_ else 'NOT-SHOWN (not in a cleared range, or 0 not in the bound)'))
    for ad, fn, at, v, ok in rg.global_stores():
        shown = shown and ok
        lines.append('# global-store %x %s +%x value %s %s' % (ad, fn, at, v, 'within' if ok else 'NOT-SHOWN'))
    return shown, lines


def rom_clear_ranges(elf):
    """the ROM reset code's clear table (_bss_start.._bss_end, 12-byte entries lo, hi, 0), read as pt-ppbases'
    --rom-init reads it: the ranges A-ROMBSS says are zero when the application starts"""
    import struct
    raw = open(elf, 'rb').read()
    shoff = struct.unpack_from('<I', raw, 32)[0]
    shentsize, shnum = struct.unpack_from('<HH', raw, 46)
    secs = [struct.unpack_from('<10I', raw, shoff + i * shentsize) for i in range(shnum)]
    syms = {}
    for sh in secs:
        if sh[1] == 2:                                   # SHT_SYMTAB
            strtab = secs[sh[6]]
            for k in range(sh[5] // 16):
                nm, val = struct.unpack_from('<II', raw, sh[4] + 16 * k)
                e = raw.index(b'\0', strtab[4] + nm)
                syms[raw[strtab[4] + nm:e].decode()] = val

    def word(a):
        for sh in secs:
            if sh[1] == 1 and sh[3] <= a and a + 4 <= sh[3] + sh[5]:
                return struct.unpack_from('<I', raw, sh[4] + a - sh[3])[0]
        return None
    b0, b1 = syms['_bss_start'], syms['_bss_end']
    assert (b1 - b0) % 12 == 0
    out = []
    for e in range(b0, b1, 12):
        lo, hi, z = word(e), word(e + 4), word(e + 8)
        assert z == 0 and lo <= hi
        if lo < hi:
            out.append((lo, hi))
    return out


def rom_reach(fns, ld_paths, open_rom):
    """ROM bodies that can run in an application (--rom-reach; espnow-ranges 2026-12-22).

    Roots: every address a ROM linker script of the target assigns (esp32c3.rom*.ld: the names flash code and
    ESP-IDF can call or take the address of), and every ROM function start whose address is a word of the ROM
    image or is formed in ROM code (rangeopen.py --rom-out). Closure: direct jal/j targets inside ROM code,
    including targets inside another function (the containing function is added). A ROM body outside the
    closure is entered by nothing in the application: no flash code names it, no data word or formed address
    points at it, and no reachable ROM code calls it."""
    rom = sorted((f for f in fns if f.unit != 'flash'), key=lambda f: f.addr)
    starts = [f.addr for f in rom]
    import bisect

    def containing(t):
        k = bisect.bisect_right(starts, t) - 1
        if k < 0:
            return None
        f = rom[k]
        end = f.ins[-1][0] if f.ins else f.addr
        return f if t <= end + 4 else None

    roots = set(open_rom)
    for ld in ld_paths:
        for line in open(ld):
            m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=\s*(0x[0-9a-fA-F]+)', line)
            if m:
                roots.add(int(m[2], 16))
    seen, work = set(), []
    for t in roots:
        g = containing(t)
        if g is not None and g.key not in seen:
            seen.add(g.key)
            work.append(g)
    nxt = {rom[k].key: rom[k + 1] for k in range(len(rom) - 1)}
    TERM = ('ret', 'j', 'c.j', 'jr', 'c.jr', 'mret')
    xfn = set()
    while work:
        f = work.pop()
        for a, mn, o, rel, ct in f.ins:
            if mn in ('jal', 'c.jal', 'j', 'c.j') or (mn in BR):
                t = target(o)
                if t is None:
                    continue
                g = containing(t)
                if g is not None and t != g.addr and g is not f:
                    xfn.add(('mid', f.name, g.name))
                if g is not None and g.key not in seen:
                    seen.add(g.key)
                    work.append(g)
        # fall-through into the next function (review 85: libgcc's __divsi3 falls into __udivsi3)
        if f.ins and f.ins[-1][1] not in TERM and not (f.ins[-1][1] == 'jalr' and ops(f.ins[-1][2])[:1] in (['zero'], ['x0'])):
            g = nxt.get(f.key)
            if g is not None and g.addr - f.ins[-1][0] <= 4:
                xfn.add(('fall', f.name, g.name))
                if g.key not in seen:
                    seen.add(g.key)
                    work.append(g)
    rom_reach.xfn = sorted(xfn)
    return seen


SELF_TEST = """
x.o:     file format elf32-littleriscv

00000000 <pos>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	lw	a5,888(a5)
   c:	jalr	a5
  10:	ret
00000000 <neg>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	other
   8:	lw	a5,0(a5)
			8: R_RISCV_LO12_I	other
   c:	lw	a5,888(a5)
  10:	jalr	a5
  14:	ret
00000000 <ipass>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a0,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	addi	a0,a0,800
   c:	auipc	ra,0x0
			c: R_RISCV_CALL	icallee
  10:	jalr	ra
  14:	ret
00000000 <icallee>:
   0:	lw	a5,88(a0)
   4:	jalr	a5
   8:	ret
00000000 <spill>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	sw	a5,12(sp)
   c:	auipc	ra,0x0
			c: R_RISCV_CALL	unrelated
  10:	jalr	ra
  14:	lw	a4,12(sp)
  18:	lw	a4,888(a4)
  1c:	jalr	a4
  20:	ret
00000000 <cellw>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	addi	a4,a5,800
   c:	sw	a4,40(a5)
  10:	ret
00000000 <cellr>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	lw	a4,40(a5)
   c:	lw	a4,88(a4)
  10:	jalr	a4
  14:	ret
00000000 <retp>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a0,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	ret
00000000 <useret>:
   0:	auipc	ra,0x0
			0: R_RISCV_CALL	retp
   4:	jalr	ra
   8:	lw	a0,888(a0)
   c:	jalr	a0
  10:	ret
00000000 <dead>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	auipc	ra,0x0
			8: R_RISCV_CALL	killa5
   c:	jalr	ra
  10:	ret
00000000 <killa5>:
   0:	li	a5,0
   2:	lw	a5,888(a5)
   4:	jalr	a5
   6:	ret
00000000 <stride>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a4,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	li	a3,48
   c:	mul	a3,a0,a3
  10:	add	a4,a4,a3
  14:	lw	a5,32(a4)
  18:	jalr	a5
  1c:	lw	a5,40(a4)
  20:	jalr	a5
  24:	ret
00000000 <stridehit>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a4,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	li	a3,48
   c:	mul	a3,a0,a3
  10:	add	a4,a4,a3
  14:	lw	a5,24(a4)
  18:	jalr	a5
  1c:	ret
00000000 <anyidx>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a4,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	add	a4,a4,a0
   c:	lw	a5,0(a4)
  10:	jalr	a5
  14:	ret
00000000 <jallocal>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	j	10 <.L9>
			8: R_RISCV_JAL	.L9
   c:	ret
  10:	lw	a5,888(a5)
  14:	jalr	a5
  18:	ret
00000000 <unrelated>:
   0:	ret
"""


def self_test(interproc=True):
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fh:
        fh.write(SELF_TEST)
    w = World(parse(fh.name, 'flash'), set(), interproc)
    res = {f.name: rows for f, rows in w.run().items()}
    out = {n: sorted(int(r.split()[0], 16) for r in res.get(n, ()) if 'jalr through' in r) for n in
           ('pos', 'neg', 'icallee', 'spill', 'cellr', 'useret', 'killa5', 'stride', 'stridehit', 'anyidx', 'jallocal')}
    return out


# --ranges controls. Without --ranges every one of these is an invoker row (each index is a multiple of 4 that
# the congruence alone cannot bound); with --ranges only the positives and mutants stay rows.
SELF_TEST_RANGES = """
x.o:     file format elf32-littleriscv

00000000 <r_mask>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	andi	a0,a0,15
   c:	slli	a0,a0,0x2
  10:	add	a5,a5,a0
  14:	lw	a4,4(a5)
  18:	jalr	a4
  1c:	ret
00000000 <r_mask_mut>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	andi	a0,a0,255
   c:	slli	a0,a0,0x2
  10:	add	a5,a5,a0
  14:	lw	a4,4(a5)
  18:	jalr	a4
  1c:	ret
00000000 <r_loop>:
   0:	lui	s2,0x0
			0: R_RISCV_HI20	pTxRx
   4:	li	s0,0
   8:	li	s3,4
   c:	lw	a5,0(s2)
			c: R_RISCV_LO12_I	pTxRx
  10:	addi	s1,s0,200
  14:	slli	s1,s1,0x2
  18:	add	a5,a5,s1
  1c:	lw	a0,0(a5)
  20:	jalr	a0
  24:	addi	s0,s0,1
  28:	bne	s0,s3,c <r_loop+0xc>
  2c:	ret
00000000 <r_loop_mut>:
   0:	lui	s2,0x0
			0: R_RISCV_HI20	pTxRx
   4:	li	s0,0
   8:	li	s3,23
   c:	lw	a5,0(s2)
			c: R_RISCV_LO12_I	pTxRx
  10:	addi	s1,s0,200
  14:	slli	s1,s1,0x2
  18:	add	a5,a5,s1
  1c:	lw	a0,0(a5)
  20:	jalr	a0
  24:	addi	s0,s0,1
  28:	bne	s0,s3,c <r_loop_mut+0xc>
  2c:	ret
00000000 <r_guard>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	li	a4,16
   c:	bgeu	a0,a4,20 <r_guard+0x20>
  10:	slli	a0,a0,0x2
  14:	add	a5,a5,a0
  18:	lw	a4,4(a5)
  1c:	jalr	a4
  20:	ret
00000000 <r_guard_mut>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	li	a4,16
   c:	bltu	a0,a4,20 <r_guard_mut+0x20>
  10:	slli	a0,a0,0x2
  14:	add	a5,a5,a0
  18:	lw	a4,4(a5)
  1c:	jalr	a4
  20:	ret
00000000 <r_caller>:
   0:	andi	a0,a1,7
   4:	sw	a0,12(sp)
   8:	auipc	ra,0x0
			8: R_RISCV_CALL	unrelated2
   c:	jalr	ra
  10:	lw	a0,12(sp)
  14:	auipc	ra,0x0
			14: R_RISCV_CALL	r_callee
  18:	jalr	ra
  1c:	auipc	ra,0x0
			1c: R_RISCV_CALL	r_callee_taken
  20:	jalr	ra
  24:	ret
00000000 <r_callee>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	slli	a0,a0,0x2
   c:	add	a5,a5,a0
  10:	lw	a4,4(a5)
  14:	jalr	a4
  18:	ret
00000000 <r_callee_taken>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	slli	a0,a0,0x2
   c:	add	a5,a5,a0
  10:	lw	a4,4(a5)
  14:	jalr	a4
  18:	ret
00000000 <r_taker>:
   0:	lui	a0,0x0
			0: R_RISCV_HI20	r_callee_taken
   4:	addi	a0,a0,0
			4: R_RISCV_LO12_I	r_callee_taken
   8:	ret
00000000 <r_tail_w>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	addi	a4,a5,820
   c:	sw	a4,824(a5)
  10:	ret
00000000 <r_tail_r>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	lw	s1,824(a5)
   c:	sw	a0,0(s1)
  10:	lw	a3,4(s1)
  14:	jalr	a3
  18:	lw	a3,68(s1)
  1c:	jalr	a3
  20:	ret
00000000 <unrelated2>:
   0:	ret
"""
RANGE_FNS = ('r_mask', 'r_mask_mut', 'r_loop', 'r_loop_mut', 'r_guard', 'r_guard_mut', 'r_callee', 'r_callee_taken',
             'r_tail_r')
RANGE_WANT = {'r_mask': [], 'r_mask_mut': [0x18], 'r_loop': [], 'r_loop_mut': [0x20], 'r_guard': [],
              'r_guard_mut': [0x1c], 'r_callee': [], 'r_callee_taken': [0x14], 'r_tail_r': [0x1c]}


def self_test_ranges(ranges=True):
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fh:
        fh.write(SELF_TEST_RANGES)
    global RANGES
    w = World(parse(fh.name, 'flash'), set(), True)
    RANGES = ranges
    if ranges:
        w.ranges = Ranges(w, set(), set())
        w.fix_target_use = True
    try:
        res = {f.name: rows for f, rows in w.run().items()}
    finally:
        RANGES = False
    return {n: sorted(int(r.split()[0], 16) for r in res.get(n, ()) if 'jalr through' in r) for n in RANGE_FNS}


# --wdev-slots controls: wdev_funcs_init stores cb_idx at slot 4 and cb_mut at slot 8; ROM rcall calls slot 4 with
# a0 = 3 (P+16: no row, and the slot value left in a5 is not read by cb_idx); rcall2 calls slot 8 with a0 = 3 too,
# but rleak stores slot 8's value to memory, so slot 8 is bad, cb_mut stays open and keeps its row.
SELF_TEST_WDEV_FLASH = """
x.o:     file format elf32-littleriscv

00000000 <wdev_funcs_init>:
   0:	auipc	ra,0x0
			0: R_RISCV_CALL	alloc_stub
   4:	jalr	ra
   8:	lui	a4,0x0
			8: R_RISCV_HI20	pp_wdev_funcs
   c:	sw	a0,0(a4)
			c: R_RISCV_LO12_S	pp_wdev_funcs
  10:	lui	a5,0x0
			10: R_RISCV_HI20	cb_idx
  14:	mv	a5,a5
			14: R_RISCV_LO12_I	cb_idx
  18:	sw	a5,4(a0)
  1c:	lui	a5,0x0
			1c: R_RISCV_HI20	cb_mut
  20:	mv	a5,a5
			20: R_RISCV_LO12_I	cb_mut
  24:	sw	a5,8(a0)
  28:	ret
00000000 <cb_idx>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	slli	a0,a0,0x2
   c:	add	a5,a5,a0
  10:	lw	a4,4(a5)
  14:	jalr	a4
  18:	ret
00000000 <cb_mut>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	slli	a0,a0,0x2
   c:	add	a5,a5,a0
  10:	lw	a4,4(a5)
  14:	jalr	a4
  18:	ret
00000000 <alloc_stub>:
   0:	ret
"""
SELF_TEST_WDEV_ROM = """
40000000 <rcall>:
40000000:	lui	a5,0x3fce0
40000004:	lw	a5,-1704(a5)
40000008:	lw	a5,4(a5)
4000000c:	li	a0,3
40000010:	jalr	a5
40000014:	ret
40000020 <rcall2>:
40000020:	lui	a5,0x3fce0
40000024:	lw	a5,-1704(a5)
40000028:	lw	a5,8(a5)
4000002c:	li	a0,3
40000030:	jalr	a5
40000034:	ret
40000040 <rleak>:
40000040:	lui	a5,0x3fce0
40000044:	lw	a5,-1704(a5)
40000048:	lw	a5,8(a5)
4000004c:	sw	a5,0(a1)
40000050:	ret
"""


def self_test_wdev():
    import tempfile
    global RANGES
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fh:
        fh.write(SELF_TEST_WDEV_FLASH)
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fr:
        fr.write(SELF_TEST_WDEV_ROM)
    w = World(parse(fh.name, 'flash') + parse(fr.name, 'rom'), set(), True)
    RANGES = True
    w.ranges = Ranges(w, set(), set())
    w.fix_target_use = True
    w.want_wdev = True
    try:
        res = {f.name: rows for f, rows in w.run().items()}
    finally:
        RANGES = False
    out = {n: sorted(int(r.split()[0], 16) for r in res.get(n, ()) if 'jalr through' in r) for n in ('cb_idx', 'cb_mut')}
    return out, sorted(w.wdev_bad, key=str), sorted(w.ranges.slot_closed)


# --rom-reach controls: rr_root is named by a linker script, calls rr_callee, and jumps into the middle of
# rr_mid; rr_word's address is a data word; rr_dead is referenced by nothing and must be dropped.
SELF_TEST_REACH = """
40000000 <rr_root>:
40000000:	jal	40000010 <rr_callee>
40000004:	j	40000024 <rr_mid+0x4>
40000010 <rr_callee>:
40000010:	ret
40000020 <rr_mid>:
40000020:	nop
40000024:	ret
40000030 <rr_word>:
40000030:	ret
40000040 <rr_dead>:
40000040:	jal	40000010 <rr_callee>
40000044:	ret
40000050 <rr_fall>:
40000050:	addi	a0,a0,1
40000054 <rr_next>:
40000054:	ret
"""


def self_test_reach():
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fr:
        fr.write(SELF_TEST_REACH)
    with tempfile.NamedTemporaryFile('w', suffix='.ld', delete=False) as fl:
        fl.write('rr_root = 0x40000000;\n')
    rf = parse(fr.name, 'rom')
    keep = rom_reach(rf, [fl.name], {0x40000030, 0x40000050})
    return sorted(f.name for f in rf if f.key in keep)


# review-85 controls.
# JT: ROM jt_sw dispatches through a local jump table (lui/addi base, add, lw, jr) to two case blocks: case 0 stores
# slot 8's value to memory (so slot 8 must be bad), case 1 calls slot 4 with a0 = 221 (so jt_cb's entry interval
# must include 221 and its load reaches +888). jt_rcall calls slot 4 with a0 = 3 outside any switch. With the old
# rule (an indirect jr is an exit) slot 8 is good and jt_cb has no row.
# Slot tail: jt_tail ends in a jr through slot 4's value (a tail call: no intra-function successor).
# R4: jt_null calls NULL-only slot 12 behind a beqz on the value (resolved to no callee); jt_null_mut has no test.
SELF_TEST_R85_FLASH = """
x.o:     file format elf32-littleriscv

00000000 <wdev_funcs_init>:
   0:	auipc	ra,0x0
			0: R_RISCV_CALL	alloc_stub
   4:	jalr	ra
   8:	lui	a4,0x0
			8: R_RISCV_HI20	pp_wdev_funcs
   c:	sw	a0,0(a4)
			c: R_RISCV_LO12_S	pp_wdev_funcs
  10:	lui	a5,0x0
			10: R_RISCV_HI20	jt_cb
  14:	mv	a5,a5
			14: R_RISCV_LO12_I	jt_cb
  18:	sw	a5,4(a0)
  1c:	lui	a5,0x0
			1c: R_RISCV_HI20	jt_cb8
  20:	mv	a5,a5
			20: R_RISCV_LO12_I	jt_cb8
  24:	sw	a5,8(a0)
  28:	sw	zero,12(a0)
  2c:	ret
00000000 <jt_cb>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	slli	a0,a0,0x2
   c:	add	a5,a5,a0
  10:	lw	a4,4(a5)
  14:	jalr	a4
  18:	ret
00000000 <jt_cb8>:
   0:	ret
00000000 <alloc_stub>:
   0:	ret
00000000 <r_div>:
   0:	li	a5,5
   4:	andi	a4,a0,3
   8:	divu	a3,a5,a4
   c:	ret
00000000 <r_glob>:
   0:	ret
"""
SELF_TEST_R85_ROM = """
40000100 <jt_sw>:
40000100:	lui	a4,0x40000
40000104:	addi	a4,a4,512
40000108:	slli	a5,a0,0x2
4000010c:	add	a5,a5,a4
40000110:	lw	a5,0(a5)
40000114:	jr	a5
40000118:	ret
4000011c:	lui	a5,0x3fce0
40000120:	lw	a5,-1704(a5)
40000124:	lw	a5,8(a5)
40000128:	sw	a5,0(a1)
4000012c:	ret
40000130:	lui	a5,0x3fce0
40000134:	lw	a5,-1704(a5)
40000138:	lw	a5,4(a5)
4000013c:	li	a0,221
40000140:	jalr	a5
40000144:	ret
40000150 <jt_rcall>:
40000150:	lui	a5,0x3fce0
40000154:	lw	a5,-1704(a5)
40000158:	lw	a5,4(a5)
4000015c:	li	a0,3
40000160:	jalr	a5
40000164:	ret
40000170 <jt_tail>:
40000170:	lui	a5,0x3fce0
40000174:	lw	a5,-1704(a5)
40000178:	lw	a5,8(a5)
4000017c:	jr	a5
40000180:	ret
40000190 <jt_null>:
40000190:	lui	a5,0x3fce0
40000194:	lw	a5,-1704(a5)
40000198:	lw	a4,12(a5)
4000019c:	li	a5,0
400001a0:	beqz	a4,400001a8 <jt_null+0x18>
400001a4:	jalr	a4
400001a8:	ret
400001d0 <g_rd>:
400001d0:	lui	a5,0x3fcdf
400001d4:	lbu	a0,764(a5)
400001d8:	lw	a1,764(a5)
400001dc:	ret
"""
R85_WANT = {
    'jt table': {'jt_cb': [0x14], 'bad': [8], 'kinds': {'jt_sw': ['table'], 'jt_tail': ['slot']}},
    'jt every-instruction (no ELF)': {'jt_cb': [0x14], 'bad': [8], 'kinds': {'jt_sw': ['any'], 'jt_tail': ['slot']}},
    'jt old rule (mutant)': {'jt_cb': [], 'bad': [], 'kinds': {'jt_sw': ['table'], 'jt_tail': ['slot']}},
    'R4 guarded': [], 'R4 unguarded': (None, [8]),
    'divu by [0,3]': None, 'canon I(0)': [('I', 0)],
    'global lbu': (0, 1), 'global lw': None,
    'global stores': [(0x3fcdf2fc, 'g_wr', 0x40000204, (1, 1), True), (0x3fcdf2fc, 'g_wr', 0x40000208, (0, 9), False),
                      (0x3fcdf2fc, 'g_wr', 0x4000020c, (0, 0), True), (0x3fcdf2fc, 'g_wr', 0x40000210, (1, 1), False)],
    'no global-init ELF': False,
    'computed jump': ('computed', [0x40000318, 0x4000031a, 0x4000031c]),
    'computed jump, guard removed (mutant)': ('any', None),
    'computed jump, stride mutant (review 93)': ('any', None),
    'computed call (memset-like), pinned': [('computed', [0x40000430, 0x40000434, 0x40000438, 0x4000043c]),
                                            ('intracall', [0x40000430, 0x40000434, 0x40000438])],
    'computed call (memset-like), not pinned': [('any', None)],
    'computed call (memset-like), pin interval differs': [('any', None)],
    'tail-merged slot call': {'jt_cb': []}, 'tail-merged slot call, one slot (mutant)': {'jt_cb': [0x14]},
    'flash label not at an instruction start': 'refused',
    'flash labels': ({'fl_sw': ['labels'], 'fl_tail': ['labels']}, {'fl_sw': [0x1c]}, [[4]]),
    'flash labels, label set empty (mutant)': ({'fl_sw': ['labels'], 'fl_tail': ['labels']}, {'fl_sw': []}, [[]]),
    'flash no labels file': ({'fl_sw': ['any'], 'fl_tail': ['any']}, {'fl_sw': [0x1c]}, [[0, 1, 2, 3, 4, 5, 6, 7, 8]]),
}


class _FakeImg:
    def __init__(self, words):
        self.w = words

    def read_word(self, a):
        return self.w.get(a)


def self_test_r85():
    import tempfile
    global RANGES
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fh:
        fh.write(SELF_TEST_R85_FLASH)
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fr:
        fr.write(SELF_TEST_R85_ROM)
    out = {}
    for tag, img, mut in (('jt table', True, False), ('jt every-instruction (no ELF)', False, False),
                          ('jt old rule (mutant)', True, True)):
        w = World(parse(fh.name, 'flash') + parse(fr.name, 'rom'), set(), True)
        if img:
            w.rom_img = _FakeImg({0x40000200: 0x4000011c, 0x40000204: 0x40000130, 0x40000208: 0x50000000})
        w.jr_exit_mutant = mut
        RANGES = True
        w.ranges = Ranges(w, set(), set())
        w.fix_target_use = True
        w.want_wdev = True
        try:
            res = {f.name: rows for f, rows in w.run().items()}
        finally:
            RANGES = False
        kinds = {}
        for f in w.fns:
            k = [c[0] for i, c in sorted(w._jrclass(f).items())]
            if k:
                kinds[f.name] = k
        out[tag] = {'jt_cb': sorted(int(r.split()[0], 16) for r in res.get('jt_cb', ()) if 'jalr through' in r),
                    'bad': sorted(w.wdev_bad, key=str), 'kinds': kinds}
        if tag == 'jt table':
            fn = {f.name: f for f in w.fns}
            out['R4 guarded'] = w.wdev_targets(fn['jt_null'], 5)
    # R4 mutant: the same site without the NULL test stays unresolved (and so marks slot 12 bad)
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fm:
        fm.write(SELF_TEST_R85_ROM.replace('400001a0:\tbeqz\ta4,400001a8 <jt_null+0x18>', '400001a0:\tnop'))
    w = World(parse(fh.name, 'flash') + parse(fm.name, 'rom'), set(), True)
    w.rom_img = _FakeImg({0x40000200: 0x4000011c, 0x40000204: 0x40000130, 0x40000208: 0x50000000})
    RANGES = True
    w.ranges = Ranges(w, set(), set())
    w.fix_target_use = True
    w.want_wdev = True
    try:
        w.run()
    finally:
        RANGES = False
    out['R4 unguarded'] = (w.wdev_targets([g for g in w.fns if g.name == 'jt_null'][0], 5), sorted(w.wdev_bad, key=str))
    # divu by an interval containing 0 (RISC-V: 0xffffffff)
    w = World(parse(fh.name, 'flash'), set(), True)
    r = Ranges(w, set(), set())
    f = [g for g in w.fns if g.name == 'r_div'][0]
    out['divu by [0,3]'] = r.run(f, {})[3].get('a3')
    out['canon I(0)'] = sorted(canon({('I', 0), ('K', 0)}))
    # --global-ranges width: a byte lemma bounds lbu, not lw
    w = World(parse(fr.name, 'rom'), set(), True)
    r = Ranges(w, set(), set())
    r.globals = {0x3fcdf2fc: (0, 1, 1)}
    f = [g for g in w.fns if g.name == 'g_rd'][0]
    IN = r.run(f, {})
    out['global lbu'], out['global lw'] = IN[3].get('a0'), IN[3].get('a1')
    # global_stores: exact-width in-range store, out-of-range store, wider zero store, misaligned store
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fg:
        fg.write("""
40000200 <g_wr>:
40000200:	lui	a5,0x3fcdf
40000204:	sb	s2,764(a5)
40000208:	sb	s3,764(a5)
4000020c:	sw	zero,764(a5)
40000210:	sh	s2,763(a5)
40000214:	ret
""")
    w = World(parse(fg.name, 'rom'), set(), True)
    r = Ranges(w, set(), set())
    r.globals = {0x3fcdf2fc: (0, 1, 1)}
    f = w.fns[0]
    orig = r.run

    def run2(g, entry):
        return orig(g, {'s2': (1, 1), 's3': (0, 9)})
    r.run = run2
    out['global stores'] = r.global_stores()
    r.run = orig
    out['no global-init ELF'] = globals_shown(r, [])[0]
    # computed jump (ROM): target = auipc + 2 * (2 - a2) + 8 with a2 <= 2 guarded, into 2-byte instructions (every
    # even address in the interval is an instruction start). Mutants: the guard dropped (unbounded interval), and
    # review 93's stride mutant (the same shift into 4-byte stores: 0x4000031a is inside a store, so the interval
    # alone does not give the targets; the jr keeps every instruction).
    cj = """
40000300 <cj>:
40000300:	li	t1,2
40000304:	bgeu	t1,a2,4000030c <cj+0xc>
40000308:	ret
4000030c:	sub	a3,t1,a2
4000030e:	slli	a3,a3,0x1
40000310:	auipc	t0,0x0
40000314:	add	a3,a3,t0
40000316:	jr	8(a3)
40000318:	mv	a5,a1
4000031a:	mv	a5,a1
4000031c:	mv	a5,a1
4000031e:	ret
"""
    cjs = cj.replace('40000318:\tmv\ta5,a1\n4000031a:\tmv\ta5,a1\n4000031c:\tmv\ta5,a1\n4000031e:\tret',
                     '40000318:\tsb\ta1,2(a4)\n4000031c:\tsb\ta1,1(a4)\n40000320:\tsb\ta1,0(a4)\n40000324:\tret')
    assert cjs != cj
    for tag, txt in (('computed jump', cj), ('computed jump, guard removed (mutant)',
                                            cj.replace('40000304:\tbgeu\tt1,a2,4000030c <cj+0xc>', '40000304:\tnop')),
                     ('computed jump, stride mutant (review 93)', cjs)):
        with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fc:
            fc.write(txt)
        w = World(parse(fc.name, 'rom'), set(), True)
        f = w.fns[0]
        kind, ex = w._jrclass(f)[[i for i, x in enumerate(f.ins) if x[1] == 'jr'][0]]
        out[tag] = (kind, None if ex is None else [f.ins[j][0] for j in ex])
    # computed call (like ROM memset): a jalr into the function's own stores, which return with ret; the jalr must
    # not clobber t1, or the computed jr's guard is lost
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fc:
        fc.write("""
40000400 <ms>:
40000400:	li	t1,3
40000404:	mv	a4,a0
40000408:	bgeu	t1,a2,4000041c <ms+0x1c>
4000040c:	andi	a5,a4,3
40000410:	bnez	a5,40000440 <ms+0x40>
40000414:	ret
40000418:	nop
4000041c:	sub	a3,t1,a2
40000420:	slli	a3,a3,0x2
40000424:	auipc	t0,0x0
40000428:	add	a3,a3,t0
4000042c:	jr	12(a3)
40000430:	sb	a1,2(a4)
40000434:	sb	a1,1(a4)
40000438:	sb	a1,0(a4)
4000043c:	ret
40000440:	slli	a3,a5,0x2
40000444:	auipc	t0,0x0
40000448:	add	a3,a3,t0
4000044c:	mv	t0,ra
40000450:	jalr	-24(a3)
40000454:	mv	ra,t0
40000458:	addi	a5,a5,-4
4000045c:	sub	a4,a4,a5
40000460:	add	a2,a2,a5
40000464:	bgeu	t1,a2,4000041c <ms+0x1c>
40000468:	ret
""")
    # 4-byte stores with stride 4: accepted only through a pin (as ROM memset's two sites); without it both fall back
    for tag, pins in (('computed call (memset-like), pinned', {('ms', 0x2c): (4, 0x30, 0x3c), ('ms', 0x50): (4, 0x30, 0x38)}),
                      ('computed call (memset-like), not pinned', {}),
                      ('computed call (memset-like), pin interval differs', {('ms', 0x2c): (4, 0x30, 0x38)})):
        saved = dict(COMPUTED_PINS)
        COMPUTED_PINS.clear()
        COMPUTED_PINS.update(pins)
        try:
            w = World(parse(fc.name, 'rom'), set(), True)
            f = w.fns[0]
            out[tag] = [(k, None if ex is None else [f.ins[j][0] for j in ex]) for i, (k, ex) in sorted(w._jrclass(f).items())]
        finally:
            COMPUTED_PINS.clear()
            COMPUTED_PINS.update(saved)
    # tail-merged slot call: two paths load slots 4 and 8 and jump to one jalr; slot 4's callee indexes P by a0,
    # which is 3 on its own path and 221 on slot 8's. Per-edge entry states: no row. Mutant: both paths load slot 4.
    tm = """
40000500 <tm>:
40000500:	lui	a5,0x3fce0
40000504:	lw	a5,-1704(a5)
40000508:	bnez	a1,40000518 <tm+0x18>
4000050c:	lw	t1,4(a5)
40000510:	li	a0,3
40000514:	j	40000520 <tm+0x20>
40000518:	lw	t1,8(a5)
4000051c:	li	a0,221
40000520:	jalr	t1
40000524:	ret
"""
    for tag, txt in (('tail-merged slot call', tm),
                     ('tail-merged slot call, one slot (mutant)', tm.replace('lw\tt1,8(a5)', 'lw\tt1,4(a5)'))):
        with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fc:
            fc.write(txt)
        w = World(parse(fh.name, 'flash') + parse(fc.name, 'rom'), set(), True)
        RANGES = True
        w.ranges = Ranges(w, set(), set())
        w.fix_target_use = True
        w.want_wdev = True
        try:
            res = {f.name: rows for f, rows in w.run().items()}
        finally:
            RANGES = False
        out[tag] = {'jt_cb': sorted(int(r.split()[0], 16) for r in res.get('jt_cb', ()) if 'jalr through' in r)}
    # --flash-labels: fl_sw's jr reaches the case block at +0x10 only through the label a relocation forms (the
    # table word); fl_tail has no formed label, so its jr has no intra-function successor
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fl:
        fl.write("""
y.o:     file format elf32-littleriscv


Disassembly of section .text.fl_sw:

00000000 <fl_sw>:
   0:	lw	a5,0(a0)
   4:	jr	a5
   8:	ret
   c:	ret
  10:	lui	a5,0x0
			10: R_RISCV_HI20	pTxRx
  14:	lw	a5,0(a5)
			14: R_RISCV_LO12_I	pTxRx
  18:	lw	a5,888(a5)
  1c:	jalr	a5
  20:	ret

Disassembly of section .text.fl_tail:

00000000 <fl_tail>:
   0:	lw	a5,0(a0)
   4:	jr	a5
""")
    for tag, labs in (('flash labels', {('y.o', '.text.fl_sw'): {0x10}}),
                      ('flash labels, label set empty (mutant)', {}), ('flash no labels file', None)):
        w = World(parse(fl.name, 'flash'), set(), True)
        w.flash_labels = None if labs is None else defaultdict(set, labs)
        res = {f.name: rows for f, rows in w.run().items()}
        kinds = {f.name: [c[0] for i, c in sorted(w._jrclass(f).items())] for f in w.fns}
        sw = [f for f in w.fns if f.name == 'fl_sw'][0]
        out[tag] = (kinds, {'fl_sw': sorted(int(r.split()[0], 16) for r in res.get('fl_sw', ()) if 'jalr through' in r)},
                    [w._cfg(sw)[1]])
    # review 93: a label that is not an instruction start is refused, not dropped
    w = World(parse(fl.name, 'flash'), set(), True)
    w.flash_labels = defaultdict(set, {('y.o', '.text.fl_sw'): {0x12}})
    try:
        w._cfg([f for f in w.fns if f.name == 'fl_sw'][0])
        out['flash label not at an instruction start'] = 'accepted'
    except SystemExit:
        out['flash label not at an instruction start'] = 'refused'
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--flash', nargs='*', default=[])
    ap.add_argument('--rom', default=None)
    ap.add_argument('--rom-ld', nargs='*', default=[])
    ap.add_argument('--no-interproc', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--verbose', action='store_true')
    ap.add_argument('--osi-arity', default=None, help='proofs2/osi_arity.txt: OS-adapter slot offsets and argument counts')
    ap.add_argument('--ret64', default=None, help='names declared in ESP-IDF with a 64-bit return (outside callers read a1)')
    ap.add_argument('--no-liveness', action='store_true', help='control: pass every a-register and every returned register')
    ap.add_argument('--no-cells', action='store_true', help='report stores into the object as cell-store rows instead of following them')
    ap.add_argument('--ranges', action='store_true', help='integer intervals bound the offsets of P atoms (Ranges)')
    ap.add_argument('--open-names', default=None, help='names entered from outside the listings (rangeopen.py)')
    ap.add_argument('--open-rom', default=None, help='ROM function addresses whose address is taken (rangeopen.py)')
    ap.add_argument('--range-depth', type=int, default=10)
    ap.add_argument('--global-ranges', default=None, help='lines "ADDR LO HI": ROM data words whose value is proved '
                    'in [LO, HI] (a byte or word load from that exact address is bounded)')
    ap.add_argument('--wdev-slots', action='store_true', help='resolve pp_wdev_funcs slot calls (census rows printed)')
    ap.add_argument('--rom-elf-clear', nargs='*', default=None, help='ROM ELF: report whether each --global-ranges address '
                    'lies in the reset clear table')
    ap.add_argument('--wifi-log-fixed', action='store_true', help="wifi_log reads a0..a3 only (livein.py's rule)")
    ap.add_argument('--rom-elf', default=None, help='the ROM ELF of --rom: jump tables are read by romjr\'s rule '
                    '(without it every ROM indirect jr that is not a slot tail call gets every instruction as successor)')
    ap.add_argument('--flash-labels', default=None, help="rangeopen.py --labels-out: a flash indirect jr gets its "
                    "function's relocation-formed labels as intra-function successors (else every instruction)")
    ap.add_argument('--elf-text', default=None, help='nm -n output of a linked application ELF: each never-run '
                    'name is reported as linked as text (T/t) or not (R2a/R2b cross-check)')
    ap.add_argument('--rom-reach', nargs='*', default=None, help='every esp32c3.rom*.ld: analyse only reachable ROM bodies '
                    '(needs --open-rom)')
    a = ap.parse_args()
    if a.self_test:
        on, off = self_test(True), self_test(False)
        # stride: 32+48k and 40+48k never meet 888 (856 and 848 are not multiples of 48);
        # stridehit: 24+48k does (864 = 48*18), so it must be an invoker row.
        want = {'pos': [0xc], 'neg': [], 'icallee': [4], 'spill': [0x1c], 'cellr': [0x10], 'useret': [0xc],
                'killa5': [], 'stride': [], 'stridehit': [0x18], 'anyidx': [0x10], 'jallocal': [0x14]}
        ok = on == want and off['icallee'] == [] and off['useret'] == [] and off['spill'] == [0x1c]
        print('self-test', 'pass' if ok else 'FAIL', 'interproc', on, 'no-interproc', off)
        rn, r0 = self_test_ranges(True), self_test_ranges(False)
        # without --ranges every control is a row (r_tail_r: offsets 4 and 68 from the cell P+820 are exact, so only 68)
        want0 = {n: v if n == 'r_tail_r' else ([0x18] if n.startswith('r_mask') else [0x20] if n.startswith('r_loop') else
                                                [0x1c] if n.startswith('r_guard') else [0x14]) for n, v in RANGE_WANT.items()}
        ok2 = rn == RANGE_WANT and r0 == want0
        print('self-test ranges', 'pass' if ok2 else 'FAIL', 'ranges', rn, 'no-ranges', r0)
        wd = self_test_wdev()
        ok3 = wd == ({'cb_idx': [], 'cb_mut': [0x14]}, [8], ['cb_idx'])
        print('self-test wdev', 'pass' if ok3 else 'FAIL', wd)
        rr = self_test_reach()
        ok4 = rr == ['rr_callee', 'rr_fall', 'rr_mid', 'rr_next', 'rr_root', 'rr_word']
        print('self-test rom-reach', 'pass' if ok4 else 'FAIL', rr)
        r85 = self_test_r85()
        ok5 = r85 == R85_WANT
        print('self-test review-85', 'pass' if ok5 else 'FAIL', r85)
        if not ok5:
            for k in sorted(R85_WANT):
                if r85.get(k) != R85_WANT[k]:
                    print('  %s: got %r want %r' % (k, r85.get(k), R85_WANT[k]))
        return 0 if ok and ok2 and ok3 and ok4 and ok5 else 1
    fns = []
    for p in a.flash:
        fns += parse(p, 'flash')
    if a.rom:
        rf = parse(a.rom, 'rom')
        if a.rom_reach:
            orom = {int(x.split()[0], 16) for x in open(a.open_rom) if x.strip() and not x.startswith('#')}
            keep = rom_reach(rf, a.rom_reach, orom)
            print('# rom-reach: %d of %d ROM functions reachable' % (len(keep), len(rf)))
            print('# rom-reach cross-function transfers (mid-function targets and fall-through): %s' %
                  ' '.join('%s:%s>%s' % x for x in rom_reach.xfn))
            rf = [f for f in rf if f.key in keep]
        fns += rf
    bound = set()
    for ld in a.rom_ld:
        for line in open(ld):
            m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=\s*0x', line)
            if m:
                bound.add(m[1])
    w = World(fns, bound, not a.no_interproc)
    if a.rom_elf:
        w.rom_img = RomImage(a.rom_elf)
    if a.flash_labels:
        w.flash_labels = defaultdict(set)
        for x in open(a.flash_labels):
            if x.strip() and not x.startswith('#'):
                mem, sn, off = x.split()
                w.flash_labels[(mem, sn)].add(int(off, 16))
    w.verbose = a.verbose
    w.use_cells = not a.no_cells
    w.use_live = not a.no_liveness
    if a.osi_arity:
        for x in open(a.osi_arity):
            if x.strip() and not x.startswith('#'):
                k_, nm_, n_, v_ = x.split()
                w.osi_arity[int(k_)] = (int(n_), v_ == 'True')
    if a.ret64:
        w.ret64 = {x.split()[0] for x in open(a.ret64) if x.strip() and not x.startswith('#')}
    global RANGES
    RANGES = a.ranges
    if a.ranges:
        on_ = {x.split()[0] for x in open(a.open_names) if x.strip() and not x.startswith('#')} if a.open_names else set()
        orom = {int(x.split()[0], 16) for x in open(a.open_rom) if x.strip() and not x.startswith('#')} if a.open_rom else set()
        w.ranges = Ranges(w, on_, orom, a.range_depth)
        w.fix_target_use = True
        if a.global_ranges:
            for x in open(a.global_ranges):
                if x.strip() and not x.startswith('#'):
                    fl = x.split()
                    if len(fl) < 4 or fl[3] not in ('1', '2', '4'):
                        raise SystemExit('--global-ranges: each line needs ADDR LO HI WIDTH (bytes 1, 2 or 4): %r' % x)
                    w.ranges.globals[int(fl[0], 16)] = (int(fl[1]), int(fl[2]), int(fl[3]))
    w.want_wdev = a.wdev_slots
    w.wifi_log_fixed = a.wifi_log_fixed
    for ld in a.rom_ld:
        for line in open(ld):
            m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=\s*(0x[0-9a-fA-F]+)', line)
            if m:
                w.romaddr[m[1]] = int(m[2], 16)
    if a.ranges and w.ranges.globals:
        shown, lines = globals_shown(w.ranges, a.rom_elf_clear)
        print('\n'.join(lines))
        if not shown:
            print('# global-ranges: an assumed bound is NOT-SHOWN; refusing to compute rows')
            return 2
    res = w.run()
    if a.wdev_slots:
        wm = w.wdev_map()
        print('# wdev: %d slots from wdev_funcs_init (%d init rows); %d census rows after liveness; bad slots %s; '
              '%d slot sites (%d exact)' % (len(wm), len(w.wdev_rows), len(w.wdev_crows), sorted(w.wdev_bad, key=str),
                                           sum(len(w.wdev_sites(f)) for f in fns),
                                           sum(1 for f in fns for v in w.wdev_sites(f).values() if v[1])))
        for r in w.wdev_crows:
            print('# wdev-row %s' % r)
        if w.ranges is not None:
            print('# wdev: %d names closed by the slot census' % len(w.ranges.slot_closed))
    jk = defaultdict(int)
    for f in fns:
        for i, (kind, x) in w._jrclass(f).items():
            jk['%s %s' % (f.unit, kind)] += 1
    print('# indirect jr (not ra, no relocation): %s; jump tables read: %s' % (
        dict(sorted(jk.items())), 'romjr rule on %s' % os.path.basename(a.rom_elf) if a.rom_elf else 'none'))
    if a.wdev_slots:
        hits = ipara_check(w)
        tight = set(ipara_check(w, True))
        # noreturn: abort, __assert_func, and calls made inside __assert_func (its hook; it does not return);
        # libgcc: __umodsi3/__modsi3 call __udivsi3 with the return address in t0, which __udivsi3 keeps
        nr = [h for h in hits if h in tight and (h[3] in NORETURN or h[1] == '__assert_func')]
        lg = [h for h in hits if h in tight and h[1] in ('__umodsi3', '__modsi3') and h[3] == '__udivsi3' and h[4] == 't0']
        other = [h for h in hits if h in tight and h not in nr and h not in lg]
        print('# ipa-ra check: %d reads of a caller-saved register after a call; %d of them only through every-instruction '
              'edges of unclassified jrs; after noreturn calls (%s, inside __assert_func): %d; libgcc t0 link (__umodsi3, '
              '__modsi3 -> __udivsi3): %d; other: %d %s' % (
                  len(hits), sum(1 for h in hits if h not in tight), ', '.join(sorted(NORETURN)), len(nr), len(lg),
                  len(other), ' '.join('%s:%s+%x>%s:%s@%x' % (h[0], h[1], h[2], h[3], h[4], h[5]) for h in other)))
        pw = ptrword_check(w, (World.WDEV_ROM, World.OSI_ROM))
        print('# pointer-word check (pp_wdev_funcs, g_osi_funcs_p reached through a formed base): %d %s' % (
            len(pw), ' '.join('%s+%x' % (r[0], r[1]) for r in pw)))
        nul = [(f, i, v) for f in fns for i, v in w.wdev_sites(f).items()
               if v[1] and all(w.wdev_names(k) == set() for k in v[0])]
        print('# wdev NULL-only slot sites: %s' % ' '.join('%s:%s+%x:%s' % (f.unit, f.name, f.ins[i][0] - f.addr,
                                                                          'guarded' if v[2] else 'UNGUARDED (unresolved)')
                                                        for f, i, v in nul))
        print('# wdev slot tail-call jr sites (no intra-function successor) by slot: %s' % ' '.join(
            '%d:%d' % (k, len(v)) for k, v in sorted(w.jr_slot_uses.items())))
    if a.ranges:
        print('# ranges: %d open functions of %d; %s' % (len(w.ranges.open), len(fns), dict(w.ranges.stats)))
        linked = None
        if a.elf_text:
            linked = {}
            for x in open(a.elf_text):
                q = x.split()
                if len(q) >= 3:
                    linked.setdefault(q[2], set()).add(q[1])
        if linked is not None:
            # R2a control (review 85): no flash body of a name the --rom-ld scripts bind is linked as text
            fb = sorted({f.name for f in fns if f.unit == 'flash' and f.name in bound and f.ins})
            lt = [n for n in fb if linked.get(n, set()) & {'T', 't'}]
            print('# R2a ELF control: %d names bound by --rom-ld have a flash body; linked as text: %d %s; as A: %d' % (
                len(fb), len(lt), ' '.join(lt), sum(1 for n in fb if 'A' in linked.get(n, set()))))
        dl = []
        for f in sorted((g for g in fns if g.key in w.ranges.dead), key=lambda g: (g.unit, g.name, g.addr)):
            callers = sorted({'%s:%s' % (g.unit, g.name) for g, i, pr in w.ranges.sites[f.key]})
            slots = sorted(k for k, ns in w.wdev_map().items() if f.name in ns) if w.use_wdev else []
            ev = 'callers=%s' % ','.join(callers)
            if slots:
                ev += ';slots=%s(no-slot-site)' % ','.join(map(str, slots))
            if linked is not None:
                t = linked.get(f.name, set())
                ev += ';elf=%s' % ('text' if t & {'T', 't'} else ''.join(sorted(t)) or 'absent')
            dl.append('%s:%s@%x[%s]' % (f.unit, f.name, f.addr, ev))
        print('# ranges: called only from ROM-bound flash bodies (never run): %d units: %s' % (len(dl), ' '.join(dl)))
    print('# txcbflow2: %d functions (%d flash, %d rom); %d cell rounds; cells: %s' % (
        len(fns), sum(f.unit == 'flash' for f in fns), sum(f.unit != 'flash' for f in fns), w.rounds,
        ' '.join('%s=%s' % (fmt({('P',) + k}), fmt(v)) for k, v in sorted(w.cells.items(), key=str))))
    kinds = defaultdict(int)
    for f in sorted(res, key=lambda f: (f.unit, f.member or '', f.name, f.addr)):
        rows = sorted(res[f], key=lambda r: (int(r.split()[0], 16), r))
        for r in rows:
            kinds[r.split()[1]] += 1
        print('%s %s %-34s %s' % (f.unit, f.member or '-', f.name, '; '.join(rows)))
    print('# rows by kind: %s' % dict(sorted(kinds.items())))
    if DEBUG:
        print('# P+any sources:', sorted(ANY), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
