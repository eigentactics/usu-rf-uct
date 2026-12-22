# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pt-stack (claude/pt-stack, 2026-12-21): what an analysed function does with a pointer it receives in
an argument register, for ptsto.py --stack-summaries.

For every analysed function and every argument register a0..a7 this computes a summary of the pointer
the register holds at entry:
  reads   the byte ranges (offset, width) relative to the pointer that the function, or anything it calls,
          may load; None: unknown (a load at an offset the analysis does not know)
  writes  the same for stores; None: unknown
  retain  the pointer may outlive the call or reach code the summary does not see: it is stored to memory
          other than the function's own frame, passed to an indirect call, an untabled external or one whose
          table entry retains it, wdeep or xfer, or spilled to a frame whose address leaves the function
  ret     the pointer (or a pointer derived from it) may be returned in a0/a1
  why     the first reason for retain/ret/unknown (for the STACK report)

ptsto.py uses a summary only where a caller passes the address of its own stack frame to an analysed
callee: it then escapes only the frame slots the callee may read and joins X | ESC into the slots it may
write, instead of escaping the whole frame and marking it escaped for the rest of the path. Any
retain, ret or unknown range falls back to the old rule (ptsto.py do_call).

The analysis is flow-sensitive within a function (registers and the function's own frame slots, keyed by
the sp offset from entry) and is a fixpoint over the call graph from the empty summary. Values:
  ('P', i, off)   argument register i's entry value + off (off None: unknown)
  ('SP', d)       this function's entry sp + d (d None: unknown)
  ('C', n)        a small constant from li (n None: some constant), for memcpy/memset lengths
