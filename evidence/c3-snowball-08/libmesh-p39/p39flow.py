#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""p39flow: flow-sensitive, anchor/addend-aware census of every store that can reach a stack frame
(p39, 2026-12-22). Written for premise P-39 (libmesh nwk messages of id 39): the root is the whole frame of
one function (default mesh_nwk_task_main), followed transitively through every callee that receives an
address derived from it.

    python3 -B p39flow.py --lst DIR [--root FN] [--watch OFF:LEN ...] [--osi-arity J] [--ext-table J]
                          [--osi-write SLOT:ARG:LEN] [--report-push FN] [--json OUT]

DIR holds `objdump -dr --no-show-raw-insn` (NAME.s) and `objdump -r` (NAME.r) of each archive. Every
function of every listing is analysed (context-insensitive summaries, iterated to a global fixpoint); the
root function is then re-run with the summaries and reported.

Abstract values are sets of atoms:
  ('S', d)        the analysed function's own stack: entry sp + d (d None: unknown offset)
  ('P', i, o)     the entry value of argument register a<i> + o (o None: unknown offset)
  ('C', n)        a constant
  ('G', sym, o)   address of symbol sym (+o; None unknown). Relocations, not objdump's comments, give sym.
  ('H', sym)      %hi of sym      ('GV', sym)  a word loaded from sym's memory (or from sym-relative)
  ('OB',)         the value of g_osi_funcs_p    ('OS', off)  OS-adapter slot `off` (a function)
  ('FN', name)    auipc of a call relocation (completed by the jalr/jr that follows)
  'X'             anything else (scalars, untracked pointers)
S and P atoms are never dropped: any operation the transfer does not model keeps them at an unknown
offset, and every way one can leave the model (a store through a base that is not this frame or an
argument, an indirect call, an external without a table entry or with a retaining one, an OS-adapter
slot outside the quiet set) is recorded as an ESCAPE of the argument (summaries) or of the frame (root).
A load through a P atom yields X: what the caller's memory holds. That is sound because every call site
checks that no slot the callee may read holds an S or P atom (PTR-IN-READ-SLOT otherwise).

Frame memory is a map (offset, width) -> atoms with strong update for a store through one known S atom;
a store through an unknown offset joins into every slot. A callee's writes through a frame address are
weak (joined). Calls clobber caller-saved registers; a0/a1 get the callee's returns.

