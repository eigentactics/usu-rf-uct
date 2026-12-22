#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Interprocedural, anchor- and addend-aware writer census of global objects (flash archives + C3 ROMs).

    python3 -B globflow.py --lst LISTING_DIR --archives A.a ... --rom-elf R.elf ... --rom-ld L.ld ...
                           --target SYM[:LO-HI] ... [--json OUT] [--mutate SPEC]

LISTING_DIR holds `objdump -dr --no-show-raw-insn` of each archive (named like the archive path with
'/' -> '_' plus '.s') and `objdump -d --no-show-raw-insn` of each ROM ELF (rom_<stem>.s). Comments
(`# <sym>`) in listings are ignored: every address comes from relocations (flash) or from constant
propagation of lui/addi (ROM).

Abstract values per register are sets of atoms:
  ('P', obj, off)   address obj+off; off None = obj + unknown index (base unknown)
  ('X', obj, base)  obj + base + unknown index (pointer plus a non-constant)
  ('H', obj, off)   %hi part of obj+off (flash lui/auipc with HI20/PCREL_HI20)
  ('C', v)          a 32-bit constant (li/lui/addi chains; ROM absolute addresses)
obj is a canonical section key: ('S', archive, member, section) for flash data, ('A', page) for an
absolute address (ROM-ld symbols and ROM code), and offsets are relative to it. Flash relocations
against a global symbol resolve to its defining member's section plus the symbol value plus addend;
relocations against a local alias (.LANCHORn, the section symbol) resolve in the referencing member.

Memory: a store of a value holding P/X/H atoms to a known address makes that (obj, off) a pointer
cell; loads from a cell yield its contents (loads through an unknown index yield every cell of the
object). R_RISCV_32 relocations in data sections seed cells. The stack is modelled per function
(sp-relative slots). Calls: direct callees in the archives and ROM-bound bodies (flash and every ROM
revision) get the caller's a0-a7 as entry state (context-insensitive union) and return a0; callee-
saved registers survive the call. Function-pointer calls, calls outside the archives/ROMs, and stores
of a tracked address into untracked memory are reported for review. A `jr` that is not a return or a
relocated tail call takes every label of the function (flash) or every branch target and fall-through
of the function (ROM) as successor. A ROM `jr` that romjr.py does not prove to be a local jump table is
also reported as an indirect tail call (ESC_IND 'jr rX (rom tail) aN'; 2026-12-22).

Reported per target (SYM is a data symbol defined in the archives or a ROM-ld name):
  STORE      direct or register-based store overlapping [LO, HI] of SYM (offsets relative to SYM)
  INDEXED    store through SYM + base + index (base listed) — needs an index bound
  BULK       memset/memcpy/... destination SYM+off, with the length if constant
  ESC_EXT    SYM-derived address passed to a callee outside the archives/ROMs (named)
  ESC_IND    SYM-derived address in a0-a7 at a function-pointer call (slot provenance if known)
  ESC_MEM    SYM-derived address stored into untracked (heap) memory
  ESC_ROMJR  (informational) ROM indirect jumps inside functions that see SYM-derived values
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict, deque


