#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Check ext_table.json entries against the machine code the C3 default build runs (pt-arity).

For every entry whose `check` names a body (`rom`: the ESP32-C3 rev3 ROM ELF; `app`: a linked
default-sdkconfig C3 application ELF; `obj`: a member of a pinned archive), this computes a summary
of the body by an argument-label dataflow over its control-flow graph, closed over its direct
callees, and compares it with the entry. The entry must cover the summary:

  arity    entry a-registers a_k with k >= nargs are never read (only saved to the stack and
           restored); variadic entries read any register (va_start spills them);
  retain   an argument (or a pointer derived from it by arithmetic) is stored somewhere other than
           the body's own stack frame or a peripheral register, or handed to an unknown callee
           -> the entry must say retain;
  cesc     a value loaded through an argument is so stored or handed on -> cesc (or retain);
  write    stores through an argument at known offsets -> covered by the entry's write ranges
           ("any" covers all); stores through a value loaded through it -> wdeep;
  ret      a0 carries an argument-derived value -> ret {"derived": [i, ...]}; a value loaded through
           an argument -> ret "unknown";
  mmio     an argument's bits stored into a peripheral register (0x60000000-0x600fffff) are
           listed (MMIO), never counted as a retain: the entry's note must say what the register
           is. DMA address registers would be a retain; none occurs in a passing entry.