Summary per (function, argument register): READ ranges, WRITE ranges with the values written (as atoms of
the callee, rewritten through the caller's actual arguments), ESCAPE reasons, and whether it may come back
in a0/a1. Offsets are relative to the pointer the register holds at entry.

Output (root): every store of the root and of its callees that can overlap a --watch range with the
values stored, every unknown-offset write into the frame (UNKNOWN), every ESCAPE, PTR-IN-READ-SLOT and
OUTSIDE-FRAME, the full table of (callee, register) pairs that receive a frame address transitively, and
for --report-push FN the value of the watched word at each call of FN whose a0 is the watched object."""
import argparse, collections, json, re, sys

ARGS = ['a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
CALLER = ['ra', 't0', 't1', 't2', 't3', 't4', 't5', 't6'] + ARGS
CALLEE = ['s0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11', 'sp', 'gp', 'tp', 'zero']
CBR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble',
       'bgtu', 'bleu'}
STORES = {'sw': 4, 'sh': 2, 'sb': 1}
LOADS = {'lw': 4, 'lh': 2, 'lhu': 2, 'lb': 1, 'lbu': 1}
# stackuse.py OSI_QUIET: OS-adapter slots that neither keep, write nor free any argument
OSI_QUIET = {'_mutex_lock', '_mutex_unlock', '_semphr_give', '_semphr_take', '_log_write', '_log_writev',
             '_task_delay', '_task_ms_to_tick', '_queue_msg_waiting', '_ints_on', '_ints_off', '_wifi_int_restore',
             '_wifi_int_disable', '_esp_timer_get_time', '_log_timestamp', '_random', '_rand', '_get_free_heap_size'}
CAPS, CAPC = 96, 96
INS = re.compile(r'^\s+([0-9a-f]+):\t(\S+)\s*(.*)$')
REL = re.compile(r'^\t+([0-9a-f]+): (R_RISCV_\w+)\s+(\S+)')
MEMOP = re.compile(r'^(-?\d+)\((\w+)\)$')
X = 'X'
REGS = set(CALLER) | set(CALLEE)


def s32(v):
    v &= 0xffffffff
    return v - (1 << 32) if v & 0x80000000 else v


def isptr(a): return isinstance(a, tuple) and a[0] in ('S', 'P')


class Fn:
    __slots__ = ('arch', 'mem', 'sec', 'name', 'ins', 'idx', 'labels', 'jt', 'rel')

    def __init__(s, arch, mem, sec, name):
        s.arch, s.mem, s.sec, s.name = arch, mem, sec, name
        s.ins, s.idx, s.labels, s.jt, s.rel = [], {}, {}, [], collections.defaultdict(list)


def load(lstdir, names, mutate=None):
    fns, bymem, glob = [], collections.defaultdict(dict), {}
    labelsec = collections.defaultdict(dict)    # (arch, mem) -> label -> (fn, addr)
    for nm in names:
        mem = sec = None; cur = None
        lines = open('%s/%s.s' % (lstdir, nm)).read().split('\n')
        if mutate: lines = mutate(nm, lines)
        for line in lines:
            m = re.match(r'^(\S+\.o):\s+file format', line)
            if m: mem = m.group(1); continue
            m = re.match(r'^Disassembly of section (\S+):', line)
            if m: sec = m.group(1); cur = None; continue
            m = re.match(r'^([0-9a-f]+) <(.+)>:$', line)
            if m:
                lab, addr = m.group(2), int(m.group(1), 16)
                if cur is None or cur.sec != sec:
                    if not sec.startswith('.text') and not sec.startswith('.iram') and not sec.startswith('.wifi'):
                        cur = None; continue
                    cur = Fn(nm, mem, sec, lab); fns.append(cur); bymem[(nm, mem)][lab] = cur
                    if not lab.startswith('.L'): glob.setdefault(lab, []).append(cur)
                labelsec[(nm, mem)][lab] = (cur, addr)
                cur.labels[lab] = addr
                continue
            if cur is None: continue
            m = INS.match(line)
            if m:
                cur.idx[int(m.group(1), 16)] = len(cur.ins)
                cur.ins.append([int(m.group(1), 16), m.group(2), m.group(3).split('#')[0].strip()])
                continue
            m = REL.match(line)
            if m and m.group(2) != 'R_RISCV_RELAX':
                cur.rel[int(m.group(1), 16)].append((m.group(2), m.group(3)))
        # jump tables: R_RISCV_32 relocations in data sections naming a text label
        mem = sec = None
        for line in open('%s/%s.r' % (lstdir, nm)):
            m = re.match(r'^(\S+\.o):\s+file format', line)
            if m: mem = m.group(1); continue
            m = re.match(r'^RELOCATION RECORDS FOR \[(\S+)\]:', line)
            if m: sec = m.group(1); continue
            m = re.match(r'^[0-9a-f]+ R_RISCV_32\s+(\S+?)(?:\+0x([0-9a-f]+))?$', line.strip())
            if m and sec and not sec.startswith('.text'):
                lab = m.group(1); add = int(m.group(2) or '0', 16)
                t = labelsec[(nm, mem)].get(lab)
                if t: t[0].jt.append(t[1] + add)
    return fns, bymem, glob, labelsec


class State:
    __slots__ = ('r', 'm', 'esc')

    def __init__(s, r=None, m=None, esc=False):
        s.r = r if r is not None else {}
        s.m = m if m is not None else {}
        s.esc = esc

    def copy(s): return State(dict(s.r), dict(s.m), s.esc)

    def get(s, reg):
        if reg == 'zero': return frozenset({('C', 0)})
        return s.r.get(reg, frozenset({X}))


def cap(v):
    v = frozenset(v)
    if X in v and any(isinstance(a, tuple) and a[0] == 'C' for a in v):
        v = frozenset(a for a in v if not (isinstance(a, tuple) and a[0] == 'C'))   # X (any scalar) absorbs constants
    if len(v) <= 24: return v
    out, sb, pb, cb, gb = set(), [], collections.defaultdict(list), [], collections.defaultdict(list)
    for a in v:
        if isinstance(a, tuple) and a[0] == 'S': sb.append(a)
        elif isinstance(a, tuple) and a[0] == 'P': pb[a[1]].append(a)
        elif isinstance(a, tuple) and a[0] == 'C': cb.append(a)
        elif isinstance(a, tuple) and a[0] == 'G': gb[a[1]].append(a)
        else: out.add(a)
    out |= set(sb) if len(sb) <= CAPS else {('S', None)}
    for i, l in pb.items(): out |= set(l) if len(l) <= CAPS else {('P', i, None)}
    out |= set(cb) if len(cb) <= CAPC else {X}
    for g, l in gb.items(): out |= set(l) if len(l) <= CAPS else {('G', g, None)}
    return frozenset(out)


def join_state(a, b):
    if a is None: return b.copy()
    r = {}
    for k in set(a.r) | set(b.r): r[k] = cap(a.get(k) | b.get(k))
    m = {}
    for k in set(a.m) | set(b.m): m[k] = cap(a.m.get(k, frozenset({X})) | b.m.get(k, frozenset({X})))
    return State(r, m, a.esc or b.esc)


def same(a, b): return a.r == b.r and a.m == b.m and a.esc == b.esc


def shift(v, d):
    out = set()
    for a in v:
        if isinstance(a, tuple) and a[0] == 'S': out.add(('S', None if a[1] is None or d is None else a[1] + d))
        elif isinstance(a, tuple) and a[0] == 'P': out.add(('P', a[1], None if a[2] is None or d is None else a[2] + d))
        elif isinstance(a, tuple) and a[0] == 'C' and d is not None: out.add(('C', s32(a[1] + d)))
        elif isinstance(a, tuple) and a[0] == 'G': out.add(('G', a[1], None if a[2] is None or d is None else a[2] + d))
        else: out.add(X)
    return frozenset(out)


def blur(v):
    """keep pointer-ness, lose the offset (any operation the transfer does not model)"""
    out = set()
    for a in v:
        if isinstance(a, tuple) and a[0] == 'S': out.add(('S', None))
        elif isinstance(a, tuple) and a[0] == 'P': out.add(('P', a[1], None))
        elif isinstance(a, tuple) and a[0] == 'G': out.add(('G', a[1], None))
        else: out.add(X)
    return frozenset(out)


def consts(v): return None if any(not (isinstance(a, tuple) and a[0] == 'C') for a in v) else [a[1] for a in v]


class Summary:
    def __init__(s):
        s.reads = [set() for _ in range(8)]      # (off|None, width)
        s.writes = [set() for _ in range(8)]     # (off|None, width, frozenset values, site)
        s.esc = [set() for _ in range(8)]        # reasons
        s.ret = (frozenset(), frozenset())       # atoms in a0, a1 at returns (callee terms)
        s.flags = set()                          # (site, kind, detail): about the function's own frame

    def key(s):
        return (tuple(frozenset(x) for x in s.reads), tuple(frozenset(x) for x in s.writes),
                tuple(frozenset(x) for x in s.esc), s.ret, frozenset(s.flags))


class Analyzer:
    def __init__(s, fns, bymem, glob, osi, ext, osi_write, osi_read=None):
        s.fns, s.bymem, s.glob, s.osi, s.ext, s.osi_write = fns, bymem, glob, osi, ext, osi_write
        s.osi_read = osi_read or {}
        s.SUM = {id(f): Summary() for f in fns}
        s.callers = collections.defaultdict(set)
        s.calls = {}     # (fn id, addr) -> (target desc, {reg: atoms}) on the final pass
        s.unres = collections.Counter()
        s.final = False

    def resolve(s, f, sym):
        sym = re.sub(r'^\.text\.', '', sym)
        g = s.bymem[(f.arch, f.mem)].get(sym)
        if g is not None and not sym.startswith('.L'): return g
        l = s.glob.get(sym)
        if l: return l[0]
        return None

    # ------------------------------------------------------------------ one function
    def analyse(s, f, record=None):
        """fixpoint over f's instructions; returns a new Summary. With record (a dict), a final sweep from
        the fixpoint block states records every call site (arguments and frame contents) and runs the
        store hook, so reported facts hold at the fixpoint."""
        S = Summary()
        if not f.ins: return S
        st0 = State()
        for i, r in enumerate(ARGS): st0.r[r] = frozenset({('P', i, 0)})
        st0.r['sp'] = frozenset({('S', 0)})
        for r in CALLEE[:-4]: st0.r[r] = frozenset({X})
        starts = set(f.labels.values()) | {0} | set(f.jt)
        for (ad, op, o) in f.ins:
            if op in CBR or op in ('j', 'jal'):
                m = re.search(r'(?:^|,)([0-9a-f]+) <', o)
                if m: starts.add(int(m.group(1), 16))
        base_starts = frozenset(starts)
        IN = {f.ins[0][0]: st0}
        work = {f.ins[0][0]}; seen_it = collections.Counter()

        def run_block(k, st, rec):
            i = f.idx[k]
            out = []
            while True:
                addr = f.ins[i][0]
                nxt = s.step(f, i, st, S, rec)
                if nxt is None: return out
                if nxt == 'fall':
                    i += 1
                    if i >= len(f.ins): return out
                    if f.ins[i][0] in starts or f.ins[i][0] in IN: return [(addr, f.ins[i][0], st)]
                    continue
                return [(addr, t[1], t[2]) if isinstance(t, tuple) else (addr, t, st) for t in nxt]

        while work:
            k = min(work); work.discard(k)
            st = IN[k].copy()
            seen_it[k] += 1
            for (addr, t, st) in run_block(k, st, None):
                if t not in f.idx: S.flags.add((addr, 'BAD-TARGET', hex(t))); continue
                if t not in base_starts and f.idx[t] != f.idx.get(addr, -9) + 1: S.flags.add((addr, 'LATE-START', hex(t)))
                starts.add(t)
                old = IN.get(t)
                new = join_state(old, st)
                if old is None or not same(old, new):
                    if seen_it[t] > 24: new = s.widen(old, new)
                    IN[t] = new
                    work.add(t)
        if record is not None:
            s.final = True
            for k in sorted(IN):
                run_block(k, IN[k].copy(), record)
            s.final = False
        return S

    def widen(s, old, new):
        """after 24 visits of a block: a register or frame slot whose constants (or offsets of one base) number
        more than 16 loses them (X, or the base at an unknown offset). Counting loops of up to 16 trips stay
        exact. Sound: the result is above the joined state."""
        def wv(v):
            cs = [a for a in v if isinstance(a, tuple) and a[0] == 'C']
            if len(cs) > 16: v = (v - frozenset(cs)) | {X}
            key = lambda a: (a[0], a[1]) if a[0] in ('P', 'G') else (a[0],)
            by = collections.Counter(key(a) for a in v if isinstance(a, tuple) and a[0] in ('S', 'P', 'G'))
            for kk, n in by.items():
                if n > 16:
                    one = next(a for a in v if isinstance(a, tuple) and a[0] in ('S', 'P', 'G') and key(a) == kk)
                    v = frozenset(a for a in v if not (isinstance(a, tuple) and a[0] in ('S', 'P', 'G') and key(a) == kk)) | blur({one})
            return frozenset(v)
        return State({k: wv(v) for k, v in new.r.items()}, {k: wv(v) for k, v in new.m.items()}, new.esc)

    def esc_ptrs(s, f, st, v, S, why, addr):
        for a in v:
            if isinstance(a, tuple) and a[0] == 'P': S.esc[a[1]].add('%s@%s+0x%x' % (why, f.name, addr))
            elif isinstance(a, tuple) and a[0] == 'S': s.frame_escape(f, st, S, why, addr)

    def frame_escape(s, f, st, S, why, addr):
        S.flags.add((addr, 'FRAME-ESCAPE', why))
        if not st.esc:
            st.esc = True
        for k, v in st.m.items():
            for a in v:
                if isinstance(a, tuple) and a[0] == 'P': S.esc[a[1]].add('frame-escape(%s)@%s+0x%x' % (why, f.name, addr))

    def frame_write(s, f, st, S, base, off, w, val, addr, strong, src):
        """write through this function's own frame at entry-relative off (None unknown)"""
        if off is None:
            S.flags.add((addr, 'UNKNOWN', '%s w=%s vals=%s' % (src, w, fmt(val))))
            for k in list(st.m): st.m[k] = cap(st.m[k] | val | {X})
            st.m[('?', w)] = cap(st.m.get(('?', w), frozenset()) | val)
            return
        if off + w > 0 or off < -4096:
            S.flags.add((addr, 'OUTSIDE-FRAME', '%s off=%d w=%d' % (src, off, w)))
        if st.esc and any(isptr(a) for a in val):
            for a in val:
                if isinstance(a, tuple) and a[0] == 'P': S.esc[a[1]].add('spill-to-escaped-frame@%s+0x%x' % (f.name, addr))
        for k in list(st.m):
            if k[0] == '?': continue
            ko, kw = k
            if ko < off + w and off < ko + kw:
                if ko == off and kw == w: continue
                st.m[k] = cap(st.m[k] | blur(val) | {X}) if not (strong and off <= ko and ko + kw <= off + w) else None
        st.m = {k: v for k, v in st.m.items() if v is not None}
        if strong: st.m[(off, w)] = val
        else: st.m[(off, w)] = cap(st.m.get((off, w), frozenset({X})) | val)
        if record_hook[0] and s.final: record_hook[0](f, addr, off, w, val, src)

    def frame_read(s, st, off, w):
        if off is None:
            out = {X}
            for v in st.m.values(): out |= blur(v) if w < 4 else v
            return cap(out)
        v = st.m.get((off, w))
        if v is not None: return v
        out = set()
        hit = False
        for (ko, kw), vv in st.m.items():
            if ko == '?': out |= blur(vv); continue
            if ko < off + w and off < ko + kw: out |= blur(vv); hit = True
        out.add(X)
        return cap(out)

    def read_slots_check(s, f, st, S, ranges, addr, who):
        """a callee may read [off, off+w) of this frame: no slot there may hold a pointer atom"""
        for off, w in ranges:
            for k, v in st.m.items():
                if k[0] == '?' or off is None or (k[0] < off + w and off < k[0] + k[1]):
                    if any(isptr(a) for a in v):
                        S.flags.add((addr, 'PTR-IN-READ-SLOT', '%s slot=%s' % (who, k)))
                        for a in v:
                            if isinstance(a, tuple) and a[0] == 'P': S.esc[a[1]].add('ptr-in-read-slot:%s@%s+0x%x' % (who, f.name, addr))
                            if isinstance(a, tuple) and a[0] == 'S': s.frame_escape(f, st, S, 'ptr-in-read-slot:' + who, addr)

    def apply_access(s, f, st, S, ptrs, rng, kind, val, addr, who):
        """apply callee reads/writes (offset relative to the pointer) through the caller atoms ptrs"""
        for a in ptrs:
            if not isptr(a): continue
            for (o, w, *rest) in rng:
                off = None if (a[-1] is None or o is None) else a[-1] + o
                if a[0] == 'P':
                    if kind == 'r': S.reads[a[1]].add((off, w))
                    else: S.writes[a[1]].add((off, w, val if val is not None else rest[0], rest[1] if len(rest) > 1 else '%s+0x%x' % (f.name, addr)))
                else:
                    if kind == 'r': s.read_slots_check(f, st, S, [(off, w)], addr, who)
                    else:
                        v = val if val is not None else rest[0]
                        s.frame_write(f, st, S, a, off, w, v, addr, False, '%s via %s' % (who, rest[1] if len(rest) > 1 else who))

    def subst(s, v, st):
        """callee atoms -> caller atoms (P i o -> caller a_i shifted by o)"""
        out = set()
        for a in v:
            if isinstance(a, tuple) and a[0] == 'P': out |= shift(st.get(ARGS[a[1]]), a[2]) if a[2] is not None else blur(st.get(ARGS[a[1]]))
            elif isinstance(a, tuple) and a[0] == 'S': out.add(X)     # a dangling callee frame address
            else: out.add(a)
        return cap(out)

    def call(s, f, i, st, S, tgt, record, tail=False):
        addr = f.ins[i][0]
        argv = {r: st.get(r) for r in ARGS}
        mem_at_call = dict(st.m)
        desc = None
        rets = frozenset({X}); rets1 = None
        extra_ret = set()
        if isinstance(tgt, Fn):
            desc = tgt.name
            s.callers[id(tgt)].add(id(f))
            U = s.SUM[id(tgt)]
            for k, r in enumerate(ARGS):
                v = argv[r]
                if not any(isptr(a) for a in v): continue
                if U.esc[k]: s.esc_ptrs(f, st, v, S, 'callee-escape:%s:%s[%s]' % (tgt.name, r, sorted(U.esc[k])[0]), addr)
                s.apply_access(f, st, S, v, list(U.reads[k]), 'r', None, addr, tgt.name)
                wr = [(o, w, s.subst(vals, State(argv)), site) for (o, w, vals, site) in U.writes[k]]
                s.apply_access(f, st, S, v, wr, 'w', None, addr, tgt.name)
            rets = s.subst(U.ret[0], State(argv)) or frozenset({X}); rets1 = s.subst(U.ret[1], State(argv)) or frozenset({X})
        elif isinstance(tgt, tuple) and tgt[0] == 'OS':
            nm, n, var = s.osi.get(str(tgt[1]), ['?%d' % tgt[1], 8, True])
            desc = 'osi:%s' % nm
            n = 8 if var else n
            for k in range(n):
                v = argv[ARGS[k]]
                if not any(isptr(a) for a in v): continue
                if nm in OSI_QUIET:
                    # _log_write/_log_writev only format their arguments: no format string in the seven archives
                    # holds a %n conversion (pct_n.py), so what they read can only be printed
                    continue
                mw = s.osi_write.get((nm, k))
                if mw is not None:
                    s.apply_access(f, st, S, v, [(0, mw, frozenset({X}), desc)], 'w', None, addr, desc)
                    continue
                mr = s.osi_read.get((nm, k))
                if mr is not None:
                    s.apply_access(f, st, S, v, [(0, mr)], 'r', None, addr, desc)
                    continue
                s.esc_ptrs(f, st, v, S, 'osi:%s:a%d' % (nm, k), addr)
        elif isinstance(tgt, tuple) and tgt[0] == 'EXT':
            nm = tgt[1]; desc = nm
            e = s.ext.get(nm)
            if e is None:
                for r in ARGS:
                    if any(isptr(a) for a in argv[r]): s.esc_ptrs(f, st, argv[r], S, 'extern-untabled:%s:%s' % (nm, r), addr)
            else:
                n = e['nargs']
                for k in range(8):
                    v = argv[ARGS[k]]
                    if not any(isptr(a) for a in v): continue
                    if k < n: fl = e['args'][k]
                    elif e.get('variadic'): fl = e.get('varargs', {})
                    else: continue
                    if not fl: s.esc_ptrs(f, st, v, S, 'ext-scalar-got-ptr:%s:a%d' % (nm, k), addr) if False else None; continue
                    if fl.get('retain') or fl.get('wdeep') or ('xfer' in fl):
                        s.esc_ptrs(f, st, v, S, 'ext-retain:%s:a%d' % (nm, k), addr)
                    # reads: unknown extent unless a constant length is given
                    ln = None
                    if e.get('len_args'):
                        c = consts(argv[ARGS[e['len_args'][0]]])
                        if c and len(c) == 1 and 0 <= c[0] <= 4096: ln = c[0]
                    if (fl.get('ptr') and not fl.get('write')) or fl.get('cesc'):
                        rr = [(0, ln) if ln is not None and not fl.get('cesc') else (None, 1)]
                        if not fl.get('cesc') and e.get('ret') == 'unknown':
                            # an external that only reads (no keep, no content escape): frame contents it loads
                            # can come back only in its return value
                            for a in v:
                                if isinstance(a, tuple) and a[0] == 'S':
                                    for (ko, kw), vv in st.m.items():
                                        if ko == '?' or a[1] is None or rr[0][0] is None or (ko < a[1] + rr[0][1] and a[1] < ko + kw):
                                            extra_ret.update(x for x in blur(vv) if isptr(x))
                            s.apply_access(f, st, S, frozenset(a for a in v if not (isinstance(a, tuple) and a[0] == 'S')), rr, 'r', None, addr, nm)
                        else:
                            s.apply_access(f, st, S, v, rr, 'r', None, addr, nm)
                    wr = fl.get('write')
                    if wr:
                        if e.get('kind') == 'zero': val = frozenset({('C', 0)}) if ln is not None else frozenset({X})
                        elif e.get('kind') == 'copy':
                            val = {X}
                            for a in argv['a1']:
                                if isinstance(a, tuple) and a[0] == 'S':
                                    if a[1] is None or ln is None: val |= s.frame_read(st, None, 4)
                                    else:
                                        for (ko, kw), vv in st.m.items():
                                            if ko == '?' or (ko < a[1] + ln and a[1] < ko + kw): val |= vv
                            val = cap(val)
                        else: val = frozenset({X}) if fl.get('wval', 'data') == 'data' else frozenset({X})
                        if wr == 'any': rng = [(0, ln, val, nm)] if ln is not None and e.get('kind') in ('zero', 'copy') else [(None, 1, val, nm)]
                        else: rng = [(o, w, val, nm) for o, w in wr]
                        rng = [x for x in rng if x[1] != 0]
                        s.apply_access(f, st, S, v, rng, 'w', None, addr, nm)
                r_ = e.get('ret')
                if isinstance(r_, dict):
                    rets = set()
                    for j in r_['derived']: rets |= argv[ARGS[j]] if r_.get('offset') == 'same' else blur(argv[ARGS[j]])
                    rets = frozenset(rets | {X})
                rets = cap(rets | extra_ret)
        else:
            desc = 'indirect'
            s.unres['indirect'] += 1
            for r in ARGS:
                if any(isptr(a) for a in argv[r]): s.esc_ptrs(f, st, argv[r], S, 'indirect-call:%s' % r, addr)
        if record is not None:
            record.setdefault('calls', []).append((addr, desc, {r: argv[r] for r in ARGS if any(isptr(a) for a in argv[r])},
                                                  mem_at_call))
        for r in CALLER: st.r[r] = frozenset({X})
        st.r['a0'] = rets; st.r['a1'] = rets if rets1 is None else rets1
        if tail:
            S.ret = (cap(S.ret[0] | st.r['a0']), cap(S.ret[1] | st.r['a1']))
        return desc

    # ------------------------------------------------------------------ one instruction
    def step(s, f, i, st, S, record):
        addr, op, o = f.ins[i]
        ops = [x.strip() for x in o.split(',')] if o else []
        rel = f.rel.get(addr, [])
        relt = {t: sym for t, sym in rel}

        def setr(r, v):
            if r != 'zero': st.r[r] = cap(v)

        def target(x):
            return int(x.split()[0], 16)

        if op in CBR:
            t = target(ops[-1])
            if i + 1 >= len(f.ins): return [t]
            # refine constant sets on both edges (sound: only constants that contradict the edge are removed)
            regs = ops[:-1]
            if len(regs) == 1: regs = [regs[0], 'zero']
            ra_, rb_ = regs
            if op in ('blez', 'bgez', 'bltz', 'bgtz'):
                ra_, rb_ = regs[0], 'zero'
            rel_ = {'beq': '==', 'beqz': '==', 'bne': '!=', 'bnez': '!=', 'blt': '<', 'bltz': '<', 'bge': '>=',
                    'bgez': '>=', 'bltu': '<u', 'bgeu': '>=u', 'bgt': '>', 'bgtz': '>', 'ble': '<=', 'blez': '<=',
                    'bgtu': '>u', 'bleu': '<=u'}[op]
            neg_ = {'==': '!=', '!=': '==', '<': '>=', '>=': '<', '<u': '>=u', '>=u': '<u', '>': '<=', '<=': '>',
                    '>u': '<=u', '<=u': '>u'}
            stt, stf = st.copy(), st
            out_ = []
            if refine(stt, ra_, rb_, rel_): out_.append(('ST', t, stt))
            if refine(stf, ra_, rb_, neg_[rel_]): out_.append(('ST', f.ins[i + 1][0], stf))
            return out_
        if op == 'j':
            if 'R_RISCV_JAL' in relt and not relt['R_RISCV_JAL'].startswith('.L'):
                g = s.resolve(f, relt['R_RISCV_JAL'])
                s.call(f, i, st, S, g if g else ('EXT', relt['R_RISCV_JAL']), record, tail=True)
                return None
            return [target(ops[0])]
        if op == 'jal':
            sym = relt.get('R_RISCV_JAL')
            if len(ops) == 1 or ops[0] == 'ra':
                g = s.resolve(f, sym) if sym else None
                s.call(f, i, st, S, g if g else ('EXT', sym), record)
                return 'fall'
            return [target(ops[-1])]
        if op == 'ret':
            S.ret = (cap(S.ret[0] | st.get('a0')), cap(S.ret[1] | st.get('a1')))
            return None
        if op in ('jalr', 'jr'):
            reg = ops[-1] if ops else 'ra'
            mm = MEMOP.match(reg)
            if mm: reg = mm.group(2)
            v = st.get(reg)
            tail = op == 'jr'
            if tail and reg == 'ra':
                S.ret = (cap(S.ret[0] | st.get('a0')), cap(S.ret[1] | st.get('a1'))); return None
            # sorted: the order of the call records must not depend on set iteration (PYTHONHASHSEED)
            fnv = sorted(a for a in v if isinstance(a, tuple) and a[0] == 'FN')
            osv = sorted(a for a in v if isinstance(a, tuple) and a[0] == 'OS')
            if tail and v and all(isinstance(a, tuple) and a[0] == 'GV' and a[1].startswith('.L') for a in v) and f.jt:
                return sorted(set(f.jt))
            if fnv and len(v) == 1:
                g = s.resolve(f, fnv[0][1])
                s.call(f, i, st, S, g if g else ('EXT', re.sub(r'^\.text\.', '', fnv[0][1])), record, tail)
            elif osv and len(v) == len(osv):
                for a in osv: s.call(f, i, st.copy(), S, a, record, tail) if len(osv) > 1 else None
                s.call(f, i, st, S, osv[0], record, tail)
            else:
                if tail and f.jt:
                    S.flags.add((addr, 'JR-UNCLASSIFIED', fmt(v)))
                    s.call(f, i, st.copy(), S, None, record, True)
                    return sorted(set(f.jt))
                s.call(f, i, st, S, None, record, tail)
            return None if tail else 'fall'
        if op == 'auipc':
            if 'R_RISCV_CALL' in relt or 'R_RISCV_CALL_PLT' in relt:
                setr(ops[0], frozenset({('FN', relt.get('R_RISCV_CALL') or relt.get('R_RISCV_CALL_PLT'))}))
            elif 'R_RISCV_PCREL_HI20' in relt: setr(ops[0], frozenset({('H', relt['R_RISCV_PCREL_HI20'])}))
            else: setr(ops[0], frozenset({X}))
            return 'fall'
        if op == 'lui':
            if 'R_RISCV_HI20' in relt: setr(ops[0], frozenset({('H', relt['R_RISCV_HI20'])}))
            else: setr(ops[0], frozenset({('C', s32(int(ops[1], 0) << 12))}))
            return 'fall'
        if op == 'li':
            setr(ops[0], frozenset({('C', s32(int(ops[1], 0)))})); return 'fall'
        if op in ('mv', 'addi') and ('R_RISCV_LO12_I' in relt):
            setr(ops[0], frozenset({('G', relt['R_RISCV_LO12_I'], 0)})); return 'fall'
        if op == 'mv':
            setr(ops[0], st.get(ops[1])); return 'fall'
        if op == 'addi':
            setr(ops[0], shift(st.get(ops[1]), int(ops[2], 0))); return 'fall'
        if op in LOADS:
            w = LOADS[op]
            m = MEMOP.match(ops[1]); imm, base = int(m.group(1)), m.group(2)
            if 'R_RISCV_LO12_I' in relt:
                sym = relt['R_RISCV_LO12_I']
                setr(ops[0], frozenset({('OB',)}) if sym == 'g_osi_funcs_p' else frozenset({('GV', sym)})); return 'fall'
            out = set()
            for a in st.get(base):
                if isinstance(a, tuple) and a[0] == 'S':
                    v = s.frame_read(st, None if a[1] is None else a[1] + imm, w)
                    out |= (v if w == 4 else (blur(v) | {X}))
                elif isinstance(a, tuple) and a[0] == 'P':
                    S.reads[a[1]].add((None if a[2] is None else a[2] + imm, w)); out.add(X)
                elif isinstance(a, tuple) and a[0] == 'OB': out.add(('OS', imm))
                elif isinstance(a, tuple) and a[0] == 'G': out.add(('GV', a[1]))
                else: out.add(X)
            setr(ops[0], frozenset(out)); return 'fall'
        if op in STORES:
            w = STORES[op]
            m = MEMOP.match(ops[1]); imm, base = int(m.group(1)), m.group(2)
            val = st.get(ops[0])
            if w < 4:
                c = consts(val)
                val = frozenset({('C', x & ((1 << (8 * w)) - 1)) for x in c}) if c is not None else (blur(val) | {X})
            bv = st.get(base)
            if 'R_RISCV_LO12_S' in relt:
                if any(isptr(a) for a in val): s.esc_ptrs(f, st, val, S, 'store-to-global:%s' % relt['R_RISCV_LO12_S'], addr)
                return 'fall'
            strong = len(bv) == 1
            for a in bv:
                if isinstance(a, tuple) and a[0] == 'S':
                    s.frame_write(f, st, S, a, None if a[1] is None else a[1] + imm, w, val, addr, strong, 'store')
                elif isinstance(a, tuple) and a[0] == 'P':
                    S.writes[a[1]].add((None if a[2] is None else a[2] + imm, w, val, '%s+0x%x' % (f.name, addr)))
                else:
                    if any(isptr(x) for x in val): s.esc_ptrs(f, st, val, S, 'store-through-%s' % (a[0] if isinstance(a, tuple) else a), addr)
            return 'fall'
        # ALU
        if not ops: return 'fall'
        rd = ops[0]
        srcs = [st.get(x) for x in ops[1:] if x in REGS]
        imms = [x for x in ops[1:] if x not in REGS and re.fullmatch(r'-?(0x[0-9a-f]+|\d+)', x)]
        if op == 'add' and len(srcs) == 2:
            out = set()
            for a in srcs[0]:
                for b in srcs[1]:
                    pa = isinstance(a, tuple) and a[0] in ('S', 'P', 'G')
                    pb = isinstance(b, tuple) and b[0] in ('S', 'P', 'G')
                    ca = isinstance(a, tuple) and a[0] == 'C'
                    cb = isinstance(b, tuple) and b[0] == 'C'
                    if ca and cb: out.add(('C', s32(a[1] + b[1])))
                    elif pa and cb: out |= shift({a}, b[1])
                    elif pb and ca: out |= shift({b}, a[1])
                    elif pa or pb: out |= blur({x for x, px in ((a, pa), (b, pb)) if px})
                    else: out.add(X)
            setr(rd, frozenset(out)); return 'fall'
        if op == 'sub' and len(srcs) == 2:
            out = set()
            for a in srcs[0]:
                for b in srcs[1]:
                    if isinstance(a, tuple) and a[0] == 'C' and isinstance(b, tuple) and b[0] == 'C': out.add(('C', s32(a[1] - b[1])))
                    elif isinstance(b, tuple) and b[0] == 'C' and isptr(a): out |= shift({a}, -b[1])
                    else: out |= blur({a, b})
            setr(rd, frozenset(out)); return 'fall'
        # constant folding for a few ops; pointers keep pointer-ness at an unknown offset
        allsrc = frozenset().union(*srcs) if srcs else frozenset()
        out = set(blur(allsrc)) if any(isinstance(a, tuple) and a[0] in ('S', 'P', 'G') for a in allsrc) else set()
        cs = [consts(x) for x in srcs]
        val = None
        if op in ('seqz', 'snez', 'slt', 'sltu', 'slti', 'sltiu', 'sltz', 'sgtz'): out = {('C', 0), ('C', 1)}
        elif all(c is not None for c in cs) and len(cs) >= 1 and all(len(c) <= 96 for c in cs):
            res = set()
            try:
                import itertools
                for combo in itertools.product(*cs):
                    a = combo[0] & 0xffffffff
                    b = (combo[1] if len(combo) > 1 else int(imms[0], 0) if imms else 0) & 0xffffffff
                    r = {'slli': lambda: a << (b & 31), 'sll': lambda: a << (b & 31), 'srli': lambda: a >> (b & 31),
                         'srl': lambda: a >> (b & 31), 'srai': lambda: s32(a) >> (b & 31), 'sra': lambda: s32(a) >> (b & 31),
                         'andi': lambda: a & b, 'and': lambda: a & b, 'ori': lambda: a | b, 'or': lambda: a | b,
                         'xori': lambda: a ^ b, 'xor': lambda: a ^ b, 'zext.b': lambda: a & 0xff, 'zext.h': lambda: a & 0xffff,
                         'neg': lambda: -a, 'not': lambda: ~a, 'mul': lambda: a * b,
                         'sext.b': lambda: s32((a & 0xff) - ((a & 0x80) << 1)), 'sext.h': lambda: s32((a & 0xffff) - ((a & 0x8000) << 1))}.get(op)
                    if r is None: raise KeyError
                    res.add(('C', s32(r())))
                out |= res
            except KeyError:
                out.add(X)
        else: out.add(X)
        setr(rd, frozenset(out))
        return 'fall'


record_hook = [None]


def _cmp(a, b, rel):
    ua, ub = a & 0xffffffff, b & 0xffffffff
    return {'==': a == b, '!=': a != b, '<': s32(a) < s32(b), '>=': s32(a) >= s32(b), '>': s32(a) > s32(b),
            '<=': s32(a) <= s32(b), '<u': ua < ub, '>=u': ua >= ub, '>u': ua > ub, '<=u': ua <= ub}[rel]


def refine(st, ra, rb, rel):
    """on an edge where `ra rel rb` holds: drop constants of one side that no constant of the other side
    satisfies, when the other side is all constants (X may be anything, so it is never dropped)"""
    va, vb = st.get(ra), st.get(rb)
    ca, cb = consts(va), consts(vb)
    swap = {'<': '>', '>': '<', '<=': '>=', '>=': '<=', '<u': '>u', '>u': '<u', '<=u': '>=u', '>=u': '<=u', '==': '==', '!=': '!='}
    if cb is not None and ra != 'zero':
        nv = frozenset(a for a in va if not (isinstance(a, tuple) and a[0] == 'C') or any(_cmp(a[1], y, rel) for y in cb))
        if not nv: return False
        st.r[ra] = nv
    if ca is not None and rb != 'zero':
        nv = frozenset(b for b in vb if not (isinstance(b, tuple) and b[0] == 'C') or any(_cmp(b[1], x, swap[rel]) for x in ca))
        if not nv: return False
        st.r[rb] = nv
    return True


def fmt(v):
    def one(a):
        if a == X: return 'X'
        if a[0] == 'C': return str(a[1])
        if a[0] == 'S': return 'sp%+d' % a[1] if a[1] is not None else 'sp+?'
        if a[0] == 'P': return 'a%d%s' % (a[1], ('%+d' % a[2]) if a[2] is not None else '+?')
        if a[0] == 'G': return '&%s%s' % (a[1], ('+%d' % a[2]) if a[2] else ('' if a[2] == 0 else '+?'))
        return '%s(%s)' % (a[0], ','.join(map(str, a[1:])))
    return '{' + ','.join(sorted(one(a) for a in v)) + '}'


def solve(A, fns, log):
    """bottom-up: a function is re-analysed when a callee's summary changes; the worklist is ordered by
    call-graph postorder (callees first), so most functions are analysed once or twice."""
    import heapq
    byid = {id(f): f for f in fns}
    # postorder from the call relocations
    calls = {}
    for f in fns:
        cs = []
        for ad, rl in sorted(f.rel.items()):
            for t, sym in rl:
                if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL') and not sym.startswith('.L'):
                    g = A.resolve(f, sym)
                    if g is not None and id(g) in byid: cs.append(g)
        calls[id(f)] = cs
    pos, seen = {}, set()
    for root in fns:
        if id(root) in seen: continue
        stack = [(root, iter(calls[id(root)]))]; seen.add(id(root))
        while stack:
            f, it_ = stack[-1]
            nxt = next(it_, None)
            if nxt is None:
                pos[id(f)] = len(pos); stack.pop()
            elif id(nxt) not in seen:
                seen.add(id(nxt)); stack.append((nxt, iter(calls[id(nxt)])))
    heap = [(pos[id(f)], id(f)) for f in fns]; heapq.heapify(heap); inq = set(id(f) for f in fns)
    n = 0
    while heap:
        _, k = heapq.heappop(heap); inq.discard(k)
        f = byid[k]; n += 1
        import time as _t; t0 = _t.time()
        new = A.analyse(f)
        if _t.time() - t0 > 3: log('# slow: %s %.1fs' % (f.name, _t.time() - t0))
        if new.key() != A.SUM[k].key():
            A.SUM[k] = new
            for c in A.callers[k]:
                if c in byid and c not in inq: heapq.heappush(heap, (pos[c], c)); inq.add(c)
        if n % 200 == 0: log('# %d analyses, %d queued' % (n, len(heap)))
        if n > 40 * len(fns): log('# NOT CONVERGED'); return False
    log('# converged after %d analyses' % n)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lst', required=True)
    ap.add_argument('--archives', default='libmesh,libnet80211,libpp,libcore,libespnow,libsmartconfig,libwapi')
    ap.add_argument('--root', default='mesh_nwk_task_main')
    ap.add_argument('--frame', type=int, default=None, help='frame size of the root (watch offsets are sp-relative after the prologue)')
    ap.add_argument('--watch', action='append', default=[], help='OFF:LEN, sp-relative after the prologue')
    ap.add_argument('--osi-arity', required=True)
    ap.add_argument('--ext-table', required=True)
    ap.add_argument('--osi-write', action='append', default=[], help='SLOTNAME:ARG:LEN: the slot writes LEN bytes (scalar data) at +0 of argument ARG')
    ap.add_argument('--osi-read', action='append', default=[], help='SLOTNAME:ARG:LEN: the slot only reads (copies out) LEN bytes at +0 of argument ARG and keeps nothing')
    ap.add_argument('--summary', action='append', default=[], help='FN: also print the summaries of FN (every argument register)')
    ap.add_argument('--report-push', default='esp_mesh_push_to_nwk_queue')
    ap.add_argument('--mutate', default=None, help='control: FILE of operand edits "archive|FN|ADDR|imm|OLD|NEW" (the last operand, an '
                    'immediate, OLD -> NEW) or "archive|FN|ADDR|off|OLD|NEW" (the memory operand\'s offset OLD -> NEW)')
    ap.add_argument('--json', default=None)
    A_ = ap.parse_args()
    log = lambda m: print(m, file=sys.stderr)
    muts = []
    if A_.mutate:
        for l in open(A_.mutate):
            if l.strip() and not l.startswith('#'): muts.append(l.rstrip('\n').split('|'))

    def mutate(nm, lines):
        if not muts: return lines
        out, sec = [], None
        for line in lines:
            m = re.match(r'^Disassembly of section \.text\.(\S+):', line)
            if m: sec = m.group(1)
            for (a, fn, ad, kind, old, new) in muts:
                if a == nm and fn == sec:
                    m2 = INS.match(line)
                    if m2 and int(m2.group(1), 16) == int(ad, 16):
                        head, _, tail = line.rpartition('\t')
                        ops = tail.split('#')[0].strip().split(',')
                        if kind == 'imm':
                            assert ops[-1] == old, (line, old); ops[-1] = new
                        else:
                            mm = MEMOP.match(ops[-1]); assert mm and mm.group(1) == old, (line, old)
                            ops[-1] = '%s(%s)' % (new, mm.group(2))
                        line = head + '\t' + ','.join(ops)
                        log('# MUTATED %s %s+%s: %s %s -> %s' % (a, fn, ad, kind, old, new))
            out.append(line)
        return out
    fns, bymem, glob, _ = load(A_.lst, A_.archives.split(','), mutate)
    osi = json.load(open(A_.osi_arity))
    ext = json.load(open(A_.ext_table))['functions']
    ow = {}
    for x in A_.osi_write:
        n, k, l = x.split(':'); ow[(n, int(k))] = int(l)
    orr = {}
    for x in A_.osi_read:
        n, k, l = x.split(':'); orr[(n, int(k))] = int(l)
    A = Analyzer(fns, bymem, glob, osi, ext, ow, orr)
    # analyse the direct-call closure of the root (indirect calls are escapes, so nothing else can be reached
    # with a root frame address)
    def closure_of(starts):
        seen, q = set(), list(starts)
        while q:
            f = q.pop()
            if id(f) in seen: continue
            seen.add(id(f))
            for ad, rl in f.rel.items():
                for t, sym in rl:
                    if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL') and not sym.startswith('.L'):
                        g = A.resolve(f, sym)
                        if g is not None and id(g) not in seen: q.append(g)
        return seen
    root_only = closure_of([glob[A_.root][0]])
    seen = closure_of([glob[A_.root][0]] + [glob[x][0] for x in A_.summary])
    cl = [f for f in fns if id(f) in seen]
    log('# root call closure: %d functions (%d with the --summary functions added)' % (len(root_only), len(seen)))
    conv = solve(A, cl, log)
    root = glob[A_.root][0]
    # frame size from the prologue
    fr = A_.frame
    if fr is None:
        a, op, o = root.ins[0]; assert op == 'addi' and o.startswith('sp,sp,-'), root.ins[0]; fr = -int(o.split(',')[2])
    watch = []
    for x in A_.watch:
        o, l = x.split(':'); watch.append((int(o) - fr, int(o) - fr + int(l), int(o), int(l)))
    stores = []

    def hook(f, addr, off, w, val, src):
        if f is not root or off is None: return
        for lo, hi, so, sl in watch:
            if off < hi and lo < off + w: stores.append((addr, off + fr, w, fmt(val), src))
    record_hook[0] = hook
    rec = {}
    RS = A.analyse(root, rec)
    record_hook[0] = None
    out = collections.OrderedDict()
    print('# p39flow: root %s frame %d, %d functions, root call closure %d (%d analysed with the --summary functions), converged=%s'
          % (A_.root, fr, len(fns), len(root_only), len(seen), conv))
    print('## WATCHED STORES (root frame, sp-relative after prologue: site, offset, width, values, source)')
    for x in sorted(set(stores)): print('STORE\t%s+0x%x\tsp+%d\t%d\t%s\t%s' % (A_.root, x[0], x[1], x[2], x[3], x[4]))
    print('## ROOT FLAGS (unknown-offset frame writes, frame escapes, pointer-in-read-slot, outside-frame)')
    for (addr, kind, det) in sorted(RS.flags): print('%s\t%s+0x%x\t%s' % (kind, A_.root, addr, det))
    # transitive closure: (callee, reg) pairs that receive a root frame address
    print('## CLOSURE ((function, register) pairs receiving a root frame address, transitively)')
    seen = {}
    q = []
    for (addr, desc, regs, mem) in rec.get('calls', []):
        for r, v in regs.items():
            if any(isinstance(a, tuple) and a[0] == 'S' for a in v):
                q.append((desc, r, '%s+0x%x' % (A_.root, addr), fmt(v)))
    closure = []
    while q:
        desc, r, via, val = q.pop(0)
        key = (desc, r)
        if key in seen: continue
        seen[key] = via
        g = glob.get(desc, [None])[0] if desc else None
        if g is None:
            closure.append((desc, r, via, val, 'not analysed (external/OS adapter/indirect: modelled at the call)', '', '', ''))
            continue
        k = ARGS.index(r); U = A.SUM[id(g)]
        rd = ','.join(sorted('%s:%d' % ('?' if o is None else o, w) for o, w in U.reads[k])) or '-'
        wr = ','.join(sorted('%s:%d=%s' % ('?' if o is None else o, w, fmt(v)) for o, w, v, site in U.writes[k])) or '-'
        es = ';'.join(sorted(U.esc[k])) or '-'
        closure.append((desc, r, via, val, 'summary', rd, wr, es))
        # follow: calls inside g that pass P(k) atoms
        rec2 = {}
        A.analyse(g, rec2)
        for (addr2, desc2, regs2, mem2) in rec2.get('calls', []):
            for r2, v2 in regs2.items():
                if any(isinstance(a, tuple) and a[0] == 'P' and a[1] == k for a in v2):
                    q.append((desc2, r2, '%s+0x%x' % (g.name, addr2), fmt(v2)))
    for c in sorted(closure, key=lambda c: tuple(str(x) for x in c)): print('CALLEE\t' + '\t'.join(str(x) for x in c))
    for nm in A_.summary:
        g = glob[nm][0]; U = A.SUM[id(g)]
        for k in range(8):
            rd = ','.join(sorted('%s:%d' % ('?' if o is None else o, w) for o, w in U.reads[k])) or '-'
            wr = ','.join(sorted('%s:%d=%s' % ('?' if o is None else o, w, fmt(v)) for o, w, v, site in U.writes[k])) or '-'
            print('SUMMARY\t%s\ta%d\treads=%s\twrites=%s\tescape=%s\tret=%s/%s' % (nm, k, rd, wr, ';'.join(sorted(U.esc[k])) or '-', fmt(U.ret[0]), fmt(U.ret[1])))
    print('## FRAME SLOTS HOLDING ADDRESSES (root, at each call)')
    for (addr, desc, regs, mem) in rec.get('calls', []):
        ps = ['%s=%s' % (k, fmt(v)) for k, v in sorted(mem.items(), key=str) if any(isptr(a) for a in v)]
        if ps: print('PTRSLOT\t%s+0x%x\t%s\t%s' % (A_.root, addr, desc, ' '.join(ps)))
    print('## PUSH SITES in root (value of each watched range at the call; a0)')
    for (addr, desc, regs, mem) in rec.get('calls', []):
        if desc != A_.report_push: continue
        a0 = regs.get('a0', frozenset())
        vals = []
        for lo, hi, so, sl in watch:
            vv = set()
            for a in a0:
                if isinstance(a, tuple) and a[0] == 'S' and a[1] == lo:
                    for (ko, kw), v in mem.items():
                        if ko != '?' and ko < hi and lo < ko + kw: vv |= set(v) if (ko, kw) == (lo, hi - lo) else (blur(v) | {X})
                        if ko == '?': vv |= set(v)
            vals.append('sp+%d:%s' % (so, fmt(vv) if vv else '{}'))
        print('PUSH\t%s+0x%x\ta0=%s\t%s' % (A_.root, addr, fmt(a0) if a0 else '{not a frame address}', ' '.join(vals)))
    if A_.json:
        json.dump({'stores': sorted(set(stores)), 'flags': sorted(map(list, RS.flags)), 'closure': closure}, open(A_.json, 'w'), indent=1, default=str)


if __name__ == '__main__':
    main()