def _load_romjr():
    # ROM jr classification (romjr.py beside this file, 2026-12-22); loaded by path so sys.path is untouched
    import importlib.util
    spec = importlib.util.spec_from_file_location('romjr', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'romjr.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


romjr = _load_romjr()

OBJDUMP = 'riscv32-esp-elf-objdump'
READELF = 'riscv32-esp-elf-readelf'
LOADS = {'lb': 1, 'lbu': 1, 'lh': 2, 'lhu': 2, 'lw': 4}
STORES = {'sb': 1, 'sh': 2, 'sw': 4}
BULK = {'memset', 'memcpy', 'memmove', 'bzero', 'strcpy', 'strncpy', 'strlcpy', 'strcat', 'strncat',
        'sprintf', 'snprintf', 'vsnprintf', 'vsprintf', 'memcpy_s', '__memcpy_chk', 'ets_memcpy'}
# callees outside the archives that only read through their pointer arguments
READONLY = {'memcmp', 'strlen', 'strnlen', 'strcmp', 'strncmp', 'strchr', 'strstr', 'bcmp', 'puts',
            'printf', 'esp_rom_printf', 'ets_printf', 'esp_log_write', 'esp_log', 'esp_log_writev'}
CALLER_SAVED = ['ra', 't0', 't1', 't2', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7',
                't3', 't4', 't5', 't6']
AREGS = ['a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
MAXATOMS = 48
MEM = re.compile(r'^(-?\d+)\((\w+)\)$')


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def s32(v):
    v &= 0xffffffff
    return v - (1 << 32) if v & 0x80000000 else v


# ----------------------------------------------------------------------------- symbols

class Flash:
    """Per-archive member symbol tables, section names, data relocations."""

    def __init__(self, archives):
        self.syms = {}      # (arch, member) -> {name: (secname, value, size, type, bind)}
        self.secidx = {}    # (arch, member) -> {idx: secname}
        self.gdef = defaultdict(list)    # global name -> [(arch, member, secname, value, size, type)]
        self.datarel = []   # (arch, member, secname, offset, symname, addend)
        self._sfc = {}
        self.archs = []
        for a in archives:
            key = os.path.basename(os.path.dirname(a)) + '/' + os.path.basename(a)
            key = a
            self.archs.append(a)
            self._sections(a)
            self._symbols(a)
            self._relocs(a)

    @staticmethod
    def _member(line):
        m = re.match(r'^File: .*\((.+)\)$', line)
        return m.group(1) if m else None

    def _sections(self, a):
        mem = None
        for line in run(READELF, '-SW', a).splitlines():
            mm = self._member(line)
            if mm:
                mem = mm
                self.secidx[(a, mem)] = {}
                continue
            m = re.match(r'^\s*\[\s*(\d+)\]\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+\S+\s+(\S*)', line)
            if m and mem:
                self.secidx[(a, mem)][int(m.group(1))] = (m.group(2), m.group(7), int(m.group(6), 16))

    def _symbols(self, a):
        mem = None
        for line in run(READELF, '-sW', a).splitlines():
            mm = self._member(line)
            if mm:
                mem = mm
                self.syms[(a, mem)] = {}
                continue
            m = re.match(r'\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+(\w+)\s+(\w+)\s+\w+\s+(\w+)\s*(\S*)', line)
            if not m or mem is None:
                continue
            val, size, typ, bind, ndx, name = int(m.group(1), 16), int(m.group(2)), m.group(3), m.group(4), m.group(5), m.group(6)
            if ndx == 'UND' or not ndx.isdigit():
                continue
            sec = self.secidx[(a, mem)].get(int(ndx), ('?',))[0]
            if typ == 'SECTION':
                name = sec
            if not name:
                continue
            self.syms[(a, mem)].setdefault(name, (sec, val, size, typ, bind))
            if bind in ('GLOBAL', 'WEAK') and typ != 'SECTION':
                self.gdef[name].append((a, mem, sec, val, size, typ, bind))

    def _relocs(self, a):
        mem = None
        sec = None
        for line in run(READELF, '-rW', a).splitlines():
            mm = self._member(line)
            if mm:
                mem = mm
                continue
            m = re.match(r"^Relocation section '\.rela(\S+)'", line)
            if m:
                sec = m.group(1)
                continue
            m = re.match(r'^([0-9a-f]+)\s+[0-9a-f]+\s+(R_RISCV_\w+)\s+[0-9a-f]+\s+(\S+)\s+([+-])\s+([0-9a-f]+)', line)
            if m and sec and mem:
                flags = self._secflags(a, mem, sec)
                if 'X' in flags:
                    continue
                add = int(m.group(5), 16) * (1 if m.group(4) == '+' else -1)
                self.datarel.append((a, mem, sec, int(m.group(1), 16), m.group(2), m.group(3), add))

    def _secflags(self, a, mem, sec):
        k = (a, mem)
        c = self._sfc.get(k)
        if c is None:
            c = self._sfc[k] = {n: fl for (n, fl, _sz) in self.secidx[k].values()}
        return c.get(sec, '')

    NO_ANCHORS = False   # negative control: ignore local aliases (.LANCHORn, section symbols)

    def resolve(self, a, mem, name, add, romsyms):
        """Canonical (obj, off) for a relocation against name+add in member (a, mem)."""
        loc = self.syms.get((a, mem), {})
        if self.NO_ANCHORS and (name.startswith('.L') or name.startswith('.')):
            return ('U', name), add
        if name in loc and loc[name][0] != '?':
            sec, val = loc[name][0], loc[name][1]
            return ('S', a, mem, sec), val + add
        d = [x for x in self.gdef.get(name, []) if x[5] != 'FUNC']
        strong = [x for x in d if x[6] == 'GLOBAL'] or d
        if strong:
            x = strong[0]
            return ('S', x[0], x[1], x[2]), x[3] + add
        if name in romsyms:
            return abs_atom(romsyms[name] + add)
        return ('U', name), add


ABLK = 0x40   # absolute (ROM-ld / ROM) data is keyed by 64-byte block; exact addresses re-canonicalise


def abs_atom(v):
    v &= 0xffffffff
    return ('A', v & ~(ABLK - 1)), v & (ABLK - 1)


# ----------------------------------------------------------------------------- listings

class Fn:
    __slots__ = ('key', 'name', 'arch', 'member', 'section', 'insns', 'rel', 'labels', 'rom', 'lo', 'hi')


def parse_flash(path, arch):
    fns = []
    member = section = None
    cur = None
    for line in open(path):
        m = re.match(r'^(\S+\.o):\s+file format', line)
        if m:
            member = m.group(1)
            continue
        m = re.match(r'^Disassembly of section (\S+):', line)
        if m:
            section = m.group(1)
            cur = None
            continue
        m = re.match(r'^([0-9a-f]+) <([^>]+)>:$', line)
        if m:
            name = m.group(2)
            if name.startswith('.L') and cur is not None:
                cur.labels.add(int(m.group(1), 16))
                continue
            cur = Fn()
            cur.name, cur.arch, cur.member, cur.section, cur.rom = name, arch, member, section, None
            cur.key = (arch, member, section, name)
            cur.insns, cur.rel, cur.labels = [], defaultdict(list), set()
            fns.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r'^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)', line)
        if m:
            sym = m.group(3)
            mm = re.match(r'^(.*?)([+-]0x[0-9a-f]+)$', sym)
            add = 0
            if mm and mm.group(1):
                sym, add = mm.group(1), int(mm.group(2), 16)
            cur.rel[int(m.group(1), 16)].append((m.group(2), sym, add))
            continue
        m = re.match(r'^\s+([0-9a-f]+):\t(\S+)\t?([^#]*)', line)
        if m:
            cur.insns.append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    return fns


def parse_rom(path, rev):
    fns = []
    cur = None
    for line in open(path):
        m = re.match(r'^([0-9a-f]{8}) <([^>]+)>:$', line)
        if m:
            cur = Fn()
            cur.name, cur.arch, cur.member, cur.section, cur.rom = m.group(2), 'rom_' + rev, None, None, rev
            cur.key = ('rom_' + rev, int(m.group(1), 16), m.group(2))
            cur.insns, cur.rel, cur.labels = [], defaultdict(list), set()
            fns.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r'^([0-9a-f]{8}):\t(\S+)\t?([^#]*)', line)
        if m:
            cur.insns.append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    out = []
    for f in fns:
        if f.insns:
            f.lo, f.hi = f.insns[0][0], f.insns[-1][0]
            out.append(f)
    return out


def rom_ld_symbols(paths):
    syms = {}
    for p in paths:
        for line in open(p):
            line = line.split('/*')[0]
            m = re.match(r'^\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_][\w.]*)\s*=\s*(0x[0-9a-fA-F]+)', line)
            if m:
                syms[m.group(1)] = int(m.group(2), 16)
    return syms


# ----------------------------------------------------------------------------- analysis
#
# Atoms:  ('P', obj, lo, hi, hint)  address obj + [lo, hi]  (None = unbounded; hint = base offset seen)
#         ('H', obj, off)           %hi part of obj + off
#         ('C', v)                  constant
#         ('R', lo, hi)             integer in [lo, hi] (None = unbounded)

MAXC = 4
MAXP = 8
MAXR = 16
INF = None


def P(obj, lo, hi=None, hint=None):
    if hi is None and lo is not None:
        hi = lo
    return ('P', obj, lo, hi, lo if hint is None else hint)


def Pany(obj, hint=0):
    return ('P', obj, None, None, hint)


def isptr(t):
    return t[0] in ('P', 'H')


def ptrs(v):
    return frozenset(t for t in (v or ()) if t[0] in ('P', 'H'))


# Unknown values (pp-refresh 2026-12-22). U is "may also be a value the model does not track" (a heap
# pointer, a value loaded from memory, an outside caller's argument, a callee's untracked return). Before,
# an unknown value was a missing register, and a join with a known value dropped it, so a store through
# "heap or g_ic" counted only the g_ic part: the ESC_MEM row was recorded only if the store was first
# analysed while the base was still unknown, which depended on the worklist order. SP is the stack pointer
# plus an offset, so that a frame address handed to a call or stored can carry the frame's pointer slots
# out (ESC_STK).
U = ('U',)


def unk(v):
    """The may-be-untracked part of a value, as a set ({U} or empty)."""
    return frozenset([U]) if (not v or U in v) else frozenset()


def uptrs(v):
    """Pointer atoms plus U when the value may be untracked: what a call or return passes on."""
    return ptrs(v) | unk(v)


def ints(v):
    """[(lo, hi)] when every atom is an integer (C/R); None otherwise."""
    if not v:
        return None
    out = []
    for t in v:
        if t[0] == 'C':
            out.append((t[1], t[1]))
        elif t[0] == 'R':
            out.append((t[1], t[2]))
        else:
            return None
    return out


def hull(rs):
    lo = None if any(r[0] is None for r in rs) else min(r[0] for r in rs)
    hi = None if any(r[1] is None for r in rs) else max(r[1] for r in rs)
    return lo, hi


def add_b(a, b):
    return None if a is None or b is None else a + b


