#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Field-sensitive, interior-pointer-aware provenance analysis over RV32 relocatable objects
(n80-pointsto, 2026-12-20). Whole-program, flow-sensitive per function, context-insensitive across
calls, iterated to a global fixpoint.

Abstract values are sets of atoms:
  ('T', type, k)   pointer into a tracked heap object of `type` at byte offset k (k None: unknown)
  ('G', sym, k)    address of a defined global symbol + k (k None: unknown)
  ('S', k)         this function's stack + k
  'X'              anything else: scalars and untracked pointers. Sound only together with ESC:
                   a tracked atom stored where the model loses it (through an X base, an escaped
                   stack slot, an external callee) goes into the global set ESC, and every load the
                   model cannot attribute returns X | ESC. So a tracked object is never hidden in X.

Tracked objects are born at allocation sites given on the command line (--alloc TYPE=OSI_SLOT:SIZE,
e.g. node=372:1008: an indirect call through g_osi_funcs_p's slot with a0 = SIZE). Memory model:
  FM[type][off]  the atoms any store put into that field of any object of the type (weak update);
  GM[sym][off]   globals (weak update);
  stack slots    strong update within a path; loads from a stack whose address escaped add ESC.
Calls: direct calls into the analysed set bind a0-a7 to the callee's parameters (union over call
sites) and a0/a1 to its returns; caller-saved registers become X. Indirect calls (jalr through a
register) and tail jumps (jr) go to every address-taken function (a relocation other than a call
naming it). Functions that something outside the analysed set may call (address-taken, or global
and named by a ROM linker script, or --extern-entry) get parameters X | ESC. Calls to functions
outside the set: memcpy/memmove copy field contents (FM/GM/ESC); memset/bzero write nothing
tracked; other externals receiving a tracked atom record an escape (`ESCAPES`) and put the atom
into ESC.

Every operation on a tracked atom other than addi with a constant (add/sub with a scalar, shifts,
masks) gives an unknown offset ('T', type, None); comparisons give X.