Every instruction the transfer does not list that reads a P value gives a P value at an unknown offset;
every use of a P value the analysis does not understand is a retain. That is the soundness argument:
a P value is only ever dropped by a load or a compare, both of which produce a value that is not the
pointer (the loaded word is the caller's frame contents, which the caller escapes for every read range)."""
import heapq, itertools, os, re, sys, time
DEBUG = os.environ.get('PTSTO_DEBUG') == 'stackuse'

ARGS = ['a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
CALLER = ['ra', 't0', 't1', 't2', 't3', 't4', 't5', 't6'] + ARGS
CBR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'}
CMP = {'slt', 'sltu', 'slti', 'sltiu', 'seqz', 'snez', 'sltz', 'sgtz'}
STORES = {'sw': 4, 'sh': 2, 'sb': 1}
LOADS = {'lw': 4, 'lh': 2, 'lhu': 2, 'lb': 1, 'lbu': 1}
NOEFFECT = {'fence', 'fence.i', 'nop', 'ebreak', 'wfi'}
MAXOFF = 4096      # offsets beyond this are unknown
MAXSET = 8         # more than this many offsets of one base in one register: unknown offset
MAXRANGES = 64     # more than this many read or write ranges: unknown
MAXLEN = 512       # a constant block length above this is unknown


class Use:
    __slots__ = ('reads', 'writes', 'retain', 'ret', 'why')

    def __init__(s):
        s.reads, s.writes, s.retain, s.ret, s.why = frozenset(), frozenset(), False, frozenset(), None

    def key(s): return (s.reads, s.writes, s.retain, s.ret)

    def plain(s):
        """usable by a caller: no retain and every range known (a return is handled by the caller)"""
        return not s.retain and s.reads is not None and s.writes is not None

    def __repr__(s):
        if s.retain: return 'retain(%s)' % s.why
        r = lambda x: '?' if x is None else ','.join('%d+%d' % t for t in sorted(x)) or '-'
        return 'reads=%s writes=%s%s' % (r(s.reads), r(s.writes), (' ret%s(%s)' % ('/'.join(sorted(s.ret)), s.why)) if s.ret else '')


def norm(vals):
    """bounded value sets: an unknown offset subsumes the known ones of the same base"""
    unk = {(v[0], v[1]) for v in vals if v[0] == 'P' and v[2] is None} | {('SP',) for v in vals if v[0] == 'SP' and v[1] is None}
    out = set()
    cnt = {}
    for v in vals:
        if v[0] == 'P':
            if v[2] is not None and (('P', v[1]) in unk or abs(v[2]) > MAXOFF): unk.add(('P', v[1])); continue
            if v[2] is not None: cnt.setdefault(('P', v[1]), set()).add(v[2])
        elif v[0] == 'SP':
            if v[1] is not None and (('SP',) in unk or abs(v[1]) > MAXOFF): unk.add(('SP',)); continue
            if v[1] is not None: cnt.setdefault(('SP',), set()).add(v[1])
        elif v[0] == 'C':
            if v[1] is not None: cnt.setdefault(('C',), set()).add(v[1])
            else: unk.add(('C',))
    for k, s in cnt.items():
        if len(s) > MAXSET or (k == ('C',) and len(s) > 4): unk.add(k)
    for k in unk: out.add(k + (None,) if k[0] == 'P' else (k[0], None))
    for k, s in cnt.items():
        if k in unk: continue
        for o in s: out.add(k + (o,) if k[0] == 'P' else (k[0], o))
    return frozenset(out)


def shift(vals, d):
    out = set()
    for v in vals:
        if v[0] == 'P': out.add(('P', v[1], None if v[2] is None or d is None else v[2] + d))
        elif v[0] == 'SP': out.add(('SP', None if v[1] is None or d is None else v[1] + d))
        elif v[0] == 'C': out.add(('C', None if v[1] is None or d is None else v[1] + d))
    return norm(out)


def blur(vals):
    """the result of arithmetic the transfer does not model: pointers keep their base, offsets are lost"""
    out = set()
    for v in vals:
        if v[0] == 'P': out.add(('P', v[1], None))
        elif v[0] == 'SP': out.add(('SP', None))
    return frozenset(out)


RETREGS = ('a0', 'a1')   # the registers a return may carry the pointer in (diag_a1_noret: a0 only; DIAGNOSTIC)


def summarize(funcs, resolve, symadd, ext=None, copy=(), zero=(), charw=(), noesc=(), log=None, diag_a1_noret=False):
    """funcs: ptsto Fn objects (mem, name, ins{addr: {mn, ops, rel}}, optional jt / jr_switch).
    resolve(mem, name) -> Fn or None. ext: pt-arity's ext table (dict) or None. Returns {id(f): [Use]*8}."""
    global RETREGS
    RETREGS = ('a0',) if diag_a1_noret else ('a0', 'a1')
    SUM = {id(f): [Use() for _ in ARGS] for f in funcs}
    callers, callees = {}, {}
    for f in funcs:
        callees[id(f)] = _direct_callees(f, resolve, symadd)
        for g in callees[id(f)]:
            callers.setdefault(id(g), set()).add(f)
    # callees before callers: a worklist ordered by DFS postorder over the call graph
    order = {}; post = itertools.count()
    for root in funcs:
        if id(root) in order: continue
        stack = [(root, iter(sorted(callees[id(root)], key=lambda g: (g.mem, g.name))))]; order[id(root)] = None
        while stack:
            g, it = stack[-1]
            nx = next((h for h in it if id(h) not in order and id(h) in callees), None)
            if nx is None: stack.pop(); order[id(g)] = next(post); continue
            order[id(nx)] = None; stack.append((nx, iter(sorted(callees[id(nx)], key=lambda h: (h.mem, h.name)))))
    byid = {id(f): f for f in funcs}
    work = [(order[id(f)], id(f)) for f in funcs]; heapq.heapify(work); queued = {id(f) for f in funcs}; runs = 0
    while work:
        f = byid[heapq.heappop(work)[1]]; queued.discard(id(f)); runs += 1
        t0 = time.time()
        new = _analyse(f, SUM, resolve, symadd, ext, set(copy), set(zero), set(charw), set(noesc))
        if DEBUG and (time.time() - t0 > 1 or runs % 2000 == 0):
            print('STACKUSE run %d queue %d %s %d insns %.1fs' % (runs, len(work), f.name, len(f.ins), time.time() - t0), file=sys.stderr, flush=True)
        old = SUM[id(f)]
        for a, b in zip(old, new): _join_use(b, a)   # monotone: join with the old summary, then compare
        if any(a.key() != b.key() for a, b in zip(old, new)):
            SUM[id(f)] = new
            for c in callers.get(id(f), ()):
                if id(c) not in queued: queued.add(id(c)); heapq.heappush(work, (order[id(c)], id(c)))
        if runs > 50 * len(funcs) + 1000: raise SystemExit('stackuse: no convergence')
    if log: log('# stackuse: %d functions, %d runs' % (len(funcs), runs))
    return SUM


LIVE = {}
def live_after(f, a):
    """(a0 live, a1 live) after the call instruction at f+a: may a path read the register before writing it?
    Conservative: every call, tail call and indirect jump reads a0-a7, a return reads a0 and a1, an unmodelled
    instruction reads every register operand, and nothing but a plain register write (or a call) kills."""
    if id(f) not in LIVE: LIVE[id(f)] = _live01(f)
    return LIVE[id(f)].get(a, (True, True))


def _live01(f):
    addrs = sorted(f.ins)
    nxt = {addrs[i]: (addrs[i + 1] if i + 1 < len(addrs) else None) for i in range(len(addrs))}
    prv = {addrs[i]: (addrs[i - 1] if i > 0 else None) for i in range(len(addrs))}
    jt_ = getattr(f, 'jt', None); sw_ = getattr(f, 'jr_switch', None)
    reg = lambda x: bool(re.fullmatch(r'[a-z][a-z0-9]*', x or ''))
    gen, kill, succ = {}, {}, {}
    for a in addrs:
        ins = f.ins[a]; mn, o = ins['mn'], ins['ops']
        prev = f.ins.get(prv[a]) if prv[a] is not None else None
        call = mn in ('jalr', 'jr') and prev is not None and _callrel(prev)
        rels = [s for t, s in ins['rel'] if t in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
        regs = set()
        for x in o:
            m = re.fullmatch(r'-?\d+\((\w+)\)', x)
            if m: regs.add(m[1])
            elif reg(x): regs.add(x)
        sc = [nxt[a]]
        if mn == 'ret' or (mn == 'jr' and o == ['ra']): g, k, sc = {'a0', 'a1'}, set(), []
        elif call and mn == 'jalr': g, k = set(ARGS), set(CALLER)
        elif call: g, k, sc = set(ARGS), set(), []
        elif mn == 'jr' and ((sw_ is not None and a in sw_) or (jt_ and sw_ is None)):
            g, k = regs, set()
            sc = sorted(t for t in jt_ if t in f.ins) if jt_ else list(addrs)
        elif mn in ('jalr', 'jr'):
            g, k = set(ARGS) | regs, (set(CALLER) if mn == 'jalr' else set())
            if mn == 'jr': sc = list(addrs) if (jt_ is None and sw_ is None) else []
        elif mn in ('j', 'c.j') or (mn == 'jal' and o and o[0] == 'zero'):
            tgt = int(o[-1], 16)
            if rels and not rels[0].startswith('.L'): g, k, sc = set(ARGS), set(), []
            else: g, k, sc = set(), set(), ([tgt] if tgt in f.ins else [])
        elif mn == 'jal': g, k = set(ARGS), set(CALLER)
        elif mn in CBR:
            tgt = int(o[-1], 16); g, k = regs, set(); sc = [nxt[a]] + ([tgt] if tgt in f.ins else [])
        elif mn in STORES: g, k = regs, set()
        elif mn in LOADS or mn in ('mv', 'addi', 'li', 'lui', 'auipc') or mn in CMP:
            src = set()
            for x in o[1:]:
                m = re.fullmatch(r'-?\d+\((\w+)\)', x)
                if m: src.add(m[1])
                elif reg(x): src.add(x)
            g, k = src, ({o[0]} if o and reg(o[0]) else set())
        elif mn == 'ecall': g, k = set(ARGS) | regs, set()
        else: g, k = regs, set()   # unmodelled: reads everything it names, kills nothing
        gen[a] = g & {'a0', 'a1'}; kill[a] = k & {'a0', 'a1'}; succ[a] = [t for t in sc if t is not None and t in f.ins]
    live_in = {a: set() for a in addrs}
    changed = True
    while changed:
        changed = False
        for a in reversed(addrs):
            out = set().union(*[live_in[t] for t in succ[a]]) if succ[a] else set()
            new = gen[a] | (out - kill[a])
            if new != live_in[a]: live_in[a] = new; changed = True
    res = {}
    for a in addrs:
        out = set().union(*[live_in[t] for t in succ[a]]) if succ[a] else set()
        res[a] = ('a0' in out, 'a1' in out)
    return res


def _join_use(u, old):
    if u.reads is None or old.reads is None: u.reads = None
    else: u.reads = u.reads | old.reads
    if u.writes is None or old.writes is None: u.writes = None
    else: u.writes = u.writes | old.writes
    if u.reads is not None and len(u.reads) > MAXRANGES: u.reads = None
    if u.writes is not None and len(u.writes) > MAXRANGES: u.writes = None
    u.retain = u.retain or old.retain; u.ret = u.ret | old.ret; u.why = u.why or old.why


def _callrel(ins):
    return [s for t, s in ins['rel'] if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')]


def _direct_callees(f, resolve, symadd):
    out = set()
    for a, ins in f.ins.items():
        for t, s in ins['rel']:
            if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP') and not s.startswith('.L'):
                g = resolve(f.mem, symadd(s)[0])
                if g is not None: out.add(g)
    return out


def _analyse(f, SUM, resolve, symadd, ext, COPY, ZERO, CHARW, NOESC):
    use = [Use() for _ in ARGS]
    addrs = sorted(f.ins)
    if not addrs:
        for u in use: u.retain = True; u.why = 'no-body'
        return use
    nxt = {addrs[i]: (addrs[i + 1] if i + 1 < len(addrs) else None) for i in range(len(addrs))}
    prv = {addrs[i]: (addrs[i - 1] if i > 0 else None) for i in range(len(addrs))}
    E = frozenset()
    st0 = ({**{r: frozenset({('P', i, 0)}) for i, r in enumerate(ARGS)}, 'sp': frozenset({('SP', 0)})}, {})
    IN = {addrs[0]: st0}; work = [addrs[0]]; inq = {addrs[0]}
    leak = [None]; spilled = set()   # own-frame address left the function; params stored into the own frame

    def retain(i, why):
        if not use[i].retain: use[i].retain = True; use[i].why = use[i].why or why
    def unknown(i, kind, why):
        setattr(use[i], kind, None); use[i].why = use[i].why or why
    def access(vals, kind, imm, width, why):
        for x in vals:
            if x[0] != 'P': continue
            u = use[x[1]]
            if getattr(u, kind) is None: continue
            if x[2] is None or width is None: unknown(x[1], kind, why); continue
            s = getattr(u, kind) | {(x[2] + imm, width)}
            if len(s) > MAXRANGES: unknown(x[1], kind, why + ' (ranges)')
            else: setattr(u, kind, frozenset(s))
    def is_switch(a):
        jt_ = getattr(f, 'jt', None); sw_ = getattr(f, 'jr_switch', None)
        return (sw_ is not None and a in sw_) or (bool(jt_) and sw_ is None)
    def params(vals): return {x[1] for x in vals if x[0] == 'P'}
    def hassp(vals): return any(x[0] == 'SP' for x in vals)
    def apply_callee(g, R, why, nregs=8):
        """a direct call to analysed g: g's summary of each argument register, shifted by our offset"""
        rets = {'a0': set(), 'a1': set()}
        for j, r in enumerate(ARGS[:nregs]):
            vals = R.get(r, E)
            if hassp(vals): leak[0] = leak[0] or ('own-frame-to:' + g.name)
            if not params(vals): continue
            u = SUM[id(g)][j]
            for x in vals:
                if x[0] != 'P': continue
                i = x[1]
                if u.retain: retain(i, '%s:%s' % (g.name, u.why)); continue
                for rr in u.ret: rets[rr].add((i, None))
                if u.ret: use[i].why = use[i].why or ('%s:%s' % (g.name, u.why))
                for kind in ('reads', 'writes'):
                    rs = getattr(u, kind)
                    if not rs and rs is not None: continue
                    if rs is None or x[2] is None: unknown(i, kind, 'via ' + g.name)
                    else:
                        for (o, w) in rs: access({('P', i, x[2])}, kind, o, w, 'via ' + g.name)
        return tuple(frozenset(('P', i, None) for i, _ in rets[rr]) for rr in ('a0', 'a1'))
    def apply_ext(name, R):
        """a call to a named external: pt-arity's table (or the built-in sets without a table)"""
        e = ext.get(name) if ext is not None else None
        rets = set()
        argv = [R.get(r, E) for r in ARGS]
        for j, vals in enumerate(argv):
            if hassp(vals): leak[0] = leak[0] or ('own-frame-to:' + name)
        if ext is not None and e is None:
            for vals in argv:
                for i in params(vals): retain(i, 'extern-untabled:' + name)
            return (E, E)
        if ext is None:
            kind = 'copy' if name in COPY else 'zero' if name in ZERO else 'charw' if name in CHARW else 'noesc' if name in NOESC else None
            if kind is None:
                for vals in argv:
                    for i in params(vals): retain(i, 'extern:' + name)
                return (E, E)
            n = 3; flags = [{}] * 8
            lenreg = {'copy': 2, 'zero': 1 if name == 'bzero' else 2}.get(kind)
            if kind in ('copy', 'zero'): rets |= params(argv[0])
        else:
            kind = e.get('kind', 'call'); n = e['nargs']; flags = list(e.get('args', [])) + [e.get('varargs', {})] * (8 - n)
            if e.get('variadic'): n = 8
            lenreg = (e.get('len_args') or [None])[0]
            rt = e.get('ret')
            if isinstance(rt, dict):
                for j in rt['derived']: rets |= params(argv[j])
        if kind in ('copy', 'zero', 'charw'):
            L = argv[lenreg] if lenreg is not None and kind != 'charw' else E
            cs = {x[1] for x in L if x[0] == 'C'}
            ln = next(iter(cs)) if (len(cs) == 1 and None not in cs and all(x[0] == 'C' for x in L) and 0 <= next(iter(cs)) <= MAXLEN) else None
            access(argv[0], 'writes', 0, ln, name)
            if kind in ('copy', 'charw'): access(argv[1], 'reads', 0, ln, name)
            return (frozenset(('P', i, None) for i in rets), E)
        if kind == 'noesc': return (E, E)
        for j in range(n):
            fl = flags[j]; vals = argv[j]
            if not params(vals): continue
            if fl.get('retain') or fl.get('wdeep') or fl.get('xfer') is not None:
                for i in params(vals): retain(i, 'ext:%s:%s' % (name, 'retain' if fl.get('retain') else 'wdeep' if fl.get('wdeep') else 'xfer'))
                continue
            if fl.get('cesc'):
                # loaded values are kept: the extent the callee reads is not in the table
                access(vals, 'reads', 0, None, 'ext-cesc:' + name)
            w = fl.get('write')
            if w == 'any': access(vals, 'writes', 0, None, 'ext-write-any:' + name)
            elif w:
                for (o, sz) in w: access(vals, 'writes', o, sz, 'ext:' + name)
        return (frozenset(('P', i, None) for i in rets), E)

    rounds = 0
    while work:
        rounds += 1
        if rounds > 200000: raise SystemExit('stackuse: no convergence in %s' % f.name)
        a = heapq.heappop(work); inq.discard(a)
        R = dict(IN[a][0]); S = dict(IN[a][1]); ins = f.ins[a]
        mn, o = ins['mn'], ins['ops']
        relnames = [(t, s) for t, s in ins['rel'] if t != 'R_RISCV_RELAX']
        lo = [s for t, s in relnames if t in ('R_RISCV_LO12_I', 'R_RISCV_LO12_S', 'R_RISCV_HI20', 'R_RISCV_PCREL_LO12_I', 'R_RISCV_PCREL_HI20')]
        v = lambda r: R.get(r, E) if r != 'zero' else E
        def setr(r, val):
            if r != 'zero': R[r] = norm(val)
        succ = [nxt[a]]; site = '%s+0x%x' % (f.name, a)
        reg = lambda s: bool(re.fullmatch(r'[a-z][a-z0-9]*', s or ''))
        if mn == 'auipc' and _callrel(ins):
            setr(o[0], E)
        elif mn in ('jalr', 'jr', 'ret', 'jal', 'j', 'c.j') or mn in CBR:
            prev = f.ins.get(prv[a]) if prv[a] is not None else None
            prevcall = _callrel(prev) if prev else []
            tail = False; rets = (E, E)
            def callsym(name):
                g = resolve(f.mem, name)
                if g is not None and g.ins: return apply_callee(g, R, site)
                if g is not None:
                    for r in ARGS:
                        for i in params(v(r)): retain(i, 'no-body:' + g.name)
                    return (E, E)
                return apply_ext(name, R)
            def analysed(name):
                # an analysed callee's summary covers a0 and a1 at its returns; an external's table entry returns a
                # 32-bit pointer (a0)
                return resolve(f.mem, name) is not None
            def clobber(rets, both=True):
                # a returned pointer only where the caller may read it (a0/a1 live after the call; a tail call's
                # return is this function's return, checked below)
                for r in CALLER: R.pop(r, None)
                l0, l1 = live_after(f, a) if mn in ('jalr', 'jal') and not (mn == 'jal' and o and o[0] == 'zero') else (True, True)
                if rets[0] and l0: R['a0'] = rets[0]
                if rets[1] and l1 and both: R['a1'] = rets[1]
            if mn == 'ret' or (mn == 'jr' and o == ['ra']):
                for r in RETREGS:
                    for i in params(v(r)): use[i].ret = use[i].ret | {r}; use[i].why = use[i].why or ('returned at ' + site)
                    if hassp(v(r)): leak[0] = leak[0] or ('own-frame-returned at ' + site)
                succ = []
            elif mn in ('jalr', 'jr') and prevcall:
                nm_ = symadd(prevcall[0])[0]; rets = callsym(nm_); clobber(rets, analysed(nm_))
                if mn == 'jr': tail = True; succ = []
            elif mn == 'jr' and is_switch(a):
                # a jump table of this function (as ptsto.py run_fn decides)
                jt_ = getattr(f, 'jt', None); sw_ = getattr(f, 'jr_switch', None)
                if sw_ is not None and a in sw_: succ = sorted(t for t in jt_ if t in f.ins) if jt_ else sorted(f.ins)
                else: succ = sorted(t for t in jt_ if t in f.ins)
            elif mn in ('jalr', 'jr'):
                # an indirect call or indirect tail call: anything it receives may be kept
                for r in ARGS + [o[-1] if o else 'ra']:
                    rr = re.search(r'\((\w+)\)', r); rr = rr[1] if rr else r
                    for i in params(v(rr)): retain(i, 'indirect at ' + site)
                    if hassp(v(rr)): leak[0] = leak[0] or ('own-frame-indirect at ' + site)
                clobber((E, E))
                if mn == 'jr':
                    tail = True; succ = []
                    # a body without relocations (ROM) and without a switch analysis: any instruction may follow
                    if getattr(f, 'jt', None) is None and getattr(f, 'jr_switch', None) is None: succ = sorted(f.ins)
            elif mn in ('j', 'c.j', 'jal') and (mn in ('j', 'c.j') or o[0] == 'zero'):
                tgt = int(o[-1], 16)
                jrel = [s for t, s in relnames if t in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
                if jrel and not jrel[0].startswith('.L') and resolve(f.mem, symadd(jrel[0])[0]) is not f:
                    nm_ = symadd(jrel[0])[0]; rets = callsym(nm_); clobber(rets, analysed(nm_)); tail = True; succ = []
                else: succ = [tgt] if tgt in f.ins else []
            elif mn == 'jal':
                jrel = [s for t, s in relnames if t == 'R_RISCV_JAL']
                if jrel: nm_ = symadd(jrel[0])[0]; rets = callsym(nm_); clobber(rets, analysed(nm_)); rets = None
                else:
                    for r in ARGS:
                        for i in params(v(r)): retain(i, 'unknown-jal at ' + site)
                if rets is not None: clobber(rets)
            elif mn in CBR:
                tgt = int(o[-1], 16); succ = [nxt[a]] + ([tgt] if tgt in f.ins else [])
            if tail:
                for r in RETREGS:
                    for i in params(R.get(r, E)): use[i].ret = use[i].ret | {r}; use[i].why = use[i].why or ('tail-returned at ' + site)
        elif mn in STORES:
            m = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]); imm, b = int(m[1]), m[2]
            val = v(o[0]); base = v(b) if not lo else E
            if lo: imm = 0
            access(base, 'writes', imm, STORES[mn], 'store at ' + site)
            sps = [x for x in base if x[0] == 'SP']
            others = bool(lo) or not base or any(x[0] not in ('SP',) for x in base)
            if params(val):
                if others or any(x[1] is None for x in sps):
                    for i in params(val): retain(i, 'stored at ' + site)
                else:
                    for i in params(val): spilled.add(i)
            if hassp(val):
                # an own-frame address stored anywhere: treat the frame as leaked
                leak[0] = leak[0] or ('own-frame-stored at ' + site)
            if sps and mn == 'sw':
                if len(sps) == 1 and sps[0][1] is not None and not others: S[sps[0][1] + imm] = norm(val)
                else:
                    for x in sps:
                        if x[1] is not None: S[x[1] + imm] = norm(S.get(x[1] + imm, E) | val)
            elif sps:
                # a sub-word store into a slot: the word no longer holds a pointer we know, keep it (over-approximate)
                pass
        elif mn in LOADS:
            m = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]); imm, b = int(m[1]), m[2]
            base = v(b) if not lo else E
            if lo: imm = 0
            access(base, 'reads', imm, LOADS[mn], 'load at ' + site)
            out = set()
            if LOADS[mn] == 4:
                for x in base:
                    if x[0] == 'SP':
                        if x[1] is None: out |= set().union(*S.values()) if S else set()
                        else: out |= S.get(x[1] + imm, E)
            setr(o[0], out)
        elif mn in ('lui', 'auipc') or (mn in ('addi', 'mv') and lo):
            setr(o[0], E)
        elif mn == 'mv':
            setr(o[0], v(o[1]))
        elif mn == 'addi':
            setr(o[0], shift(v(o[1]), int(o[2])))
        elif mn == 'li' and len(o) == 2 and re.fullmatch(r'-?\d+', o[1]):
            setr(o[0], {('C', int(o[1]))})
        elif mn in CMP:
            setr(o[0], E)
        elif mn in NOEFFECT or not o:
            pass
        elif mn.startswith('csr') or mn == 'ecall':
            for r in (ARGS if mn == 'ecall' else o[1:]):
                for i in params(v(r)): retain(i, '%s at %s' % (mn, site))
                if hassp(v(r)): leak[0] = leak[0] or ('own-frame-%s at %s' % (mn, site))
            if o and reg(o[0]) and mn.startswith('csr') and len(o) > 1: setr(o[0], E)
        elif reg(o[0]):
            # any other register-writing instruction (add, sub, and, or, shifts, mul, zext.b, neg, ...): a pointer
            # among its sources stays a pointer of the same base at an unknown offset
            srcs = set().union(*[v(r) for r in o[1:] if reg(r)]) if len(o) > 1 else set()
            setr(o[0], blur(srcs))
        else:
            for r in o:
                if reg(r):
                    for i in params(v(r)): retain(i, 'unmodelled %s at %s' % (mn, site))
        ns = (R, S)
        for t in succ:
            if t is None or t not in f.ins: continue
            old = IN.get(t)
            if old is None: new = ns
            else:
                r_ = dict(old[0]); ch = False
                for k, val in ns[0].items():
                    j = norm(old[0].get(k, E) | val)
                    if j != old[0].get(k, E): r_[k] = j; ch = True
                s_ = dict(old[1])
                for k, val in ns[1].items():
                    j = norm(old[1].get(k, E) | val)
                    if j != old[1].get(k, E): s_[k] = j; ch = True
                new = (r_, s_) if ch else old
            if old is None or new is not old:
                IN[t] = new
                if t not in inq: heapq.heappush(work, t); inq.add(t)
    if leak[0]:
        for i in spilled: retain(i, 'spilled to a leaked frame (%s)' % leak[0])
    return use