def norm(u):
    # stack offsets: more than MAXP distinct frame offsets collapse to an unknown offset (finite)
    sps = [t for t in u if t[0] == 'SP']
    if len(sps) > MAXP:
        u = frozenset([t for t in u if t[0] != 'SP'] + [('SP', None)])
    # one atom per (obj, lo, hi): keep the smallest hint, so loop-carried hints cannot grow forever
    seen = {}
    dup = False
    for t in u:
        if t[0] == 'P':
            k = (t[1], t[2], t[3])
            if k in seen:
                dup = True
                h0, h1 = seen[k][4], t[4]
                if h0 is None or (h1 is not None and h1 < h0):
                    seen[k] = t
            else:
                seen[k] = t
    if dup:
        u = frozenset([t for t in u if t[0] != 'P'] + list(seen.values()))
    cs = [t for t in u if t[0] == 'C']
    rs = [t for t in u if t[0] == 'R']
    byobj = defaultdict(list)
    for t in u:
        if t[0] == 'P':
            byobj[t[1]].append(t)
    need = len(cs) > MAXC or len(rs) > 1 or (rs and cs) or any(len(v) > MAXP for v in byobj.values())
    if not need:
        return u
    out = set(t for t in u if t[0] not in ('C', 'R', 'P'))
    if rs or len(cs) > MAXC:
        lo, hi = hull([(t[1], t[1]) for t in cs] + [(t[1], t[2]) for t in rs])
        out.add(('R', lo, hi))
    else:
        out |= set(cs)
    for obj, v in byobj.items():
        if len(v) > MAXP:
            lo, hi = hull([(t[2], t[3]) for t in v])
            out.add(('P', obj, lo, hi, min((t[4] for t in v if t[4] is not None), default=None)))
        else:
            out |= set(v)
    return frozenset(out)


def _covered(t, old):
    """Is atom t already described by some atom of old (ranges contain it; hints ignored)?"""
    if t in old:
        return True
    k = t[0]
    for o in old:
        if k == 'P' and o[0] == 'P' and o[1] == t[1] \
                and (o[2] is None or (t[2] is not None and o[2] <= t[2])) \
                and (o[3] is None or (t[3] is not None and t[3] <= o[3])):
            return True
        if k in ('C', 'R') and o[0] == 'R':
            lo, hi = (t[1], t[1]) if k == 'C' else (t[1], t[2])
            if (o[1] is None or (lo is not None and o[1] <= lo)) and (o[2] is None or (hi is not None and hi <= o[2])):
                return True
        if k == 'SP' and o[0] == 'SP' and o[1] is None:
            return True
    return False


def covers(old, new):
    """Semantic order (pp-refresh 2026-12-22): new adds nothing old does not already describe. norm()
    hulls more than MAXP atoms of one object into one range, so the same value can be written two
    ways; comparing representations made joins and widening oscillate between the two forms."""
    return old is not None and new is not None and all(_covered(t, old) for t in new)


def join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a == b or b <= a or covers(a, b):
        return a
    return norm(a | b)


def widen(old, new):
    """Unbound every range bound that grew."""
    if old is None or new is None or new == old:
        return new
    out = set()
    oldp = defaultdict(list)
    oldr = [t for t in old if t[0] in ('R', 'C')]
    for t in old:
        if t[0] == 'P':
            oldp[t[1]].append(t)
    for t in new:
        if t[0] == 'P' and t not in old:
            o = oldp.get(t[1])
            if o:
                lo, hi = hull([(x[2], x[3]) for x in o])
                nlo = t[2] if (lo is not None and t[2] is not None and t[2] >= lo) else (None if t[2] != lo else lo)
                nhi = t[3] if (hi is not None and t[3] is not None and t[3] <= hi) else (None if t[3] != hi else hi)
                # The hint is informational (the INDEXED/BULK "base"), but a loop that steps a pointer
                # down gives a new, smaller hint every pass, and norm() keeps the smallest, so the
                # state never stabilises (pp-refresh 2026-12-22: libpp ppTxFragmentProc). Widen the
                # hint too: once unknown (None) it stays unknown, and a hint below every old one
                # becomes unknown. Ranges, and so every STORE/INDEXED/ESC decision, are unchanged.
                nh = t[4]
                oh = [x[4] for x in o]
                if nh is not None and (None in oh or nh < min(oh)):
                    nh = None
                out.add(('P', t[1], nlo, nhi, nh))
            else:
                out.add(t)
        elif t[0] in ('R', 'C') and t not in old and oldr:
            lo, hi = hull([(x[1], x[1]) if x[0] == 'C' else (x[1], x[2]) for x in oldr])
            tl, th = (t[1], t[1]) if t[0] == 'C' else (t[1], t[2])
            out.add(('R', lo if (tl is not None and lo is not None and tl >= lo) else None,
                     hi if (th is not None and hi is not None and th <= hi) else None))
        else:
            out.add(t)
    return norm(frozenset(out))