Output: for each --field TYPE:OFF:SIZE, every store and block write whose base may be an atom of
TYPE whose byte range can overlap [OFF, OFF+SIZE): `WRITE`, with the stored value's atoms; and the
`ESCAPES` and `WILD` lists (stores of tracked atoms through X bases). Soundness assumptions are in
../pointsto/README.md (LEMMA-*.md cite them).

  ptsto.py --alloc node=372:1008 --field node:0:4 MEMBER.o... > out.txt"""
import argparse, collections, json, re, subprocess, sys

OBJDUMP = 'riscv32-esp-elf-objdump'; READELF = 'riscv32-esp-elf-readelf'
CAP = 48
WIDEN = 4
CALLER = ['ra', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
ARGS = ['a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
CBR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'}
STORES = {'sw': 4, 'sh': 2, 'sb': 1}
LOADS = {'lw': 4, 'lh': 2, 'lhu': 2, 'lb': 1, 'lbu': 1}
CMP = {'slt', 'sltu', 'slti', 'sltiu', 'seqz', 'snez', 'sltz', 'sgtz'}
COPY = {'memcpy', 'memmove', 'memcpy_s'}
ZERO = {'memset', 'bzero'}
INS = re.compile(r'^\s*([0-9a-f]+):\t[0-9a-f ]+?\s*\t(\S+)\s*(.*)$')
REL = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)')
X = 'X'
import os
DEBUG = os.environ.get('PTSTO_DEBUG')

def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
def ops_of(s): s = re.sub(r'\s*<[^>]*>', '', s.split('#')[0]).strip(); return [o.strip() for o in s.split(',')] if s else []
def symadd(s):
    m = re.fullmatch(r'(.+?)(?:([+-])0x([0-9a-f]+))?', s)
    return m[1], (int(m[3], 16) * (1 if m[2] == '+' else -1) if m[2] else 0)

class Fn:
    def __init__(s, mem, name, sec, lo, hi): s.mem, s.name, s.sec, s.lo, s.hi = mem, name, sec, lo, hi; s.ins = {}

def load_member(path, tag):
    secs = {}
    for l in sh(READELF, '-SW', path).splitlines():
        m = re.match(r'\s*\[\s*(\d+)\]\s+(\S+)', l)
        if m: secs[m[1]] = m[2]
    fsyms, gdefs, und = [], set(), set()
    for l in sh(READELF, '-sW', path).splitlines():
        q = l.split()
        if not (len(q) >= 8 and q[0].endswith(':')): continue
        if q[3] == 'FUNC' and q[6] in secs:
            fsyms.append((secs[q[6]], int(q[1], 16), int(q[2], 0) if not q[2].startswith('0x') else int(q[2], 16), q[7], q[4]))
        if q[6] == 'UND' and q[7]: und.add(q[7])
        elif q[4] in ('GLOBAL', 'WEAK') and q[7]: gdefs.add(q[7])
    fns = {}
    for sec, val, size, name, bind in fsyms:
        fns[(sec, val)] = Fn(tag, name, sec, val, val + size); fns[(sec, val)].bind = bind
    bysec = collections.defaultdict(list)
    for f in fns.values(): bysec[f.sec].append(f)
    cur_sec = None; cur = None; last = None
    for l in sh(OBJDUMP, '-dr', path).splitlines():
        if l.startswith('Disassembly of section '): cur_sec = l[len('Disassembly of section '):-1]; continue
        m = INS.match(l)
        if m and cur_sec:
            a = int(m[1], 16)
            if cur is None or not (cur.sec == cur_sec and cur.lo <= a < cur.hi):
                f = next((g for g in bysec.get(cur_sec, ()) if g.lo <= a < g.hi), None)
            else: f = cur
            cur = f
            if f is None: last = None; continue
            f.ins[a] = dict(a=a, mn=m[2], ops=ops_of(m[3]), rel=[]); last = f.ins[a]; continue
        m = REL.match(l)
        if m and last is not None: last['rel'].append((m[2], m[3]))
    return list(fns.values()), gdefs, und

ROM_SKIP = COPY | ZERO

def load_rom(elf, bound, ld_files):
    """eb lane (n80-pt-eb): the mask-ROM bodies retail runs. `bound`: the names the retail link binds to ROM
    (their archive copies are dropped). Functions: the bodies behind the bound names, closed under direct
    jal/j targets and under ROM function addresses formed in included code (lui+addi). Relocations are
    synthesised: jal/j targets by name (bound names keep their name, other ROM functions get 'rom:NAME',
    memcpy/memset & co. stay external names), lui+use pairs on absolute DRAM addresses by the name the ROM
    linker scripts (or the ROM symbol table) give them, so ROM and archive code share one global model."""
    syms, fstart, objs = {}, {}, []
    for l in sh(READELF, '-sW', elf).splitlines():
        q = l.split()
        if len(q) >= 8 and q[0].endswith(':') and q[0][:-1].isdigit() and q[7]:
            a, sz = int(q[1], 16), int(q[2], 0) if not q[2].startswith('0x') else int(q[2], 16)
            if q[3] == 'FUNC' and sz: fstart[a] = (q[7], sz)
            if q[3] == 'OBJECT' and 0x3fc80000 <= a < 0x3fce0000: objs.append((a, sz, q[7]))
            syms.setdefault(q[7], a)
    names = []
    for ld in ld_files:
        for l in open(ld):
            m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?(\w+)\s*=\s*(0x[0-9a-fA-F]+)', l)
            if m and 0x3fc80000 <= int(m[2], 16) < 0x3fce0000: names.append((int(m[2], 16), 4, m[1]))
    dnames = sorted(set(names) | set(objs))
    def dname(A):
        best = None
        for a, sz, n in dnames:
            if a <= A < a + max(sz, 4) and (best is None or a > best[0]): best = (a, n)
        return (best[1], A - best[0]) if best else ('rom_abs_%08x' % A, 0)
    byaddr = {a: n for a, (n, sz) in fstart.items()}
    def fname(a):
        n = byaddr[a]
        return n if n in bound else ('rom:' + n)
    # trampolines: __call_NAME at the bound address, `j BODY`
    dis = {}
    cur = None
    for l in sh(OBJDUMP, '-d', '--start-address=0x40000000', '--stop-address=0x40060000', elf).splitlines():
        m = INS.match(l)
        if m: dis[int(m[1], 16)] = (m[2], m[3])
    def body(a):
        insns = []
        for b in sorted(x for x in dis if a <= x < a + fstart[a][1]): insns.append((b,) + dis[b])
        return insns
    def jtarget(ops):
        m = re.search(r'([0-9a-f]{8})\s*<([^>+]+)', ops)
        return (int(m[1], 16), m[2]) if m else (None, None)
    roots = [a for a, (n, sz) in fstart.items() if n in bound and 0x40001d80 <= a]
    todo, seen = list(roots), set()
    fns = []
    while todo:
        a = todo.pop()
        if a in seen: continue
        seen.add(a); n = byaddr[a]
        f = Fn('ROM', fname(a), '.rom', a, a + fstart[a][1]); f.bind = 'GLOBAL'
        targets = set()
        for b, mn, ops in body(a):
            if mn in CBR or mn in ('j', 'jal'):
                t, _ = jtarget(ops)
                if t is not None: targets.add(t)
        lui = {}
        for b, mn, ops in body(a):
            o = ops_of(ops); rel = []
            if b in targets: lui = {}
            if mn in ('jal', 'j'):
                t, tn = jtarget(ops)
                if t is not None and not (a <= t < a + fstart[a][1]):
                    if tn.startswith('__call_'): tn = tn[len('__call_'):]
                        # a ROM-internal call through a trampoline: the trampoline jumps to the ROM body
                    if tn in ROM_SKIP: rel.append(('R_RISCV_JAL', tn))
                    elif t in fstart:
                        rel.append(('R_RISCV_JAL', fname(t)))
                        if byaddr[t] not in ROM_SKIP: todo.append(t)
                    elif tn in syms and syms[tn] in fstart:
                        rel.append(('R_RISCV_JAL', fname(syms[tn]))); todo.append(syms[tn])
                    else: rel.append(('R_RISCV_JAL', tn))
            elif mn == 'lui' and len(o) == 2:
                v = int(o[1], 16) << 12
                lui[o[0]] = v - (1 << 32) if v >= 1 << 31 else v
                o = None
            elif mn in STORES or mn in LOADS:
                mm = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]) if len(o) == 2 else None
                if mm and mm[2] in lui:
                    A = (lui[mm[2]] + int(mm[1])) & 0xffffffff
                    if 0x3fc80000 <= A < 0x3fce0000:
                        nm, k = dname(A); rel.append(('R_RISCV_LO12_S' if mn in STORES else 'R_RISCV_LO12_I', '%s%+#x' % (nm, k - int(mm[1])) if k - int(mm[1]) else nm))
            elif mn == 'addi' and len(o) == 3 and o[1] in lui:
                A = (lui[o[1]] + int(o[2])) & 0xffffffff
                if 0x3fc80000 <= A < 0x3fce0000:
                    nm, k = dname(A); rel.append(('R_RISCV_LO12_I', '%s%+#x' % (nm, k) if k else nm))
                elif A in fstart:
                    rel.append(('R_RISCV_LO12_I', fname(A))); todo.append(A)
            # register writes kill a tracked lui value (the lui itself sets it above)
            if mn != 'lui' and o and re.fullmatch(r'[a-z][a-z0-9]*', o[0]) and mn not in STORES and mn not in CBR and mn not in ('j',) :
                lui.pop(o[0], None)
            if mn in ('jal', 'jalr'): lui = {}
            f.ins[b] = dict(a=b, mn=mn, ops=ops_of(ops), rel=rel)
        fns.append(f)
    return fns

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--alloc', action='append', default=[])
    ap.add_argument('--field', action='append', default=[])
    ap.add_argument('--extern-entry', action='append', default=[])
    ap.add_argument('--rom-ld', action='append', default=[])
    ap.add_argument('--dump', default=None)
    ap.add_argument('--osi-arity', default=None, help='osi_arity.py output: argument counts of the OS adapter slots')
    ap.add_argument('--layout', action='append', default=[], help='TYPE=SUB@OFF,SUB@OFF,...: sub-objects of an allocation')
    ap.add_argument('--static-obj', action='append', default=[], help='TYPE=MEMBER_SUFFIX:SYM:STRIDE: a static array of objects')
    ap.add_argument('--rom-elf', default=None, help='eb lane: analyse the mask-ROM bodies retail binds (with --rom-bound)')
    ap.add_argument('--rom-bound', default=None, help='file: names the retail link binds to ROM')
    ap.add_argument('--esc-keep-offsets', action='store_true', help='eb lane, assumption A-EXT: code outside the model copies pointers into --layout/--static-obj objects but does not offset them')
    ap.add_argument('--writes-out', default=None, help='eb lane: every recorded write and the escape set, as JSON')
    ap.add_argument('objs', nargs='+')
    A = ap.parse_args()
    OSI = {int(k): v for k, v in json.load(open(A.osi_arity)).items()} if A.osi_arity else {}
    allocs = {}
    for s in A.alloc:
        # TYPE=SLOT:SIZE, or TYPE=SLOT:*@FN (any size, only at calls inside function FN)
        t, rest = s.split('='); slot, size = rest.split(':', 1)
        if size.startswith('*@'): allocs[(int(slot), '*', size[2:])] = t
        else: allocs[(int(slot), int(size))] = t
    # eb lane (n80-pt-eb): sub-objects. An allocation TYPE is split into sub-objects at fixed offsets;
    # pointer arithmetic with an unknown amount keeps a pointer inside the sub-object it pointed into
    # (assumption A-SUB in eb/README.md): ('T', 'TYPE.SUB', None) is "some offset inside SUB".
    LAYOUT, SUBRANGE = {}, {}
    for s in A.layout:
        t, rest = s.split('='); subs = sorted((int(o), n) for n, o in (x.split('@') for x in rest.split(',')))
        LAYOUT[t] = subs
        for i, (o, n) in enumerate(subs): SUBRANGE[t + '.' + n] = (t, o, subs[i + 1][0] if i + 1 < len(subs) else 1 << 30)
    STATIC, STRIDE = {}, {}
    for s in A.static_obj:
        t, rest = s.split('='); suf, sym, stride = rest.split(':'); STATIC[(suf, sym)] = t; STRIDE[t] = int(stride)
    def subof(t, k):
        sub = None
        for o, n in LAYOUT[t]:
            if k >= o: sub = n
        return t + '.' + (sub or LAYOUT[t][0][1])
    def base_of(t): return SUBRANGE[t][0] if t in SUBRANGE else t
    def gatom(mem, sym, k):
        for (suf, s_), t in STATIC.items():
            if s_ == sym and mem.endswith(suf): return ('T', t, (k or 0) % STRIDE[t])
        return ('G', sym, k)
    funcs, byname, glob_defs = [], collections.defaultdict(list), set()
    BOUND = set(open(A.rom_bound).read().split()) if A.rom_bound else set()
    for i, p in enumerate(A.objs):
        fl, gd, _ = load_member(p, p)
        if A.rom_elf: fl = [f for f in fl if not (f.name in BOUND and f.bind in ('GLOBAL', 'WEAK'))]
        funcs += fl; glob_defs |= gd
        for f in fl: byname[(p, f.name)].append(f); byname[(None, f.name)].append(f) if f.bind in ('GLOBAL', 'WEAK') else None
    if A.rom_elf:
        fl = load_rom(A.rom_elf, BOUND, A.rom_ld)
        funcs += fl
        for f in fl: byname[('ROM', f.name)].append(f); byname[(None, f.name)].append(f)
        print('# ROM: %d functions (%d bound roots)' % (len(fl), len([f for f in fl if f.name in BOUND])), file=sys.stderr)
    def resolve(mem, sym):
        r = byname.get((mem, sym)) or byname.get((None, sym))
        return r[0] if r and len(r) == 1 else (r[0] if r else None)
    rom_names = set()
    for ld in A.rom_ld:
        for l in open(ld):
            m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?(\w+)\s*=\s*0x', l)
            if m: rom_names.add(m[1])
    # address-taken functions: any non-call relocation naming the function's symbol
    taken = set()
    for f in funcs:
        for ins in f.ins.values():
            for t, s in ins['rel']:
                if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP', 'R_RISCV_RELAX'): continue
                g = resolve(f.mem, symadd(s)[0])
                if g is not None and symadd(s)[1] == 0: taken.add(id(g))
    # data relocations (R_RISCV_32 in data sections) also take addresses
    for p in A.objs:
        for l in sh(READELF, '-rW', p).splitlines():
            q = l.split()
            if len(q) >= 5 and q[2] == 'R_RISCV_32':
                g = resolve(p, q[4])
                if g is not None: taken.add(id(g))
    # Anything outside the analysed set (ESP-IDF sources, the application, the mask ROM) can call a
    # global function or an address-taken one: their parameters also get X | ESC.
    entry_ext = {id(f) for f in funcs if id(f) in taken or f.bind in ('GLOBAL', 'WEAK') or f.name in rom_names or f.name in A.extern_entry}
    PARAM = collections.defaultdict(lambda: {r: frozenset() for r in ARGS})
    RET = collections.defaultdict(frozenset)
    FM = collections.defaultdict(lambda: collections.defaultdict(frozenset))
    GM = collections.defaultdict(lambda: collections.defaultdict(frozenset))
    ESCSITES = collections.defaultdict(set); CURLOC = [None]
    ESC = set(); ESCAPES = collections.defaultdict(set); WILD = set(); WRITES = []
    changed = [True]
    # dependency-driven reruns: a function reruns only when something it read changed
    RDEPS = collections.defaultdict(set); DIRTY = set(); CUR = [None]
    FNBYID = {id(f): f for f in funcs}
    def dep(key):
        if CUR[0] is not None: RDEPS[key].add(CUR[0])
    BUMPS = collections.Counter()
    def bump(key):
        changed[0] = True; BUMPS[key[0]] += 1
        if DEBUG == 'bumps' and len(BUMPS) < 10**9 and BUMPS[key[0]] % 500 == 0: print('BUMP', key, file=sys.stderr)
        DIRTY.update(RDEPS.get(key, ()))
    def join(a, b):
        # widening: more than WIDEN distinct offsets of one (kind, object) collapse to an unknown offset,
        # so loops that step a pointer terminate
        if b <= a: return a
        u = a | b
        # eb lane: more than WIDEN distinct constants collapse to X (NULL is kept: A-NULL)
        if sum(1 for x in u if isinstance(x, tuple) and x[0] == 'C') > WIDEN:
            u = frozenset(x for x in u if not (isinstance(x, tuple) and x[0] == 'C' and x[1] != 0)) | {X}
        if len(u) <= WIDEN and not any(isinstance(x, tuple) and ((x[0] in 'TG' and x[2] is None) or (x[0] == 'S' and x[1] is None)) for x in u):
            return u
        u = set(u)
        groups = collections.Counter((('T', subof(x[1], x[2])) if x[0] == 'T' and x[1] in LAYOUT and x[2] is not None else (x[0], x[1])) if x[0] in 'TG' else ('S',) for x in u if isinstance(x, tuple) and x[0] in 'TGS')
        for g, n in groups.items():
            if (g[0] == 'S' and ('S', None) in u) or (g[0] != 'S' and (g[0], g[1], None) in u):
                n = WIDEN + 1   # an unknown offset already covers every offset of that object
            if n > WIDEN:
                if g[0] == 'S': u = {x for x in u if not (isinstance(x, tuple) and x[0] == 'S')} | {('S', None)}
                elif g[0] == 'T' and g[1] in SUBRANGE:
                    u = {x for x in u if not (isinstance(x, tuple) and x[0] == 'T' and (x[1] == g[1] or (x[1] in LAYOUT and x[2] is not None and subof(x[1], x[2]) == g[1])))} | {('T', g[1], None)}
                else: u = {x for x in u if not (isinstance(x, tuple) and x[0] == g[0] and x[1] == g[1])} | {(g[0], g[1], None)}
        return frozenset(u)
    def tracked(v): return {x for x in v if isinstance(x, tuple) and x[0] == 'T'}
    def isptr(x): return isinstance(x, tuple) and x[0] in 'TGS'
    def setRET(f, val):
        nv = join(RET[id(f)], val)
        if nv != RET[id(f)]: RET[id(f)] = nv; bump(('RET', id(f)))
    def esc_add(v, why):
        # an escaped object may be reached at any offset: ESC holds ('T', type, None) only
        t = set()
        for x in tracked(v):
            b = base_of(x[1])
            if A.esc_keep_offsets and (b in LAYOUT or b in STRIDE): t.add(x)
            elif b in LAYOUT: t |= {('T', b + '.' + n, None) for o, n in LAYOUT[b]}
            else: t.add(('T', x[1], None))
        if t: ESCSITES[why].add(CURLOC[0])
        if t and DEBUG == 'esc' and len(ESCSITES[why]) == 1: print('ESC-FIRST', why, CURLOC[0], file=sys.stderr)
        new = t - ESC
        if new: ESC.update(new); bump(('ESC',))
        if t: ESCAPES[why].update(t)
        # closure (eb lane): code outside the model that holds an escaped object can load its fields
        for y in new:
            esc_add(fm_union(y[1]) if (y[2] is None or base_of(y[1]) not in LAYOUT) else fm_union(subof(y[1], y[2])), 'field-of-escaped')
    def unk(x):
        if x[0] == 'T' and x[1] in LAYOUT: return ('T', subof(x[1], x[2]), None) if x[2] is not None else ('T', x[1], None)
        return (x[0], x[1], None)
    def shift(v, d):
        out = set()
        for x in v:
            if isinstance(x, tuple) and x[0] == 'T' and x[2] is not None and d is not None and x[1] in STRIDE: out.add(('T', x[1], (x[2] + d) % STRIDE[x[1]]))
            elif isinstance(x, tuple) and x[0] in 'TG': out.add(x if x[2] is None else (unk(x) if d is None else (x[0], x[1], x[2] + d)))
            elif isinstance(x, tuple) and x[0] == 'S': out.add(('S', None if x[1] is None or d is None else x[1] + d))
            elif isinstance(x, tuple) and x[0] == 'C':
                # NULL plus a small offset stays in the no-access page (A-NULL); any other constant
                # after arithmetic is a plain scalar
                out.add(('C', 0) if x[1] == 0 and d is not None and 0 <= d < 0x1000 else X)
            else: out.add(x)
        return frozenset(out)
    # eb lane: NULL. A constant address below 0x1000 lies in PMP entry 0's no-access region
    # (cpu_region_protect.c): a store there writes nothing and a load reads nothing (assumption A-NULL).
    def isnull(x): return isinstance(x, tuple) and x[0] == 'C' and 0 <= x[1] < 0x1000
    def unknown_off(v): return frozenset((unk(x) if isinstance(x, tuple) and x[0] in 'TG' else (('S', None) if isinstance(x, tuple) and x[0] == 'S' else X)) for x in v)
    def fm_keys(t):
        if t in SUBRANGE:
            b, lo, hi = SUBRANGE[t]; return [k for k in FM[b] if k is not None and lo <= k < hi] or [lo]
        return list(FM[t].keys()) or [0]
    def fm_union(t):
        b = base_of(t); dep(('FM', b))
        return frozenset().union(*[FM[b].get(k, frozenset()) for k in fm_keys(t)])
    def setFM(t, off, v):
        old = FM[t][off]; new = join(old, v)
        if new != old:
            FM[t][off] = new; bump(('FM', t))
            if any(y[0] == 'T' and base_of(y[1]) == t or y[1] == t for y in ESC): esc_add(v, 'field-of-escaped')
    def setGM(s, off, v):
        old = GM[s][off]; new = join(old, v)
        if new != old: GM[s][off] = new; bump(('GM', s))
    def loadfield(base, off, width):
        out = set()
        for x in base:
            if isinstance(x, tuple) and x[0] == 'T': dep(('FM', base_of(x[1]))); dep(('ESC',))
            elif isinstance(x, tuple) and x[0] == 'G': dep(('GM', x[1]))
            else: dep(('ESC',))
            if isinstance(x, tuple) and x[0] == 'T':
                if width != 4: out.add(X); continue
                if x[2] is None: out |= fm_union(x[1]); out.add(X); out |= ESC
                else:
                    k = x[2] + off
                    if x[1] in STRIDE: k %= STRIDE[x[1]]
                    out |= FM[x[1]].get(k, frozenset()) or {X}
                    # eb lane: a field of an object that escaped may also hold what outside code stored
                    if any(y[1] == x[1] or base_of(y[1]) == x[1] for y in ESC): out.add(X); out |= ESC
            elif isinstance(x, tuple) and x[0] == 'G' and x[1] == 'g_osi_funcs_p' and x[2] == 0 and width == 4:
                out.add(('O',))
            elif x == ('O',) and width == 4:
                out.add(('F', off))
            elif isinstance(x, tuple) and x[0] == 'G':
                if width != 4: out.add(X); continue
                if x[2] is None: out |= set().union(*GM[x[1]].values()) if GM[x[1]] else set(); out.add(X)
                else: out |= GM[x[1]].get(x[2] + off, frozenset()) or {X}
            else:
                out.add(X); out |= ESC
        return frozenset(out)
    seen_writes = set()
    def record_write(f, a, kind, base, off, width, val, txt):
        for x in base:
            if isinstance(x, tuple) and x[0] == 'T':
                t, wo = x[1], (x[2] if x[2] is None else x[2] + off)
                if wo is not None and t in STRIDE: wo %= STRIDE[t]
                # a block write through a pointer into a sub-object covers (part of) that sub-object
                if width is None and wo is not None and t in LAYOUT: t, wo = subof(t, wo), None
                key = (f.mem, f.name, a, kind, t, wo, width, tuple(sorted(map(str, val))), txt)
                if key not in seen_writes: seen_writes.add(key); WRITES.append(key)
    TAKEN_FNS = [f for f in funcs if id(f) in taken]
    def callees_indirect(): return TAKEN_FNS
    def run_fn(f):
        addrs = sorted(f.ins)
        if not addrs: return
        nxt = {addrs[i]: (addrs[i + 1] if i + 1 < len(addrs) else None) for i in range(len(addrs))}
        prv = {addrs[i]: (addrs[i - 1] if i > 0 else None) for i in range(len(addrs))}
        start = dict(PARAM[id(f)])
        if id(f) in entry_ext:
            dep(('ESC',))
            for r in ARGS: start[r] = start[r] | frozenset({X}) | frozenset(ESC)
        st0 = ({**{r: frozenset({X}) for r in CALLER + ['s0','s1','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','gp','tp']}, **start, 'sp': frozenset({('S', 0)}), 'zero': frozenset({X})}, {}, False)
        IN = {addrs[0]: st0}; work = [addrs[0]]; inq = {addrs[0]}; labels = set(addrs)
        import heapq
        EMPTY = frozenset(); XS = frozenset({X})
        def jmap(d1, d2, dflt):
            out = dict(d1); ch = False
            for k, b in d2.items():
                a_ = d1.get(k, dflt)
                if a_ is b or b <= a_:
                    if k not in d1: out[k] = a_; ch = True
                    continue
                nv = join(a_, b)
                if k not in d1 or nv != a_: out[k] = nv; ch = True
            for k in d1:
                if k not in d2 and dflt is not EMPTY:
                    nv = join(d1[k], dflt)
                    if nv != d1[k]: out[k] = nv; ch = True
            return out, ch
        def jn(s1, s2):
            r, c1 = jmap(s1[0], s2[0], EMPTY)
            m, c2 = jmap(s1[1], s2[1], XS)
            e = s1[2] or s2[2]
            if not c1 and not c2 and e == s1[2]: return s1
            return (r, m, e)
        rounds = 0
        while work:
            rounds += 1
            if rounds > 3000000: raise SystemExit('no convergence in %s' % f.name)
            if DEBUG == 'slow' and rounds % 20000 == 0: print('SLOW', f.name, rounds, len(addrs), hex(a), {k: sorted(map(str, v_)) for k, v_ in list(st[0].items()) if len(v_) > 2}, {k: sorted(map(str, v_)) for k, v_ in st[1].items()}, file=sys.stderr)
            a = heapq.heappop(work); inq.discard(a); st = IN[a]; CURLOC[0] = (f.name, hex(a)); ins = f.ins[a]; R = dict(st[0]); M = dict(st[1]); escst = st[2]
            mn, o, rel = ins['mn'], ins['ops'], ins['rel']
            if DEBUG and f.name == DEBUG: print('DBG', f.name, hex(a), mn, o, {r: sorted(map(str, R[r])) for r in ('a0', 'a1', 'a5', 's0', 's1', 's5') if r in R}, file=sys.stderr)
            relnames = [(t, s) for t, s in rel if t != 'R_RISCV_RELAX']
            succ = []; v = lambda r: R.get(r, frozenset({X}))
            def setr(r, val):
                if r != 'zero': R[r] = frozenset(val)
            def do_call(target_fns, ext_name):
                def foreign(val):
                    # the caller's stack is not the callee's: a stack address becomes X in the callee
                    # (stores of tracked atoms through it go to ESC, and the caller's escst re-reads ESC)
                    return frozenset((X if isinstance(x, tuple) and x[0] == 'S' else x) for x in val)
                for g in target_fns:
                    P = PARAM[id(g)]
                    for r in ARGS:
                        nv = join(P[r], foreign(v(r)))
                        if nv != P[r]:
                            if DEBUG == 'bumps': print('PARAM', g.name, r, sorted(map(str, nv - P[r]))[:6], file=sys.stderr)
                            P[r] = nv; changed[0] = True; DIRTY.add(id(g))
                    if any(isinstance(x, tuple) and x[0] == 'S' for r in ARGS for x in v(r)):
                        nonlocal escst; escst = True
                        esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                if ext_name is not None:
                    if ext_name in COPY:
                        dst, src = v('a0'), v('a1'); content = set()
                        for x in src:
                            dep(('FM', x[1]) if isinstance(x, tuple) and x[0] == 'T' else ('GM', x[1]) if isinstance(x, tuple) and x[0] == 'G' else ('ESC',)); dep(('ESC',))
                            if isinstance(x, tuple) and x[0] == 'T': content |= fm_union(x[1]) if (x[1] in SUBRANGE or x[2] is None or x[1] not in LAYOUT) else fm_union(subof(x[1], x[2]))
                            elif isinstance(x, tuple) and x[0] == 'G': content |= set().union(*GM[x[1]].values()) if GM[x[1]] else set()
                            elif isinstance(x, tuple) and x[0] == 'S': content |= set().union(*M.values()) if M else set(); content |= ESC
                            else: content |= ESC
                        record_write(f, a, 'COPY:' + ext_name, dst, 0, None, frozenset(content), ext_name)
                        for x in dst:
                            if isinstance(x, tuple) and x[0] == 'T':
                                tt = subof(x[1], x[2]) if (x[1] in LAYOUT and x[2] is not None) else x[1]
                                for off in fm_keys(tt): setFM(base_of(tt), off, frozenset(content))
                                if tt not in SUBRANGE: setFM(x[1], 0, frozenset(content))
                            elif isinstance(x, tuple) and x[0] == 'G': setGM(x[1], x[2] if x[2] is not None else 0, frozenset(content))
                            elif not isnull(x): esc_add(frozenset(content), 'copy-to-untracked')
                    elif ext_name in ZERO:
                        record_write(f, a, 'ZERO:' + ext_name, v('a0'), 0, None, frozenset({X}), ext_name)
                    else:
                        for r in ARGS: esc_add(v(r), 'extern:' + ext_name)
                ret = frozenset({X})
                for g in target_fns: dep(('RET', id(g))); ret = join(ret, RET[id(g)])
                if ext_name is not None: dep(('ESC',)); ret = join(ret, frozenset(ESC))
                for r in CALLER: R[r] = frozenset({X})
                R['a0'] = ret; R['a1'] = ret
            # ---- control flow and calls
            callrel = [s for t, s in relnames if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')]
            if mn == 'auipc' and callrel:
                setr(o[0], {X}); succ = [nxt[a]]
            elif mn in ('jalr', 'jr', 'ret', 'jal', 'j', 'c.j') or mn in CBR:
                prev = f.ins.get(prv[a]) if prv[a] is not None else None
                prevcall = [s for t, s in prev['rel'] if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')] if prev else []
                fslots = [x[1] for x in v(o[0]) if isinstance(x, tuple) and x[0] == 'F'] if mn == 'jalr' and o else []
                sizes = [x[1] for x in v('a0') if isinstance(x, tuple) and x[0] == 'C']
                if mn == 'ret' or (mn == 'jr' and o == ['ra']):
                    setRET(f, frozenset((X if isinstance(x, tuple) and x[0] == 'S' else x) for x in join(v('a0'), v('a1')))); succ = []
                elif fslots:
                    # a call through the OS adapter table: allocation sites (--alloc) return a fresh tracked
                    # object; every other slot is an external callee (ESP-IDF's adapter)
                    born = {allocs[(sl, sz)] for sl in fslots for sz in sizes if (sl, sz) in allocs} | {allocs[(sl, '*', f.name)] for sl in fslots if (sl, '*', f.name) in allocs}
                    # only the slot's declared arguments are passed (variadic or unknown slot: all eight)
                    n = max((8 if (sl not in OSI or OSI[sl][2]) else OSI[sl][1]) for sl in fslots)
                    for r in ARGS[:n]:
                        esc_add(v(r), 'osi-slot:%s' % ','.join(map(str, fslots)))
                        if any(isinstance(x, tuple) and x[0] == 'S' for x in v(r)):
                            escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                    for r in CALLER: R[r] = frozenset({X})
                    # an --alloc TYPE=SLOT:*@FN site returns the new object or NULL; the others keep X
                    star = any((sl, '*', f.name) in allocs for sl in fslots)
                    R['a0'] = frozenset({('T', t, 0) for t in born} | ({('C', 0)} if star and born else {X})); R['a1'] = frozenset({X})
                    succ = [nxt[a]]
                elif mn in ('jalr', 'jr') and prevcall:
                    name = symadd(prevcall[0])[0]; g = resolve(f.mem, name)
                    do_call([g] if g else [], None if g else name)
                    if mn == 'jr':
                        setRET(f, v('a0')); succ = []
                    else: succ = [nxt[a]]
                elif mn == 'jalr' and (len(o) == 1 or o[0] == 'ra'):
                    do_call(callees_indirect(), None); succ = [nxt[a]]
                elif mn == 'jr':
                    # indirect jump: a jump table inside the function, or an indirect tail call
                    do_call(callees_indirect(), None); setRET(f, v('a0')); succ = sorted(labels)
                elif mn in ('j', 'jal') and (mn == 'j' or o[0] == 'zero' or len(o) == 1 and mn == 'j'):
                    tgt = int(o[-1], 16); jrel = [s for t, s in relnames if t in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
                    g = resolve(f.mem, symadd(jrel[0])[0]) if jrel and not jrel[0].startswith('.L') else None
                    if g is not None and g is not f: do_call([g], None); setRET(f, v('a0')); succ = []
                    elif jrel and not jrel[0].startswith('.L') and g is None: do_call([], symadd(jrel[0])[0]); succ = []
                    else: succ = [tgt] if tgt in f.ins else []
                elif mn == 'jal':
                    jrel = [s for t, s in relnames if t in ('R_RISCV_JAL',)]
                    g = resolve(f.mem, symadd(jrel[0])[0]) if jrel else None
                    do_call([g] if g else [], None if g else (symadd(jrel[0])[0] if jrel else '?')); succ = [nxt[a]]
                elif mn in CBR:
                    tgt = int(o[-1], 16); succ = [nxt[a]] + ([tgt] if tgt in f.ins else [])
            else:
                lo = [s for t, s in relnames if t in ('R_RISCV_LO12_I', 'R_RISCV_LO12_S')]
                hi = [s for t, s in relnames if t == 'R_RISCV_HI20']
                succ = [nxt[a]]
                if mn == 'lui' and hi:
                    s_, k = symadd(hi[0]); setr(o[0], {('H', s_, k)})
                elif mn in STORES:
                    val = v(o[0]); m = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]); off, b = int(m[1]), m[2]
                    base = v(b)
                    if lo:
                        s_, k = symadd(lo[0]); base = frozenset({gatom(f.mem, s_, k)})
                    if any(isinstance(x, tuple) and x[0] == 'S' for x in val) and not all(isinstance(x, tuple) and x[0] == 'S' for x in base):
                        escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                    val = frozenset(x for x in val if isptr(x)) | ({X} if any(not isptr(x) for x in val) else set())
                    record_write(f, a, mn, base, off, STORES[mn], val, mn + ' ' + ','.join(o))
                    for x in base:
                        if isinstance(x, tuple) and x[0] == 'T':
                            if mn == 'sw':
                                if x[2] is None:
                                    for kk in fm_keys(x[1]): setFM(base_of(x[1]), kk, val)
                                    WILD.add((f.mem, f.name, a, 'unknown-offset', x[1]))
                                else: setFM(x[1], (x[2] + off) % STRIDE[x[1]] if x[1] in STRIDE else x[2] + off, val)
                        elif isinstance(x, tuple) and x[0] == 'G':
                            if mn == 'sw': setGM(x[1], None if x[2] is None else x[2] + off, val)
                        elif isinstance(x, tuple) and x[0] == 'S':
                            if mn == 'sw' and x[1] is not None:
                                M[x[1] + off] = val
                                if escst: esc_add(val, 'spill-to-escaped-stack')
                            elif mn == 'sw': esc_add(val, 'stack-unknown-slot')
                        elif isnull(x): pass
                        else:
                            if tracked(val): WILD.add((f.mem, f.name, a, 'tracked-through-X', mn)); esc_add(val, 'store-through-untracked')
                    succ = [nxt[a]]
                elif mn in LOADS:
                    m = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]); off, b = int(m[1]), m[2]; base = v(b)
                    if lo:
                        s_, k = symadd(lo[0]); base = frozenset({gatom(f.mem, s_, k)})
                    out = set()
                    for x in base:
                        if isinstance(x, tuple) and x[0] == 'S':
                            if LOADS[mn] != 4: out.add(X)
                            elif x[1] is None: dep(('ESC',)); out |= set().union(*M.values()) if M else set(); out |= {X} | ESC
                            else:
                                out |= M.get(x[1] + off, frozenset({X}))
                                if escst: dep(('ESC',)); out |= ESC
                        elif isnull(x): pass
                        else: out |= loadfield(frozenset({x}), off, LOADS[mn])
                    setr(o[0], out); succ = [nxt[a]]
                elif mn in ('addi', 'mv') and lo:
                    s_, k = symadd(lo[0]); setr(o[0], {gatom(f.mem, s_, k)}); succ = [nxt[a]]
                elif mn == 'li' and len(o) == 2 and re.fullmatch(r'-?\d+', o[1]):
                    setr(o[0], {('C', int(o[1]))}); succ = [nxt[a]]
                elif mn == 'mv':
                    setr(o[0], v(o[1])); succ = [nxt[a]]
                elif mn == 'addi':
                    setr(o[0], shift(v(o[1]), int(o[2]))); succ = [nxt[a]]
                elif mn in ('add', 'sub', 'or', 'xor', 'and'):
                    l1, l2 = v(o[1]), v(o[2]); ptr = {x for x in l1 | l2 if isptr(x)}
                    setr(o[0], (unknown_off(frozenset(ptr)) | {X}) if ptr else {X}); succ = [nxt[a]]
                elif mn in CMP or mn in ('li', 'lui', 'auipc'):
                    if o and o[0]: setr(o[0], {X})
                    succ = [nxt[a]]
                else:
                    if o and re.fullmatch(r'[a-z][a-z0-9]*', o[0]) and mn not in ('fence', 'nop', 'ecall', 'ebreak', 'csrw', 'csrs', 'csrc'):
                        srcs = set().union(*[v(r) for r in o[1:] if re.fullmatch(r'[a-z][a-z0-9]*', r)]) if len(o) > 1 else set()
                        ptr = {x for x in srcs if isptr(x)}
                        setr(o[0], (unknown_off(frozenset(ptr)) | {X}) if ptr else {X})
                    succ = [nxt[a]]
            ns = (R, M, escst)
            for t in succ:
                if t is None or t not in f.ins: continue
                old = IN.get(t); new = ns if old is None else jn(old, ns)
                if old is None or new is not old:
                    IN[t] = new
                    if t not in inq: heapq.heappush(work, t); inq.add(t)
    it = 0
    DIRTY.update(id(f) for f in funcs)
    while DIRTY:
        changed[0] = False; it += 1
        todo = [f for f in funcs if id(f) in DIRTY]; DIRTY.clear()
        for f in todo:
            for k in list(RDEPS):
                RDEPS[k].discard(id(f))
            CUR[0] = id(f); run_fn(f); CUR[0] = None
        print('# pass %d: ESC %d, writes %d' % (it, len(ESC), len(WRITES)), file=sys.stderr)
        if it > 400: raise SystemExit('no global convergence')
    for spec in A.field:
        t, off, size = spec.split(':'); off, size = int(off), int(size)
        print('## FIELD %s +%d..+%d' % (t, off, off + size - 1))
        for w in sorted(WRITES, key=str):
            mem, fn, a, kind, wt, wo, width, val, txt = w
            if wt in SUBRANGE:
                b, lo, hi = SUBRANGE[wt]
                if b != t or not (lo < off + size and off < hi): continue
            elif wt != t: continue
            if wo is None or width is None or (wo < off + size and off < wo + width):
                print('WRITE\t%s\t%s+0x%x\t%s\toff=%s\twidth=%s\tvalue=%s' % (mem.split('/')[-1], fn, a, txt, wo, width, '|'.join(val)))
    print('## ESC (tracked atoms that reached untracked memory):', sorted(map(str, ESC)))
    for why in sorted(ESCAPES): print('ESCAPE\t%s\t%s\t%s' % (why, sorted(map(str, ESCAPES[why])), sorted(ESCSITES[why])[:20]))
    for w in sorted(WILD, key=str): print('WILD\t%s' % (w,))
    if A.writes_out:
        json.dump(dict(writes=[[w[0].split('/')[-1], w[1], w[2], w[3], w[4], w[5], w[6], list(w[7]), w[8]] for w in sorted(WRITES, key=str)],
                       esc=sorted(map(str, ESC)), layout={k: v for k, v in LAYOUT.items()}, subrange=SUBRANGE),
                  open(A.writes_out, 'w'), indent=0)
    if A.dump:
        json.dump({t: {str(k): sorted(map(str, v)) for k, v in m.items()} for t, m in FM.items()}, open(A.dump, 'w'), indent=1)

if __name__ == '__main__':
    main()