Labels: P(i, off) is entry a_i plus off (None: after arithmetic other than addi); C(i) is anything
loaded through a P(i) or C(i) base. Stack slots are tracked by sp offset, peripheral addresses by
lui constants. Calls bind the callee's own summary (computed the same way; ROM names resolve through
the ROM ELF, ROM trampolines are followed); a callee that cannot be resolved, an indirect call or an
indirect jump that receives a label is UNKNOWN and fails the check unless the entry retains that
argument and writes "any" through it.

  ext_check.py --table ext_table.json --rom-elf esp32c3_rev3_rom.elf --app-elf app.elf \
      --obj libphy/*.o [--only NAME...]     -> one line per checked entry; exit 1 on any mismatch
"""
import argparse, collections, json, re, subprocess, sys

OBJDUMP = 'riscv32-esp-elf-objdump'; NM = 'riscv32-esp-elf-nm'
ARGS = ['a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
CALLER = ['ra', 't0', 't1', 't2', 't3', 't4', 't5', 't6'] + ARGS
STORES = {'sw': 4, 'sh': 2, 'sb': 1}
LOADS = {'lw': 4, 'lh': 2, 'lhu': 2, 'lb': 1, 'lbu': 1}
CBR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'}
INS = re.compile(r'^\s*([0-9a-f]+):\t[0-9a-f ]+?\s*\t(\S+)\s*(.*)$')
REL = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)')
MMIO = (0x60000000, 0x60100000)
WIDEN = 4

def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
def ops_of(s):
    tgt = re.search(r'<([^>]+)>', s)
    s = re.sub(r'\s*<[^>]*>', '', s.split('#')[0]).strip()
    return ([o.strip() for o in s.split(',')] if s else []), (tgt[1] if tgt else None)

class Body:
    def __init__(s, name, src): s.name, s.src, s.ins, s.order = name, src, {}, []

class World:
    """Function bodies by name: archive members (relocatable, calls by relocation), the app ELF and
    the ROM ELF (calls by address; ROM trampolines followed)."""
    def __init__(s, rom_elf, app_elf, objs):
        s.rom_elf, s.app_elf, s.objs = rom_elf, app_elf, objs
        s.cache = {}
        s.objsyms = {}
        for p in objs:
            for l in sh(NM, '--defined-only', p).splitlines():
                q = l.split()
                if len(q) == 3 and q[1] in 'Tt': s.objsyms.setdefault(q[2], p)
        s.elfsyms = {}
        for elf in [x for x in (app_elf, rom_elf) if x]:
            d = {}
            s.sized = getattr(s, 'sized', {})
            for l in sh(NM, '-S', '--defined-only', elf).splitlines():
                q = l.split()
                if len(q) == 4 and q[2] in 'Tt':
                    d.setdefault(q[3], int(q[0], 16))
                    if int(q[1], 16) and not q[3].startswith('__call_'): s.sized.setdefault((elf, int(q[0], 16)), q[3])
            # names a ROM linker script binds (absolute symbols at ROM addresses)
            for l in sh(NM, '--defined-only', elf).splitlines():
                q = l.split()
                if len(q) == 3 and q[1] in 'Aa' and 0x40000000 <= int(q[0], 16) < 0x40060000: d.setdefault(q[2], int(q[0], 16))
            s.elfsyms[elf] = d
    def body(s, name, where=None):
        key = (name, where)
        if key in s.cache: return s.cache[key]
        b = None
        order = [where] if where else ['obj', 'app', 'rom']
        for w in order:
            if w == 'obj' and name in s.objsyms: b = s.load_obj(name, s.objsyms[name])
            elif w == 'app' and s.app_elf and name in s.elfsyms[s.app_elf]:
                a = s.elfsyms[s.app_elf][name]
                b = s.load_rom_named(name, a) if 0x40000000 <= a < 0x40060000 else s.load_elf(name, s.app_elf)
            elif w == 'rom' and s.rom_elf and name in s.elfsyms[s.rom_elf]: b = s.load_elf(name, s.rom_elf)
            if b: break
        s.cache[key] = b
        return b
    def load_rom_named(s, name, addr):
        # the app binds NAME to a ROM address: that address is either the body or a `j BODY` trampoline
        for l in sh(OBJDUMP, '-d', '--start-address=%#x' % addr, '--stop-address=%#x' % (addr + 4), s.rom_elf).splitlines():
            m = INS.match(l)
            if m and m[2] in ('j', 'c.j'):
                o, t = ops_of(m[3])
                # the body at the trampoline's target address, by its sized symbol (aliases such as
                # __gtsf2 = __gesf2 have no size of their own)
                tgt = s.sized.get((s.rom_elf, int(o[-1], 16)))
                return s.body(tgt, 'rom') if tgt else None
        return s.body(s.sized.get((s.rom_elf, addr), name), 'rom')
    def parse(s, b, text, rel):
        last = None
        for l in text.splitlines():
            m = INS.match(l)
            if m:
                o, t = ops_of(m[3]); a = int(m[1], 16)
                b.ins[a] = dict(a=a, mn=m[2], ops=o, tgt=t, rel=[]); b.order.append(a); last = b.ins[a]; continue
            m = REL.match(l)
            if m and rel and last is not None: last['rel'].append((m[2], m[3]))
        return b if b.ins else None
    def load_elf(s, name, elf):
        # one full disassembly per ELF, cut by the symbol's [address, address+size)
        if ('dis', elf) not in s.cache:
            lines = collections.defaultdict(list); size = {}
            for l in sh(NM, '-S', '--defined-only', elf).splitlines():
                q = l.split()
                if len(q) == 4 and q[2] in 'Tt': size.setdefault(q[3], (int(q[0], 16), int(q[1], 16)))
            dis = {}
            for l in sh(OBJDUMP, '-d', elf).splitlines():
                m = INS.match(l)
                if m: dis[int(m[1], 16)] = l
            s.cache[('dis', elf)] = (dis, size)
        dis, size = s.cache[('dis', elf)]
        if name not in size: return None
        lo, sz = size[name]
        text = '\n'.join(dis[a] for a in sorted(x for x in dis if lo <= x < lo + sz)) if sz < 0x10000 else ''
        b = s.parse(Body(name, elf.split('/')[-1]), text, False)
        if b: b.elf = elf
        return b
    def words(s, elf, addr, n):
        out = []
        for l in sh(OBJDUMP, '-s', '--start-address=%#x' % addr, '--stop-address=%#x' % (addr + 4 * n), elf).splitlines():
            m = re.match(r'^ ([0-9a-f]{8}) ((?:[0-9a-f]{2,8} ?){1,4})', l)
            if m: out += [int.from_bytes(bytes.fromhex(w), 'little') for w in m[2].split() if len(w) == 8]
        return out
    def load_obj(s, name, p):
        return s.parse(Body(name, p.split('/')[-1]), sh(OBJDUMP, '-dr', '--disassemble=' + name, p), True)

def collapse(labels):
    by = collections.defaultdict(set)
    for x in labels:
        if x[0] == 'P': by[x[1]].add(x[2])
    sps = {x[1] for x in labels if x[0] == 'SP'}
    out = set(x for x in labels if x[0] not in ('P', 'SP'))
    # a pointer stepping through the frame: an unknown slot of it
    out |= {('SP', None)} if (None in sps or len(sps) > WIDEN) else {('SP', k) for k in sps}
    for i, offs in by.items():
        if None in offs or len(offs) > WIDEN: out.add(('P', i, None))
        else: out |= {('P', i, o) for o in offs}
    return frozenset(out)

class Summary:
    def __init__(s): s.f = collections.defaultdict(set); s.uses = set(); s.unknown = []; s.tuses = set()
    def add(s, kind, *x): s.f[kind].add(x)

TOP = 'TOP'
def from_entry(e):
    """an ext_table entry as a callee summary (a callee with an entry is not re-analysed: entries are
    checked one by one, and contract-based entries such as the printf family stop the descent)"""
    S = Summary(); S.src = 'entry'
    n = e['nargs']; var = e.get('variadic', False)
    flags = list(e.get('args', [])) + ([e['varargs']] * (8 - n) if var else [])
    for i, f in enumerate(flags):
        S.uses.add(i)
        if f.get('retain'): S.add('retain', i, 'entry')
        if f.get('cesc'): S.add('cesc', i, 'entry')
        w = f.get('write')
        if w == 'any': S.add('write', i, None, None)
        elif w:
            for lo, sz in w: S.add('write', i, lo, sz)
        if f.get('wdeep'): S.add('wdeep', i)
    k = e.get('kind', 'call')
    if k == 'copy': S.add('xfer', 1, 0, 'entry'); S.add('write', 0, None, None)
    if k in ('zero', 'charw'): S.add('write', 0, None, None)
    rt = e.get('ret')
    if isinstance(rt, dict):
        for i in rt['derived']: S.add('ret', i)
    elif rt == 'unknown':
        for i in range(len(flags)): S.add('retc', i)
    return S

MAXDEPTH = 10
def summarize(world, name, where=None, stack=()):
    # recursion and calls deeper than MAXDEPTH are TOP: they fail the check only if an argument label
    # reaches them (then the entry must retain that argument and write "any" through it)
    if name in stack or len(stack) >= MAXDEPTH: return TOP
    if stack and name in world.table: return from_entry(world.table[name])
    key = ('sum', name, where)
    if key in world.cache: return world.cache[key]
    b = world.body(name, where)
    if b is None: return None
    S = Summary(); S.src = b.src
    addrs = b.order
    nxt = {addrs[i]: addrs[i + 1] if i + 1 < len(addrs) else None for i in range(len(addrs))}
    init = ({r: frozenset({('P', k, 0)}) for k, r in enumerate(ARGS)} | {'sp': frozenset({('SP', 0)}), 'zero': frozenset()}, {}, {})
    IN = {addrs[0]: init}; work = [addrs[0]]
    def lab(R, r): return R.get(r, frozenset())
    def use(L, why):
        for x in L:
            if x[0] == 'P': S.uses.add(x[1])
            elif x[0] == 'C': S.uses.add(x[1])
    def stored(vals, base, K, off, width, a):
        """a store of value labels `vals` to address base+off"""
        sp = [x for x in base if x[0] == 'SP']
        isio = any(x[0] == 'K' and MMIO[0] <= x[1] + off < MMIO[1] for x in base)
        for x in base:
            if x[0] == 'P': S.add('write', x[1], None if x[2] is None else x[2] + off, width)
            elif x[0] == 'C': S.add('wdeep', x[1])
        if not vals: return
        dst = [x for x in base if x[0] in 'PC']
        if isio:
            for v in vals:
                if v[0] in 'PC': S.add('mmio', v[1], hex(a))
            return
        for v in vals:
            if v[0] not in 'PC': continue
            if sp and not dst and len(base) == len(sp): continue      # own frame (handled by caller)
            if dst:
                for d in dst: S.add('xfer' if v[0] == 'C' else 'pstore', v[1], d[1], hex(a))
            else: S.add('retain' if v[0] == 'P' else 'cesc', v[1], hex(a), width)
    def bind_call(R, M, callee, a, tail=False):
        """apply callee summary; returns the labels in a0 afterwards"""
        cs = summarize(world, callee, None, stack + (name,)) if callee else None
        argl = [lab(R, r) for r in ARGS]
        # stack addresses passed to a callee: the frame's slots are reachable through them
        for k, L in enumerate(argl):
            if any(x[0] == 'SP' for x in L): argl[k] = L | frozenset().union(*M.values()) if M else L
        if cs is None or cs is TOP:
            got = [k for k, L in enumerate(argl) if any(x[0] in 'PC' for x in L)]
            if got: S.unknown.append((hex(a), callee or 'indirect', 'TOP' if cs is TOP else 'unresolved', got))
            for L in argl:
                for x in L:
                    if x[0] == 'P': S.add('retain', x[1], hex(a)); S.add('write', x[1], None, None); S.tuses.add(x[1])
                    elif x[0] == 'C': S.add('cesc', x[1], hex(a)); S.add('wdeep', x[1]); S.tuses.add(x[1])
            return frozenset(x for L in argl for x in L if x[0] in 'PC' and False)
        S.calls = getattr(S, 'calls', set()); S.calls.add(callee)
        for k in cs.uses:
            use(argl[k], 'call')
        for k in cs.tuses:
            for x in argl[k]:
                if x[0] in 'PC': S.tuses.add(x[1])
        for kind, xs in cs.f.items():
            if kind in ('jumptable', 'read', 'ret', 'retc'): continue
            for x in xs:
                k = x[0]; L = argl[k]
                for y in L:
                    if y[0] not in 'PC': continue
                    i = y[1]; isP = y[0] == 'P'
                    if kind == 'retain': S.add('retain' if isP else 'cesc', i, hex(a))
                    elif kind == 'cesc': S.add('cesc', i, hex(a))
                    elif kind == 'write':
                        if isP: S.add('write', i, None if (y[2] is None or x[1] is None) else y[2] + x[1], x[2])
                        else: S.add('wdeep', i)
                    elif kind == 'wdeep': S.add('wdeep', i)
                    elif kind == 'mmio': S.add('mmio', i, hex(a))
                    elif kind in ('xfer', 'pstore'):
                        m = x[1]; D = argl[m]
                        sub = ('xfer' if (kind == 'xfer' or not isP) else 'pstore')
                        dsts = [d for d in D if d[0] in 'PC']
                        for d in dsts: S.add(sub, i, d[1], hex(a))
                        if not dsts and not all(d[0] == 'SP' for d in D):
                            S.add('retain' if sub == 'pstore' else 'cesc', i, hex(a))
        ret = set()
        for kind, xs in cs.f.items():
            if kind in ('ret', 'retc'):
                for (k,) in xs:
                    for y in argl[k]:
                        if y[0] == 'P': ret.add(('P', y[1], None) if kind == 'ret' else ('C', y[1]))
                        elif y[0] == 'C': ret.add(('C', y[1]))
        return frozenset(ret)
    def local(t): return t is None or t == name or t.startswith(name + '+') or t.startswith('.L')
    def is_call(ins, a):
        """(callee or '?', tail) for a call or tail jump; None for an intra-function jump"""
        mn, o, t = ins['mn'], ins['ops'], ins['tgt']
        rel = [x for ty, x in ins['rel'] if ty in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP', 'R_RISCV_CALL', 'R_RISCV_CALL_PLT')]
        nm_ = lambda x: re.sub(r'[+-]0x[0-9a-f]+$', '', x)
        if mn in ('jal', 'j', 'c.j'):
            tail = mn != 'jal' or o[0] == 'zero'
            if rel: return None if local(rel[0]) else (nm_(rel[0]), tail)
            if re.fullmatch(r'[0-9a-f]+', o[-1]) and int(o[-1], 16) in b.ins: return None   # inside this body (aliases print another name)
            if t and not local(t): return (nm_(t) if t.endswith('+0x0') or '+' not in t else '?', tail)
            if mn == 'jal' and not tail: return ('?', False)
            return None
        # jalr / jr
        tail = mn == 'jr' or (o and o[0] == 'zero')
        if mn == 'jr' and o == ['ra']: return None
        i = b.order.index(a); prev = b.ins[b.order[i - 1]] if i else None
        pr = [x for ty, x in (prev['rel'] if prev else []) if ty in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')]
        if pr: return (nm_(pr[0]), tail)
        if t and not local(t) and prev is not None and prev['mn'] == 'auipc': return (nm_(t) if '+' not in t else '?', tail)
        return ('?', tail)
    lo_, hi_ = min(addrs), max(addrs) + 4
    def jtab(ins):
        # `jr r` where r was loaded from a constant table address: the table's words that fall inside
        # this function are the successors (read from the ELF). Anything else is not a jump table.
        L = lab(R_cur[0], ins['ops'][0])
        # (a register holding a table word also carries the index's labels; the bounds check before the
        # load is the compiler's: the index stays inside the table)
        if not L or not any(x[0] == 'JT' for x in L) or not getattr(b, 'elf', None): return None
        succ = set()
        for x in [y for y in L if y[0] == 'JT']:
            ws = world.words(b.elf, x[1], 64); k = 0
            while k < len(ws) and lo_ <= ws[k] < hi_ and ws[k] in b.ins: succ.add(ws[k]); k += 1
        return sorted(succ) or None
    R_cur = [None]
    seen = 0
    while work:
        seen += 1
        if seen > 200000: raise SystemExit('no convergence in ' + name)
        a = work.pop(); R0, M0, K0 = IN[a]; R, M, K = dict(R0), dict(M0), dict(K0)
        ins = b.ins[a]; mn, o, t = ins['mn'], ins['ops'], ins['tgt']; R_cur[0] = R
        succ = [nxt[a]]
        callrel = [x for ty, x in ins['rel'] if ty in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
        def setr(r, L, k=None):
            if r == 'zero': return
            R[r] = collapse(L)
            if k is None: K.pop(r, None)
            else: K[r] = k & 0xffffffff
        def basel(r):
            L = set(lab(R, r))
            if r in K: L.add(('K', K[r]))
            return L
        if mn == 'auipc' and callrel:
            succ = [nxt[a]]
        elif mn in ('ret',) or (mn == 'jr' and o == ['ra']):
            for x in lab(R, 'a0'):
                if x[0] == 'P': S.add('ret', x[1])
                elif x[0] == 'C': S.add('retc', x[1])
            succ = []
        elif mn == 'jr' and o != ['ra'] and jtab(ins):
            succ = jtab(ins); S.add('jumptable', hex(a), len(succ))
        elif mn in ('jal', 'j', 'c.j', 'jalr', 'jr') and is_call(ins, a):
            callee, tail = is_call(ins, a)
            rl = bind_call(R, M, None if callee == '?' else callee, a, tail)
            for r in CALLER: R.pop(r, None); K.pop(r, None)
            R['a0'] = rl; R['a1'] = rl
            if tail:
                for x in rl:
                    if x[0] == 'P': S.add('ret', x[1])
                    elif x[0] == 'C': S.add('retc', x[1])
                succ = []
        elif mn in ('jr',):
            S.unknown.append((hex(a), 'indirect jump', 'unresolved', [k for k, r in enumerate(ARGS) if lab(R, r)]))
            succ = []
        elif mn in ('j', 'c.j'):
            succ = [int(o[-1], 16)]
        elif mn in CBR:
            for r in o[:-1]: use(lab(R, r), 'branch')
            succ = [nxt[a], int(o[-1], 16)]
        elif mn in STORES:
            m = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]); off, br = int(m[1]), m[2]
            base = basel(br); vals = lab(R, o[0])
            sp = [x for x in base if x[0] == 'SP']
            if sp and len(base) == 1 and sp[0][1] is not None:
                M[sp[0][1] + off] = vals          # strong update of one slot
            else:
                for x in sp:                       # weak update: one of several slots, or an unknown one
                    for k_ in ([k for k in M] if x[1] is None else [x[1] + off]): M[k_] = M.get(k_, frozenset()) | vals
                use(vals, 'store'); use(lab(R, br), 'base')
                stored(vals, base, K, off, STORES[mn], a)
        elif mn in LOADS:
            m = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]); off, br = int(m[1]), m[2]
            base = lab(R, br); out = set()
            use(base, 'base')
            if br in K: out.add(('JT', (K[br] + off) & 0xffffffff))
            for x in base:
                if x[0] == 'SP': out |= (frozenset().union(*M.values()) if M else frozenset()) if x[1] is None else M.get(x[1] + off, frozenset())
                elif x[0] in 'PC': out.add(('C', x[1])); S.add('read', x[1])
                elif x[0] == 'KD' and off == 0: out.add(('JT', x[1]))
            setr(o[0], out)
        elif mn == 'lui':
            setr(o[0], (), int(o[1], 16) << 12)
        elif mn == 'li':
            setr(o[0], (), int(o[1], 0) if re.fullmatch(r'-?(0x)?[0-9a-f]+', o[1]) else None)
        elif mn == 'mv':
            setr(o[0], lab(R, o[1]), K.get(o[1]))
        elif mn == 'addi':
            L = lab(R, o[1]); d = int(o[2])
            out = set()
            for x in L:
                if x[0] == 'P': out.add(('P', x[1], None if x[2] is None else x[2] + d))
                elif x[0] == 'SP': out.add(('SP', None if x[1] is None else x[1] + d))
                else: out.add(x)
            setr(o[0], out, (K[o[1]] + d) if o[1] in K else None)
        elif mn in ('nop', 'fence', 'fence.i', 'ecall', 'ebreak', 'wfi', 'mret', 'unimp', 'c.unimp'):
            pass
        elif mn.startswith('csr'):
            if o and o[0] != 'zero' and mn in ('csrr', 'csrrw', 'csrrs', 'csrrc', 'csrrwi', 'csrrsi', 'csrrci'): setr(o[0], ())
            for r in o[1:]: use(lab(R, r), 'csr')
        else:
            # any other ALU op: the result carries its sources' labels at an unknown offset
            srcs = set()
            for r in o[1:]:
                if re.fullmatch(r'[a-z][a-z0-9]*', r):
                    srcs |= lab(R, r); use(lab(R, r), 'alu')
            out = {('P', x[1], None) if x[0] == 'P' else x for x in srcs if x[0] in 'PC'}
            # A-MASK (checker rule, EXT-TABLE.md): an argument masked to 16 bits or fewer is no longer a
            # pointer (the C3 maps no object below 0x10000). Contents (C) labels are kept: byte copies move them.
            if mn in ('zext.b', 'zext.h', 'sext.b', 'sext.h') or (mn == 'andi' and re.fullmatch(r'(0x)?[0-9a-f]+', o[-1]) and 0 <= int(o[-1], 0) <= 0xffff):
                out = {x for x in out if x[0] != 'P'}
            # a length argument added to a pointer argument: the sum points into the pointer argument
            if world.lens and not stack and any(x[0] == 'P' and x[1] not in world.lens for x in out):
                out = {x for x in out if not (x[0] == 'P' and x[1] in world.lens)}
            # a constant plus an index: a table address (jump tables)
            out |= {('KD', K[r]) for r in o[1:] if r in K and K[r] >= 0x3c000000} | {x for r in o[1:] if re.fullmatch(r'[a-z][a-z0-9]*', r) for x in lab(R, r) if x[0] == 'KD'}
            if o: setr(o[0], out)
        for s_ in succ:
            if s_ is None or s_ not in b.ins: continue
            st = (R, M, K)
            if s_ not in IN: IN[s_] = st; work.append(s_); continue
            R1, M1, K1 = IN[s_]
            R2 = {r: collapse(R1.get(r, frozenset()) | R.get(r, frozenset())) for r in set(R1) | set(R)}
            M2 = {k: M1.get(k, frozenset()) | M.get(k, frozenset()) for k in set(M1) | set(M)}
            K2 = {r: K1[r] for r in K1 if K.get(r) == K1[r]}
            if (R2, M2, K2) != (R1, M1, K1): IN[s_] = (R2, M2, K2); work.append(s_)
    world.cache[key] = S
    return S

def compare(e, S):
    """mismatches between an ext_table entry and a body summary"""
    bad = []
    n = e['nargs']; var = e.get('variadic', False)
    flags = list(e.get('args', [])) + ([e['varargs']] * (8 - n) if var else [])
    def fl(i): return flags[i] if i < len(flags) else None
    for i in sorted(S.uses):
        # arity_basis "abi": the signature is fixed by a documented ABI (libgcc); the analysis is
        # path-insensitive, so registers set on one path and read on a correlated one show up as reads
        if not var and i >= n: bad.append(('warn: ' if e.get('arity_basis') == 'abi' else '') + 'arity: a%d is read but nargs=%d' % (i, n))
    for i in sorted(S.tuses - S.uses):
        # only an unanalysed callee (recursion, or deeper than MAXDEPTH) may read it: reported, not failed;
        # any retain or write that callee could do is still counted above
        if not var and i >= n: bad.append('warn: arity: a%d reaches an unanalysed callee (nargs=%d)' % (i, n))
    for kind in ('retain', 'cesc'):
        for x in sorted(S.f.get(kind, ()), key=str):
            f = fl(x[0])
            if f is None: continue
            w = x[2] if len(x) > 2 else None
            # narrow_store: the argument is a scalar whose low byte/halfword the body stores (the entry's
            # note says where); a store narrower than a pointer cannot keep one
            nar = f.get('narrow_store') and w is not None and w < 4
            if kind == 'retain' and not f.get('retain'): bad.append(('warn: narrow ' if nar else '') + 'retain: a%d at %s' % x[:2])
            if kind == 'cesc' and not (f.get('retain') or f.get('cesc')): bad.append('cesc: contents of a%d at %s' % x[:2])
    for x in sorted(S.f.get('write', ()), key=str):
        f = fl(x[0])
        if f is None: continue
        w = f.get('write')
        if w == 'any': continue
        if not w: bad.append('write: through a%d at off=%s width=%s' % x); continue
        if x[1] is None or x[2] is None or not any(lo <= x[1] and x[1] + x[2] <= lo + sz for lo, sz in w):
            bad.append('write: through a%d at off=%s width=%s outside %s' % (x + (w,)))
    for (i,) in sorted(S.f.get('wdeep', ())):
        f = fl(i)
        if f is not None and not f.get('wdeep') and not f.get('retain'): bad.append('wdeep: a%d' % i)
    for x in sorted(set(S.f.get('pstore', ())) | set(S.f.get('xfer', ()))):
        i, j = x[0], x[1]
        f = fl(i)
        if f is None: continue
        kind = 'pstore' if x in S.f.get('pstore', ()) else 'xfer'
        if kind == 'pstore' and not f.get('retain'): bad.append('pstore: a%d stored into a%d\'s object at %s' % x)
        if kind == 'xfer' and not (e.get('kind') == 'copy' or f.get('cesc') or f.get('retain') or f.get('xfer') == j):
            bad.append('xfer: contents of a%d copied into a%d\'s object at %s' % x)
        fj = fl(j)
        if fj is not None and not (fj.get('write') or e.get('kind') in ('copy',)): bad.append('write: a%d written (pointer value) but entry says no write' % j)
        if fj is not None and fj.get('wval', 'data') != 'ptr' and e.get('kind') != 'copy': bad.append('wval: a%d receives a pointer value but wval is data' % j)
    rt = e.get('ret')
    if rt == 'void': S.f.pop('ret', None); S.f.pop('retc', None)     # callers of a void function never read a0
    for (i,) in sorted(S.f.get('ret', ())):
        if not (isinstance(rt, dict) and i in rt['derived']) and rt != 'unknown': bad.append('ret: a0 may be derived from a%d' % i)
    for (i,) in sorted(S.f.get('retc', ())):
        if rt != 'unknown': bad.append('ret: a0 may be a value loaded through a%d' % i)
    for u in S.unknown:
        if u[3] and not all((fl(k) or {}).get('retain') and (fl(k) or {}).get('write') == 'any' for k in u[3] if fl(k) is not None):
            bad.append('unknown callee %s at %s (%s) receives a%s' % (u[1], u[0], u[2], u[3]))
    return bad

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--table', required=True)
    ap.add_argument('--rom-elf'); ap.add_argument('--app-elf')
    ap.add_argument('--obj', nargs='*', default=[])
    ap.add_argument('--only', nargs='*', default=None)
    ap.add_argument('--json', default=None, help='write every summary here')
    A = ap.parse_args()
    T = json.load(open(A.table))['functions']
    W = World(A.rom_elf, A.app_elf, A.obj); W.table = T; W.lens = set()
    fail = 0; out = {}
    for name in sorted(T):
        e = T[name]; c = e.get('check')
        if not c or (A.only and name not in A.only): continue
        W.lens = set(e.get('len_args', ()))
        for k in [k for k in W.cache if k[0] == 'sum']: del W.cache[k]     # summaries depend on len_args
        S = summarize(W, c.get('symbol', name), c['where'])
        if S is None or S is TOP:
            print('FAIL\t%s\tno body (%s)' % (name, c)); fail = 1; continue
        bad = compare(e, S)
        mm = sorted(S.f.get('mmio', ()))
        if mm and not e.get('mmio_note'): bad.append('mmio: argument bits reach peripheral registers %s but the entry has no mmio_note' % mm)
        summ = {k: sorted(map(list, v), key=str) for k, v in S.f.items()}
        summ['uses'] = sorted(S.uses); summ['tuses'] = sorted(S.tuses); summ['unknown'] = S.unknown; summ['calls'] = sorted(getattr(S, 'calls', ())); summ['src'] = S.src
        out[name] = summ
        hard = [x for x in bad if not x.startswith('warn: ')]
        print('%s\t%s\t%s\tuses=%s calls=%s%s' % ('FAIL' if hard else 'ok', name, S.src, sorted(S.uses), sorted(getattr(S, 'calls', ())), ''.join('\n\t- ' + x for x in bad)))
        if hard: fail = 1
    if A.json: json.dump(out, open(A.json, 'w'), indent=1, sort_keys=True)
    return fail

if __name__ == '__main__':
    sys.exit(main())