class World:
    def __init__(self, args):
        self.flash = Flash(args.archives)
        self.romsyms = rom_ld_symbols(args.rom_ld)
        self.fns = []
        for a in args.archives:
            self.fns += parse_flash(os.path.join(args.lst, os.path.relpath(a, args.idf).replace('/', '_') + '.s'), a)
        self.romfns = {}
        self.romimg = {}
        self._romjr = {}
        for e in args.rom_elf:
            rev = re.search(r'(rev\d+)', e).group(1)
            self.romimg[rev] = romjr.RomImage(e)
            fs = parse_rom(os.path.join(args.lst, 'rom_%s.s' % rev), rev)
            self.romfns[rev] = fs
            self.fns += fs
        self.byname = defaultdict(list)
        self.bylocal = {}
        for f in self.fns:
            if f.rom is None:
                self.bylocal[(f.arch, f.member, f.name)] = f
                b = self.flash.syms.get((f.arch, f.member), {}).get(f.name)
                if b and b[4] in ('GLOBAL', 'WEAK'):
                    self.byname[f.name].append(f)
        self.romaddr = {}
        for rev, fs in self.romfns.items():
            for f in fs:
                self.romaddr[(rev, f.lo)] = f
        self.cells = defaultdict(dict)       # obj -> {off: atoms}  (word cells)
        self.rcells = defaultdict(list)      # obj -> [(lo, hi, atoms)] stores through a range
        for (a, mem, sec, off, typ, sym, add) in self.flash.datarel:
            if typ != 'R_RISCV_32':
                continue
            obj, o = self.flash.resolve(a, mem, sym, add, self.romsyms)
            if obj[0] == 'U':
                continue
            c = self.cells[('S', a, mem, sec)]
            c[off] = c.get(off, frozenset()) | frozenset([P(obj, o)])
        self.entry = defaultdict(dict)
        self.ret = defaultdict(frozenset)
        self.findings = set()
        self.callers = defaultdict(set)
        self.cellreaders = defaultdict(set)
        self.fkey = {f.key: f for f in self.fns}
        # Functions an outside caller can enter (ROM bodies; global or weak flash symbols; functions whose
        # address is taken in code or data) start with every argument register unknown (pp-refresh
        # 2026-12-22); direct callers in the model only add to that.
        taken = set()
        for g in self.fns:
            if g.rom is not None:
                continue
            for rl in g.rel.values():
                for (t, sym, add) in rl:
                    if t in ('R_RISCV_HI20', 'R_RISCV_LO12_I', 'R_RISCV_PCREL_HI20', 'R_RISCV_32'):
                        taken.add(self.flash.resolve(g.arch, g.member, sym, add, self.romsyms)[0])
        for (a, mem, sec, off, typ, sym, add) in self.flash.datarel:
            if typ == 'R_RISCV_32':
                taken.add(self.flash.resolve(a, mem, sym, add, self.romsyms)[0])
        for g in self.fns:
            b = None if g.rom is not None else self.flash.syms.get((g.arch, g.member), {}).get(g.name)
            outside = g.rom is not None or (b and b[4] in ('GLOBAL', 'WEAK')) or \
                ('S', g.arch, g.member, g.section) in taken
            if outside:
                self.entry[g.key] = {r: frozenset([U]) for r in AREGS}
        self.romjr = set()
        self._refs = {}
        self.nanal = defaultdict(int)
        self.total = 0
        self.queue = set()
        self.upd = defaultdict(int)
        self.order_rng = None if getattr(args, 'order_seed', None) is None else __import__('random').Random(args.order_seed)
        self.coarse = False
        self.NO_INTERPROC = args.no_interproc
        Flash.NO_ANCHORS = args.no_anchors

    def romjr_class(self, f, i):
        k = (f.key, i)
        if k not in self._romjr:
            img = self.romimg.get(f.rom)
            rd = img.read_word if img else (lambda a: None)
            self._romjr[k] = romjr.classify(f.insns[:i + 1], f.lo, f.hi, rd)[0]
        return self._romjr[k]

    # --- call resolution
    def callees(self, f, sym):
        loc = self.bylocal.get((f.arch, f.member, sym))
        b = self.flash.syms.get((f.arch, f.member), {}).get(sym)
        if loc is not None and b and b[4] == 'LOCAL':
            return [loc], False
        out = list(self.byname.get(sym, []))
        if sym in self.romsyms:
            a = self.romsyms[sym]
            for rev in self.romfns:
                g = self.romaddr.get((rev, a))
                if g is not None:
                    out.append(g)
        return out, not out

    # --- per-function flow
    def analyse(self, f):
        self.coarse = False
        if not self._analyse(f):
            # no fixpoint within the step budget: redo without integer ranges (finite lattice)
            self.coarse = True
            ok = self._analyse(f)
            self.coarse = False
            self.findings.add(('COARSE', f.arch, f.name, '-', 'ok' if ok else 'LIMIT', ''))

    def _analyse(self, f):
        import heapq
        insns = f.insns
        if not insns:
            return True
        idx = {o: i for i, (o, _, _) in enumerate(insns)}
        IN = {0: (dict(self.entry[f.key]), {})}
        cnt = defaultdict(int)
        work = [0]
        inq = {0}
        steps = 0
        while work:
            i = heapq.heappop(work)
            inq.discard(i)
            o, op, args = insns[i]
            regs, stack = IN[i]
            regs = dict(regs)
            stack = dict(stack)
            a = [x.strip() for x in args.split(',')] if args else []
            succ = self.step(f, i, op, a, regs, stack, f.rel.get(o, []))
            if succ is None:
                succ = [insns[i + 1][0]] if i + 1 < len(insns) else []
            for s in succ:
                if isinstance(s, tuple):
                    s, r2 = s
                else:
                    r2 = regs
                j = idx.get(s)
                if j is None:
                    continue
                old = IN.get(j)
                if old is None:
                    IN[j] = (r2, stack)
                else:
                    cnt[j] += 1
                    wid = cnt[j] > 6
                    nr, ns, ch = dict(old[0]), dict(old[1]), False
                    for src, dst in ((r2, nr), (stack, ns)):
                        oldd = old[0] if dst is nr else old[1]
                        for r in set(oldd) | set(src):
                            ov = oldd.get(r)
                            if r not in src or r not in oldd:
                                # untracked on one side: keep the may-point-to atoms, drop integer facts
                                keep = ptrs(ov if r in oldd else src.get(r)) | {U}
                                prev = dst.get(r)
                                if keep:
                                    if prev != keep:
                                        dst[r] = keep
                                        ch = True
                                elif r in dst:
                                    del dst[r]
                                    ch = True
                                continue
                            v = join(ov, src.get(r))
                            if wid:
                                v = widen(ov, v)
                            if v != ov:
                                dst[r] = v
                                ch = True
                    if not ch:
                        continue
                    IN[j] = (nr, ns)
                if j not in inq:
                    inq.add(j)
                    heapq.heappush(work, j)
            steps += 1
            if steps > 300000:
                return False
        return True

    # --- memory
    def addr_of(self, f, regs, base, imm, rels):
        lo = [r for r in rels if r[0] in ('R_RISCV_LO12_I', 'R_RISCV_LO12_S', 'R_RISCV_PCREL_LO12_I', 'R_RISCV_PCREL_LO12_S')]
        if lo and f.rom is None:
            t, sym, add = lo[0]
            if t.startswith('R_RISCV_PCREL'):
                return frozenset(P(at[1], at[2]) for at in regs.get(base, ()) if at[0] == 'H')
            obj, off = self.flash.resolve(f.arch, f.member, sym, add, self.romsyms)
            return frozenset([P(obj, off)])
        out = set()
        for at in regs.get(base, ()):
            if at[0] == 'P':
                if at[1][0] == 'A' and at[2] is not None and at[2] == at[3]:
                    obj, off = abs_atom(at[1][1] + at[2] + imm)
                    out.add(P(obj, off))
                    continue
                out.add(('P', at[1], add_b(at[2], imm), add_b(at[3], imm), add_b(at[4], imm)))
            elif at[0] == 'C' and 0x3f000000 <= (at[1] + imm) & 0xffffffff < 0x60000000:
                obj, off = abs_atom(at[1] + imm)
                out.add(P(obj, off))
        return frozenset(out)

    def grow(self, key, old, new):
        """Interprocedural join with widening (pp-refresh 2026-12-22): entry states, returns and memory
        cells were joined without widening, so a range carried round a call or memory cycle could grow
        by a constant every pass and never settle (libpp lmacDiscardMSDU/mac_tx_set_htsig). After six
        updates of the same slot the join widens, as _analyse does at its loop heads."""
        n = join(old, new)
        if n != old:
            self.upd[key] += 1
            if self.upd[key] > 6:
                n = widen(old, n)
        return n

    def unknown_base(self, regs, base, imm):
        """May a register-based address also point to memory the model does not track?"""
        v = regs.get(base)
        if not v:
            return True
        for at in v:
            if at[0] in ('U', 'R', 'SP', 'X'):
                return True
            if at[0] == 'C' and not (0x3f000000 <= (at[1] + imm) & 0xffffffff < 0x60000000):
                return True
        return False

    def stack_escape(self, f, o, regs, stack, why, force=False):
        """A frame address in an argument register (or stored, force) lets the callee or a later reader
        load the frame's pointer slots: note those slots' target pointers as ESC_STK."""
        if not force and not any(t[0] == 'SP' for r in AREGS for t in regs.get(r, ())):
            return
        for off, v in stack.items():
            if ptrs(v):
                self.note('ESC_STK', f, o, '%s (frame slot %d)' % (why, off), ptrs(v))

    def load_cell(self, f, addr):
        out = frozenset()
        for at in addr:
            obj, lo, hi = at[1], at[2], at[3]
            self.cellreaders[obj].add(f.key)
            for off, v in self.cells.get(obj, {}).items():
                if (lo is None or off + 3 >= lo) and (hi is None or off <= hi):
                    out |= v
            for (l2, h2, v) in self.rcells.get(obj, ()):
                if (lo is None or h2 is None or h2 + 3 >= lo) and (hi is None or l2 is None or l2 <= hi):
                    out |= v
        return out

    def store_cell(self, f, addr, val):
        # Memory keeps no hints (pp-refresh 2026-12-22). A hint is only the reported "base", but a
        # pointer stepped through memory (load p, store p-8, ...) gives a new hint every round, so
        # cells never stabilise. Ranges are kept, so every STORE/INDEXED/ESC decision is unchanged.
        val = frozenset(('P', t[1], t[2], t[3], None) if t[0] == 'P' else t for t in val)
        for at in addr:
            obj, lo, hi = at[1], at[2], at[3]
            changed = False
            if lo is not None and lo == hi:
                c = self.cells[obj]
                n = self.grow(('cell', obj, lo), c.get(lo), val)
                if n != c.get(lo):
                    c[lo] = n
                    changed = True
            else:
                # one entry per (lo, hi), holding the union of every value stored there (the
                # same may-contents as appending entries, which load_cell unions anyway); past
                # MAXR keys an object's range stores collapse into one unbounded entry, so a store
                # range that moves every pass (lo or hi growing) cannot add entries forever
                lst = self.rcells[obj]
                top = [k for k, e in enumerate(lst) if e[0] is None and e[1] is None]
                if not top and len(lst) >= MAXR:
                    merged = frozenset()
                    for e in lst:
                        merged = merged | e[2]
                    lst[:] = [(None, None, norm(merged))]
                    top = [0]
                    changed = True
                key = top[0] if top else next((k for k, e in enumerate(lst) if e[0] == lo and e[1] == hi), None)
                if key is None:
                    lst.append((lo, hi, norm(val)))
                    changed = True
                else:
                    e = lst[key]
                    n = self.grow(('rcell', obj, e[0], e[1]), e[2], val)
                    if n != e[2]:
                        lst[key] = (e[0], e[1], n)
                        changed = True
            if changed:
                for g in self.cellreaders.get(obj, ()):
                    self.queue.add(g)

    def note(self, kind, f, o, text, atoms):
        for at in atoms:
            if at[0] in ('P', 'H'):
                self.findings.add((kind, f.arch, f.name, hex(o), text, repr(at)))

    def set_ret(self, f, v):
        n = self.grow(('ret', f.key), self.ret[f.key] or None, uptrs(v)) or frozenset()
        if n != self.ret[f.key]:
            self.ret[f.key] = n
            for c in self.callers.get(f.key, ()):
                self.queue.add(c)

    # --- one instruction; returns successors (None = fall through); a successor may be (addr, regs)
    def step(self, f, i, op, a, regs, stack, rels):
        o = f.insns[i][0]
        nxt = [f.insns[i + 1][0]] if i + 1 < len(f.insns) else []
        rom = f.rom is not None

        def g(r):
            if r == 'zero':
                return frozenset([('C', 0)])
            if r == 'sp':
                return frozenset([('SP', 0)])
            return regs.get(r, frozenset([U]))

        def setr(r, v):
            if r in ('zero', 'sp'):
                return
            if v and self.coarse:
                v = [t for t in v if t[0] != 'R']
                v = norm(frozenset(v))
                v = [t for t in v if t[0] != 'R']
            if v:
                regs[r] = norm(frozenset(v))
            else:
                regs.pop(r, None)

        def do_call(targets, external, symname, tail):
            argst = {r: ptrs(regs[r]) for r in AREGS if r in regs and ptrs(regs[r])}
            uarg = {r: uptrs(regs.get(r)) for r in AREGS}
            if symname not in READONLY:
                self.stack_escape(f, o, regs, stack, 'call %s' % symname)
            ret = frozenset()
            if symname in BULK and not rom:
                d = ptrs(regs.get('a0'))
                lr = 'a1' if symname == 'bzero' else 'a2'
                ln = ints(regs.get(lr))
                for at in d:
                    self.findings.add(('BULK', f.arch, f.name, hex(o), '%s len=%s' % (symname, hull(ln) if ln else '?'), repr(at)))
                if symname not in ('memcpy', 'memmove', 'memset', 'bzero', 'strcpy', 'strncpy', 'strlcpy', 'memcpy_s'):
                    for r, v in argst.items():
                        if r != 'a0':
                            self.note('ESC_EXT', f, o, '%s %s' % (symname, r), v)
                ret = d | unk(regs.get('a0'))
            elif external:
                if symname not in READONLY:
                    for r, v in argst.items():
                        self.note('ESC_EXT', f, o, '%s %s' % (symname, r), v)
            elif not self.NO_INTERPROC:
                for t in targets:
                    self.callers[t.key].add(f.key)
                    e = self.entry[t.key]
                    ch = False
                    for r, v in uarg.items():
                        n = self.grow(('entry', t.key, r), e.get(r), v)
                        if n != e.get(r):
                            e[r] = n
                            ch = True
                    if ch or t.key not in self.nanal:
                        self.queue.add(t.key)
                    ret |= self.ret.get(t.key, frozenset())
            saved = {r: regs[r] for r in regs if r not in CALLER_SAVED}
            regs.clear()
            regs.update(saved)
            if ret:
                regs['a0'] = ret
            if tail:
                self.set_ret(f, regs.get('a0', frozenset()))
                return []
            return nxt

        callrel = [r for r in rels if r[0] in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')]
        if op == 'auipc' and callrel and not rom:
            j = f.insns[i + 1] if i + 1 < len(f.insns) else None
            sym = callrel[0][1]
            tgts, ext = self.callees(f, sym)
            tail = j is not None and j[1] == 'jr'
            do_call(tgts, ext, sym, tail)
            if tail:
                return []
            return [f.insns[i + 2][0]] if i + 2 < len(f.insns) else []
        if op == 'jal' and not rom:
            jr = [r for r in rels if r[0] == 'R_RISCV_JAL']
            if jr:
                tgts, ext = self.callees(f, jr[0][1])
                return do_call(tgts, ext, jr[0][1], bool(a) and a[0] == 'zero')
        if rom and op in ('jal', 'j'):
            tgt = int(a[-1].split()[0], 16)
            if op == 'j' and f.lo <= tgt <= f.hi:
                return [tgt]
            g2 = self.romaddr.get((f.rom, tgt))
            tail = op == 'j' or (len(a) == 2 and a[0] == 'zero')
            return do_call([g2] if g2 else [], g2 is None, g2.name if g2 else hex(tgt), tail)
        if op == 'jalr':
            tgt = a[-1] if a else 'ra'
            m = MEM.match(tgt)
            rr = m.group(2) if m else tgt
            for r in AREGS:
                if r in regs and ptrs(regs[r]):
                    self.note('ESC_IND', f, o, '%s via %s' % (r, rr), ptrs(regs[r]))
            self.stack_escape(f, o, regs, stack, 'indirect via %s' % rr)
            saved = {r: regs[r] for r in regs if r not in CALLER_SAVED}
            regs.clear()
            regs.update(saved)
            return nxt
        if op == 'ret' or (op == 'jr' and a == ['ra']):
            self.set_ret(f, regs.get('a0', frozenset()))
            return []
        if op == 'jr':
            if rom:
                self.romjr.add((f.arch, f.name, hex(o)))
                tg = set(x for (x, _, _) in f.insns)
                # romjr (2026-12-22): a ROM jr that romjr.classify does not prove to be a local jump
                # table is an indirect tail call (e.g. `lw t1,228(a5); jr t1` through an OS-adapter
                # slot): report it like a flash indirect tail call (ESC_IND per target-derived a0-a7,
                # frame escape, return value). The intra-function successors are kept either way, so
                # a switch the classifier misses costs precision, never soundness.
                cls = self.romjr_class(f, i)
                if cls != 'table':
                    for r in AREGS:
                        if r in regs and ptrs(regs[r]):
                            self.note('ESC_IND', f, o, 'jr %s (rom tail) %s' % (a[0], r), ptrs(regs[r]))
                    self.stack_escape(f, o, regs, stack, 'jr %s (rom tail)' % a[0])
                    self.set_ret(f, regs.get('a0', frozenset()))
                return sorted(tg)
            for r in AREGS:
                if r in regs and ptrs(regs[r]):
                    self.note('ESC_IND', f, o, 'jr %s (tail or switch) %s' % (a[0], r), ptrs(regs[r]))
            self.stack_escape(f, o, regs, stack, 'jr %s' % a[0])
            self.set_ret(f, regs.get('a0', frozenset()))
            return sorted(f.labels)
        if op == 'j':
            t = [r for r in rels if r[0] in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
            if t and not t[0][1].startswith('.L'):
                tgts, ext = self.callees(f, t[0][1])
                return do_call(tgts, ext, t[0][1], True)
            return [int(a[0].split()[0], 16)]
        if op.startswith('b'):
            tgt = int(a[-1].split()[0], 16)
            return self.branch(op, a, regs, tgt, nxt)

        hi = [r for r in rels if r[0] in ('R_RISCV_HI20', 'R_RISCV_PCREL_HI20')]
        if op in ('lui', 'auipc'):
            if hi and not rom:
                obj, off = self.flash.resolve(f.arch, f.member, hi[0][1], hi[0][2], self.romsyms)
                setr(a[0], {('H', obj, off)})
            elif op == 'lui':
                setr(a[0], {('C', s32(int(a[1], 0) << 12))})
            else:
                setr(a[0], {('C', s32(o + (int(a[1], 0) << 12)))})
            return None
        if op in LOADS:
            m = MEM.match(a[1])
            if not m:
                setr(a[0], None)
                return None
            imm, base = int(m.group(1)), m.group(2)
            if base == 'sp' and not rels:
                setr(a[0], stack.get(imm) if op == 'lw' else None)
                return None
            ad = self.addr_of(f, regs, base, imm, rels)
            if op == 'lw':
                v = self.load_cell(f, ad) | {U}
            else:
                v = {'lbu': {('R', 0, 255)}, 'lhu': {('R', 0, 65535)}, 'lb': {('R', -128, 127)}, 'lh': {('R', -32768, 32767)}}[op]
            setr(a[0], v)
            return None
        if op in STORES:
            m = MEM.match(a[1])
            if not m:
                return None
            w = STORES[op]
            val = g(a[0])
            imm, base = int(m.group(1)), m.group(2)
            if base == 'sp' and not rels:
                if op == 'sw' and val:
                    stack[imm] = val
                else:
                    stack.pop(imm, None)
                return None
            ad = self.addr_of(f, regs, base, imm, rels)
            for at in ad:
                kind = 'STORE' if at[2] is not None and at[2] == at[3] else 'INDEXED'
                self.findings.add((kind, f.arch, f.name, hex(o), '%s w%d %s' % (op, w, a[1]), repr(at)))
            pv = ptrs(val)
            if pv:
                if ad:
                    self.store_cell(f, ad, pv)
                if not ad or (not rels and self.unknown_base(regs, base, imm)):
                    self.note('ESC_MEM', f, o, '%s %s,%s' % (op, a[0], a[1]), pv)
            if any(t[0] == 'SP' for t in val):
                self.stack_escape(f, o, regs, stack, 'store of a frame address %s' % a[1], force=True)
            return None
        if op in ('addi', 'mv'):
            src = a[1]
            imm = int(a[2], 0) if op == 'addi' else 0
            if [r for r in rels if r[0] in ('R_RISCV_LO12_I', 'R_RISCV_PCREL_LO12_I')] and not rom:
                setr(a[0], self.addr_of(f, regs, src, 0, rels))
                return None
            setr(a[0], self.addk(g(src), imm))
            return None
        if op == 'li':
            setr(a[0], {('C', s32(int(a[1], 0)))})
            return None
        if op in ('add', 'sub', 'mul', 'or', 'xor', 'and', 'sll', 'srl', 'sra'):
            x, y = g(a[1]), g(a[2])
            setr(a[0], self.binop(op, x, y))
            return None
        if op in ('slli', 'srli', 'srai', 'andi', 'ori', 'xori', 'zext.b', 'sltiu', 'slti'):
            x = g(a[1])
            k = 255 if op == 'zext.b' else int(a[2], 0)
            iv = ints(x)
            out = set()
            if op in ('andi', 'zext.b') and k >= 0:
                lo, hi = (0, k)
                if iv:
                    h = hull(iv)
                    if h[0] is not None and h[0] >= 0 and h[1] is not None:
                        hi = min(hi, h[1])
                out.add(('R', 0, hi))
            elif op in ('sltiu', 'slti'):
                out.add(('R', 0, 1))
            elif op == 'srli':
                if iv and hull(iv)[0] is not None and hull(iv)[0] >= 0 and hull(iv)[1] is not None:
                    h = hull(iv)
                    out.add(('R', h[0] >> k, h[1] >> k))
                else:
                    out.add(('R', 0, (1 << (32 - k)) - 1 if k else None))
            elif op == 'slli' and iv:
                h = hull(iv)
                if h[0] is not None and h[1] is not None and h[0] >= 0 and (h[1] << k) < (1 << 31):
                    out.add(('R', h[0] << k, h[1] << k))
            elif iv and all(lo is not None and lo == hi for lo, hi in iv):
                for lo, _ in iv:
                    v = {'slli': lambda: lo << (k & 31), 'srai': lambda: lo >> (k & 31),
                         'andi': lambda: lo & k, 'ori': lambda: lo | k, 'xori': lambda: lo ^ k}.get(op)
                    if v:
                        out.add(('C', s32(v())))
            elif op in ('ori', 'xori', 'andi'):
                for at in ptrs(x):
                    if at[0] == 'P':
                        out.add(Pany(at[1], at[4]))
            if (U in x or any(t[0] == 'SP' for t in x)) and op in ('ori', 'xori', 'slli', 'srai') \
                    or (op == 'andi' and k < 0 and (U in x or any(t[0] == 'SP' for t in x))):
                out.add(U)
            setr(a[0], out)
            return None
        if op in ('snez', 'seqz', 'sltu', 'slt', 'sltz', 'sgtz'):
            setr(a[0], {('R', 0, 1)})
            return None
        if a and re.match(r'^(ra|gp|tp|[ast]\d+|s1[01])$', a[0]):
            regs.pop(a[0], None)
        return None

    @staticmethod
    def addk(v, k):
        out = set()
        for at in v:
            if at[0] == 'P':
                out.add(('P', at[1], add_b(at[2], k), add_b(at[3], k), add_b(at[4], k)))
            elif at[0] == 'C':
                out.add(('C', s32(at[1] + k)))
            elif at[0] == 'R':
                out.add(('R', add_b(at[1], k), add_b(at[2], k)))
            elif at[0] == 'H' or at[0] == 'U':
                out.add(at)
            elif at[0] == 'SP':
                out.add(('SP', add_b(at[1], k)))
        return out

    def binop(self, op, x, y):
        if U in x or U in y or any(t[0] == 'SP' for t in tuple(x) + tuple(y)):
            if op in ('add', 'sub', 'or', 'xor', 'and'):
                # an untracked (or stack) operand may still be an address: keep the result unknown
                return self._binop(op, frozenset(t for t in x if t[0] not in ('U', 'SP')),
                                   frozenset(t for t in y if t[0] not in ('U', 'SP'))) | {U}
        return self._binop(op, x, y)

    def _binop(self, op, x, y):
        px, py = ptrs(x), ptrs(y)
        ix, iy = ints(x), ints(y)
        out = set()
        if op == 'add':
            for p, iv in ((px, iy), (py, ix)):
                for at in p:
                    if at[0] == 'H':
                        out.add(at)
                    elif iv:
                        lo, hi = hull(iv)
                        out.add(('P', at[1], add_b(at[2], lo), add_b(at[3], hi), at[4]))
                    else:
                        out.add(Pany(at[1], at[4]))
            if ix and iy and not px and not py:
                if len(ix) * len(iy) <= MAXC and all(l is not None and l == h for l, h in ix + iy):
                    out |= {('C', s32(p[0] + q[0])) for p in ix for q in iy}
                else:
                    (a0, a1), (b0, b1) = hull(ix), hull(iy)
                    out.add(('R', add_b(a0, b0), add_b(a1, b1)))
            return out
        if px or py:
            if op == 'sub' and px and not py:
                for at in px:
                    if at[0] == 'P':
                        if iy:
                            lo, hi = hull(iy)
                            out.add(('P', at[1], None if hi is None or at[2] is None else at[2] - hi,
                                     None if lo is None or at[3] is None else at[3] - lo, at[4]))
                        else:
                            out.add(Pany(at[1], at[4]))
            # pointer differences, masks of pointers etc: integers (unknown)
            return out
        if ix and iy:
            if all(l is not None and l == h for l, h in ix + iy) and len(ix) * len(iy) <= MAXC:
                fn = {'sub': lambda p, q: p - q, 'or': lambda p, q: p | q, 'xor': lambda p, q: p ^ q,
                      'and': lambda p, q: p & q, 'sll': lambda p, q: p << (q & 31), 'mul': lambda p, q: p * q,
                      'srl': lambda p, q: (p & 0xffffffff) >> (q & 31), 'sra': lambda p, q: p >> (q & 31)}[op]
                return {('C', s32(fn(p[0], q[0]))) for p in ix for q in iy}
            (a0, a1), (b0, b1) = hull(ix), hull(iy)
            if op == 'mul' and None not in (a0, a1, b0, b1):
                c = [a0 * b0, a0 * b1, a1 * b0, a1 * b1]
                return {('R', min(c), max(c))}
            if op == 'sub' and None not in (a0, a1, b0, b1):
                return {('R', a0 - b1, a1 - b0)}
            if op == 'and' and ((a0 is not None and a0 >= 0 and a1 is not None) or (b0 is not None and b0 >= 0 and b1 is not None)):
                m = min(h for (l, h) in ((a0, a1), (b0, b1)) if l is not None and l >= 0 and h is not None)
                return {('R', 0, m)}
        if op == 'and':
            for iv in (ix, iy):
                if iv:
                    l, h = hull(iv)
                    if l is not None and l >= 0 and h is not None:
                        return {('R', 0, h)}
        return out

    def branch(self, op, a, regs, tgt, nxt):
        """Refine an integer register against a constant on each edge (unsigned and signed compares)."""
        if self.coarse:
            return nxt + [tgt]
        # A wholly unknown value ({U}) refines like a missing register did before U existed: on each edge
        # it satisfies the compare, so the refined range is sound for it.
        regs = {r: v for r, v in regs.items() if v != frozenset([U])}
        if op in ('beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz'):
            r = a[0]
            iv = ints(regs.get(r)) if r in regs else None
            if op in ('bltz', 'bgez', 'blez', 'bgtz') and (r not in regs or iv):
                lo, hi = hull(iv) if iv else (None, None)
                if op == 'bltz':
                    t, n = (lo, -1), (0, hi)
                elif op == 'bgez':
                    t, n = (0, hi), (lo, -1)
                elif op == 'blez':
                    t, n = (lo, 0), (1, hi)
                else:
                    t, n = (1, hi), (lo, 0)
                return [(tgt, self._refine(regs, r, t)), (nxt[0], self._refine(regs, r, n))] if nxt else [(tgt, self._refine(regs, r, t))]
            return nxt + [tgt]
        if len(a) != 3:
            return nxt + [tgt]
        x, y = a[0], a[1]
        cx = ints(regs.get(x)) if x != 'zero' else [(0, 0)]
        cy = ints(regs.get(y)) if y != 'zero' else [(0, 0)]
        const = lambda c: c is not None and len(c) == 1 and c[0][0] is not None and c[0][0] == c[0][1]
        out_t, out_n = regs, regs
        if op in ('bltu', 'bgeu', 'blt', 'bge'):
            uns = op.endswith('u')
            lt_taken = op in ('bltu', 'blt')
            if const(cy) and (x not in regs or ints(regs.get(x))):
                c = cy[0][0]
                lt = (0 if uns else None, c - 1)           # x < c
                ge = (c, None) if not uns or c >= 0 else (None, None)
                if uns and c <= 0:
                    lt = None
                t, n = (lt, ge) if lt_taken else (ge, lt)
                out_t = self._refine(regs, x, t) if t else regs
                out_n = self._refine(regs, x, n) if n else regs
            elif const(cx) and (y not in regs or ints(regs.get(y))):
                c = cx[0][0]                                 # c < y   /  c >= y
                gt = (c + 1, None) if not uns or c >= 0 else (None, None)
                le = (0 if uns else None, c) if (not uns or c >= 0) else None
                t, n = (gt, le) if lt_taken else (le, gt)
                out_t = self._refine(regs, y, t) if t else regs
                out_n = self._refine(regs, y, n) if n else regs
        res = [(tgt, out_t)]
        if nxt:
            res.append((nxt[0], out_n))
        return res

    @staticmethod
    def _refine(regs, r, rng):
        if r in ('zero', 'sp') or rng is None:
            return regs
        lo, hi = rng
        iv = ints(regs.get(r)) if r in regs else [(None, None)]
        if iv is None:
            return regs
        l0, h0 = hull(iv)
        nl = lo if l0 is None else (l0 if lo is None else max(l0, lo))
        nh = hi if h0 is None else (h0 if hi is None else min(h0, hi))
        n = dict(regs)
        if nl is not None and nh is not None and nl > nh:
            return n   # infeasible edge: keep state (sound)
        if nl is None and nh is None:
            n.pop(r, None)
        else:
            n[r] = frozenset([('R', nl, nh)])
        return n

    def refs(self, f):
        r = self._refs.get(f.key)
        if r is None:
            r = set()
            for o, rl in f.rel.items():
                for (t, sym, add) in rl:
                    if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_RELAX', 'R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP'):
                        continue
                    r.add(self.flash.resolve(f.arch, f.member, sym, add, self.romsyms)[0])
            self._refs[f.key] = r
        return r

    def relevant(self, f, objs):
        if f.rom is None:
            return bool(self.refs(f) & objs)
        pages = {o[1] & ~0xfff for o in objs if o[0] == 'A'}
        if not pages:
            return False
        for (_, op, ar) in f.insns:
            if op == 'lui':
                try:
                    v = (int(ar.split(',')[1], 0) << 12) & 0xffffffff
                except (ValueError, IndexError):
                    continue
                if v in pages or (v - 0x1000) & 0xffffffff in pages:
                    return True
        return False

    def run(self, targets):
        import time
        seen = set()
        rounds = 0
        while True:
            rounds += 1
            interesting = set(targets)
            grow = True
            while grow:
                grow = False
                for obj in set(self.cells) | set(self.rcells):
                    if obj in interesting:
                        continue
                    vals = list(self.cells.get(obj, {}).values()) + [e[2] for e in self.rcells.get(obj, ())]
                    if any(t[1] in interesting for v in vals for t in v if t[0] in ('P', 'H')):
                        interesting.add(obj)
                        grow = True
            new = interesting - seen
            if new:
                seen |= new
                for f in self.fns:
                    if self.relevant(f, new):
                        self.queue.add(f.key)
            if not self.queue:
                break
            while self.queue:
                # Deterministic order (pp-refresh 2026-12-22): set.pop() followed the hash seed, so
                # the rows recorded on the way to the fixpoint varied between runs. --order-seed
                # pops in a seeded random order instead, to test that per-site coverage does not
                # depend on the order (README, "Order independence").
                if self.order_rng is None:
                    k = min(self.queue, key=repr)
                else:
                    k = self.order_rng.choice(sorted(self.queue, key=repr))
                self.queue.remove(k)
                t0 = time.time()
                self.analyse(self.fkey[k])
                self.nanal[k] += 1
                self.total += 1
                if os.environ.get('GLOBFLOW_DEBUG') and time.time() - t0 > 0.5:
                    print('slow', k[-1], round(time.time() - t0, 1), file=sys.stderr, flush=True)
            if rounds > 60:
                print('round limit', file=sys.stderr)
                break
        self.interesting = seen


def target_obj(w, name):
    if name in w.romsyms:
        v = w.romsyms[name]
        return abs_atom(v)
    d = [x for x in w.flash.gdef.get(name, []) if x[5] != 'FUNC']
    if not d:
        sys.exit('no definition for %s' % name)
    x = d[0]
    return ('S', x[0], x[1], x[2]), x[3], x[4]


def abs_target(v):
    obj, off = abs_atom(v)
    return obj, off


def coverage(rows):
    """Per row site (kind, archive, function, offset, text): the union of the reported offset ranges,
    as sorted disjoint [lo, hi] intervals (None = unbounded). Rows of one site that differ only in
    an exact offset already covered by a wider range of the same site add nothing here; this is the
    order-independent form of a census (README, "Order independence")."""
    by = defaultdict(list)
    for kind, arch, fn, off, text, rng, _ in rows:
        by[(kind, arch, fn, off, text)].append(rng)
    out = []
    for k in sorted(by):
        iv = sorted(((-1 << 62) if a is None else a, (1 << 62) if b is None else b) for a, b in by[k])
        merged = []
        for a, b in iv:
            if merged and a <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        out.append(list(k) + [[[None if a == -1 << 62 else a, None if b == 1 << 62 else b] for a, b in merged]])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lst', required=True)
    ap.add_argument('--idf', default=os.environ.get('IDF_PATH', os.path.expanduser('~/esp/esp-idf')))
    ap.add_argument('--archives', nargs='+', required=True)
    ap.add_argument('--rom-elf', nargs='*', default=[])
    ap.add_argument('--rom-ld', nargs='*', default=[])
    ap.add_argument('--target', action='append', required=True, help='SYM:LO-HI (byte offsets, inclusive)')
    ap.add_argument('--json')
    ap.add_argument('--no-anchors', action='store_true', help='negative control: symbol-name resolution only')
    ap.add_argument('--no-interproc', action='store_true', help='negative control: do not follow calls')
    ap.add_argument('--order-seed', type=int, help='test only: analyse queued functions in a seeded random order')
    args = ap.parse_args()
    import time
    t0 = time.time()
    w = World(args)
    print('init %.1fs' % (time.time() - t0), file=sys.stderr, flush=True)
    tg = []
    for t in args.target:
        name, _, rng = t.partition(':')
        r = target_obj(w, name)
        if len(r) == 2:
            r = (r[0], r[1], 4)
        obj, base = r[0], r[1]
        lo, hi = (int(x, 0) for x in rng.split('-')) if rng else (0, (r[2] if len(r) > 2 else 4) - 1)
        tg.append((name, obj, base, lo, hi))
    w.run([t[1] for t in tg])
    rep, cov = {}, {}
    for name, obj, base, lo, hi in tg:
        rows = []
        for (kind, arch, fn, off, text, atom) in sorted(w.findings):
            at = eval(atom) if atom else None
            if not at or at[1] != obj:
                continue
            rel = lambda x: None if x is None else x - base
            if at[0] == 'H':
                rng = (rel(at[2]), rel(at[2]))
            else:
                rng = (rel(at[2]), rel(at[3]))
            if kind in ('STORE', 'INDEXED'):
                wd = int(text.split()[1][1:])
                if (rng[0] is None or rng[0] <= hi) and (rng[1] is None or rng[1] + wd - 1 >= lo):
                    rows.append((kind, os.path.basename(arch), fn, off, text, rng, rel(at[4]) if at[0] == 'P' else None))
            else:
                rows.append((kind, os.path.basename(arch), fn, off, text, rng, rel(at[4]) if at[0] == 'P' else None))
        rep['%s:%d-%d' % (name, lo, hi)] = rows
        cov['%s:%d-%d' % (name, lo, hi)] = coverage(rows)
    limits = [x for x in w.findings if x[0] in ('LIMIT', 'COARSE')]
    out = {'targets': rep, 'coverage': cov, 'interesting_objects': sorted(map(repr, w.interesting)),
           'limits': sorted(limits), 'rom_jr': sorted(w.romjr),
           'functions_analysed': sum(1 for k in w.entry),
           'cells': {repr(o): {str(k): sorted(map(repr, v)) for k, v in sorted(w.cells[o].items(), key=lambda kv: str(kv[0]))}
                     for o in w.interesting if o in w.cells},
           'rcells': {repr(o): [repr(e) for e in w.rcells[o]] for o in w.interesting if o in w.rcells}}
    if args.json:
        json.dump(out, open(args.json, 'w'), indent=1, default=str)
    for k, rows in rep.items():
        print('==', k, len(rows))
        for r in rows:
            print(' ', *r)
    print('interesting objects:', len(w.interesting), 'limits:', len(limits), 'rom jr:', len(w.romjr))


if __name__ == '__main__':
    main()
