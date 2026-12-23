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
    __slots__ = ('reads', 'writes', 'retain', 'ret', 'why', 'vreads')

    def __init__(s):
        s.reads, s.writes, s.retain, s.ret, s.why = frozenset(), frozenset(), False, frozenset(), None
        # pt-stack (--osi-event-copy): reads whose length is the caller's argument j: {(offset, j)}; None = unknown
        s.vreads = frozenset()

    def key(s): return (s.reads, s.writes, s.retain, s.ret, s.vreads)

    def plain(s):
        """usable by a caller: no retain and every range known (a return is handled by the caller)"""
        return not s.retain and s.reads is not None and s.writes is not None and s.vreads is not None

    def __repr__(s):
        if s.retain: return 'retain(%s)' % s.why
        r = lambda x: '?' if x is None else ','.join('%d+%d' % t for t in sorted(x)) or '-'
        return 'reads=%s%s writes=%s%s' % (r(s.reads), (' vreads=' + ('?' if s.vreads is None else ','.join('%d+a%d' % t for t in sorted(s.vreads)))) if s.vreads != frozenset() else '', r(s.writes), (' ret%s(%s)' % ('/'.join(sorted(s.ret)), s.why)) if s.ret else '')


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
    out |= {v for v in vals if v[0] == 'B'}   # byte tags (subword_scalar's reassembly guard) pass through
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
        elif v[0] == 'B': out.add(v)
    return norm(out)


def blur(vals):
    """the result of arithmetic the transfer does not model: pointers keep their base, offsets are lost"""
    out = set()
    for v in vals:
        if v[0] == 'P': out.add(('P', v[1], None))
        elif v[0] == 'SP': out.add(('SP', None))
        elif v[0] == 'B': out.add(v)
    return frozenset(out)


RETREGS = ('a0', 'a1')   # the registers a return may carry the pointer in
TOP = 'TOP'
# OS-adapter slots (osi_arity.py names) that neither keep, write through nor free a pointer argument: a frame address
# handed to one is not used beyond the call (console text is outside the model: pt-arity ruling 2026-12-21)
QSEND = {'_queue_send', '_queue_send_from_isr', '_queue_send_to_back', '_queue_send_to_front'}   # pt-getie --queue-items
OSI_QUIET = {'_mutex_lock', '_mutex_unlock', '_semphr_give', '_semphr_take', '_log_write', '_log_writev',
             '_task_delay', '_task_ms_to_tick', '_queue_msg_waiting', '_ints_on', '_ints_off', '_wifi_int_restore',
             '_wifi_int_disable', '_esp_timer_get_time', '_log_timestamp', '_random', '_rand', '_get_free_heap_size'}


def ires_join(a, b):
    """join of two indirect-site resolutions: None (not reached), ('fns', frozenset of Fn), ('ext', name),
    ('osi', n, frozenset of slot names), TOP (anything)"""
    if a is None: return b
    if b is None or a == b: return a
    if a == TOP or b == TOP or a[0] != b[0] or a[0] == 'ext': return TOP
    if a[0] == 'fns': return ('fns', a[1] | b[1])
    return ('osi', max(a[1], b[1]), a[2] | b[2])


class Summaries:
    """The stack-use summaries, the a0-a7 entry liveness (USE: read for the function's own use; PASS: may reach a
    return unwritten) and the a0/a1 liveness after every call site, as one fixpoint over the call graph.

    track: the caller (ptsto.py with --fnptr or --channels) reports every indirect call site it reaches with what it
    resolved to (note_indirect). A site not reported yet calls nothing (it has not been reached; the caller reruns
    whatever read a summary when one changes, so at its fixpoint every reached site is accounted for). Without
    track, every indirect call may reach anything (TOP), as before."""

    def __init__(s, funcs, resolve, symadd, ext=None, copy=(), zero=(), charw=(), noesc=(), log=None,
                 track=False, seeds=None, subword_scalar=False, event_copy=False, ind_arity=None, a1_forced=None,
                 quiet_frame=False, copy_bounds=None, queue_items=None):
        s.funcs, s.resolve, s.symadd, s.ext, s.log, s.track = funcs, resolve, symadd, ext, log, track
        # pt-getie --a1-live: A1[id(f)] says whether a1 may be read after f returns (by a direct caller, per that call
        # site's liveness, or through a tail call, per the tail-caller's A1). Functions in a1_forced (entered from
        # outside the analysed set or address-taken) always count as read. None: off (every return reads a1).
        s.A1 = None if a1_forced is None else {id(f): (id(f) in a1_forced) for f in funcs}
        s.a1_forced = a1_forced
        s.subword_scalar = subword_scalar
        # pt-getie --su-quiet-frame: an own-frame address handed to an OSI_QUIET adapter slot, or word-stored at a known
        # offset of the own frame (where S tracks it like a spilled parameter), does not leak the frame
        s.quiet_frame = quiet_frame
        # pt-getie --su-copy-bounds: reviewed copy lengths ({(function name, address): max bytes}) for copy-kind
        # externals whose length the summary cannot see (e.g. strcpy of constant strings)
        s.copy_bounds = copy_bounds or {}; s.cb_used = set()
        s.queue_items = queue_items or {}   # pt-getie --queue-items: {(function name, address): entry}
        s.event_copy = event_copy   # pt-stack --osi-event-copy: _event_post reads [data, data + size), keeps nothing of it
        s.ind_arity = ind_arity or {}   # pt-stack --ind-arity: {(function name, address): number of argument registers}
        s.sets = (set(copy), set(zero), set(charw), set(noesc))
        s.SUM = {id(f): [Use() for _ in ARGS] for f in funcs}
        s.USE = {id(f): frozenset() for f in funcs}; s.PASS = {id(f): frozenset() for f in funcs}
        s.LA = {}; s.IRES = dict(seeds or {}); s.version = 0; s.runs = 0; s.la_dirty = set()
        s.byid = {id(f): f for f in funcs}
        s.callers, s.callees = {}, {}
        for f in funcs:
            s.callees[id(f)] = set(_direct_callees(f, resolve, symadd))
            for g in s.callees[id(f)]: s.callers.setdefault(id(g), set()).add(f)
        for (fid, a), r in s.IRES.items():
            if isinstance(r, tuple) and r[0] == 'fns':
                for g in r[1]: s.callers.setdefault(id(g), set()).add(s.byid[fid]); s.callees[fid].add(g)
        # callees before callers: a worklist ordered by DFS postorder over the call graph
        s.order = {}; post = itertools.count()
        for root in funcs:
            if id(root) in s.order: continue
            stack = [(root, iter(sorted(s.callees[id(root)], key=lambda g: (g.mem, g.name))))]; s.order[id(root)] = None
            while stack:
                g, it = stack[-1]
                nx = next((h for h in it if id(h) not in s.order and id(h) in s.callees), None)
                if nx is None: stack.pop(); s.order[id(g)] = next(post); continue
                s.order[id(nx)] = None; stack.append((nx, iter(sorted(s.callees[id(nx)], key=lambda h: (h.mem, h.name)))))
        if s.A1 is not None:
            # review 86: targets of seeded indirect-call resolutions (--stack-ires) are indirect callees too; seeds never
            # pass through note_indirect, so force them here
            for r_ in s.IRES.values():
                if isinstance(r_, tuple) and r_[0] == 'fns':
                    for g in r_[1]: s.A1[id(g)] = True
        s._run(list(funcs))
        if s.A1 is not None:
            s.SITES = {id(f): _call_sites(f, s) for f in funcs}
            s._a1_fix(list(funcs))
            if log: log('# stackuse: a1-live: a1 read after the return of %d of %d functions (%d forced)' % (
                sum(1 for v in s.A1.values() if v), len(funcs), len(s.a1_forced)))
        if log: log('# stackuse: %d functions, %d runs' % (len(funcs), s.runs))

    def __getitem__(s, k): return s.SUM[k]

    def ires(s, f, a):
        if not s.track: return TOP
        return s.IRES.get((id(f), a))

    def note_indirect(s, f, a, r):
        """the caller reached the indirect call at f+a and resolved it to r; True when a summary changed"""
        k = (id(f), a); old = s.IRES.get(k); new = ires_join(old, r)
        if new == old: return False
        s.IRES[k] = new; v0 = s.version
        if isinstance(new, tuple) and new[0] == 'fns':
            for g in new[1]:
                if id(g) in s.order: s.callers.setdefault(id(g), set()).add(f); s.callees[id(f)].add(g)
                # pt-getie --a1-live: an indirect callee's return may be read by any caller (not tracked per site)
                if s.A1 is not None and not s.A1.get(id(g), True): s.A1[id(g)] = True; s.version += 1; s._run([g]); s._a1_fix([g])
        s._run([f])
        if s.A1 is not None: s._a1_fix([f])
        return s.version != v0

    def _a1_fix(s, todo):
        """pt-getie --a1-live: grow A1 to its least fixpoint from the call sites of the functions in todo (whose liveness
        changed), rerunning the liveness of every function whose A1 becomes True"""
        work = list({id(x): x for x in list(todo) + [s.byid[i] for i in s.la_dirty]}.values()); s.la_dirty.clear()
        while work:
            grow = set()
            for c in work:
                for a, g, tail in s.SITES.get(id(c), ()):
                    if s.A1.get(id(g), True): continue
                    if (s.A1.get(id(c), True) if tail else s.LA.get(id(c), {}).get(a, (True, True))[1]): grow.add(id(g))
            for gid in grow: s.A1[gid] = True
            if not grow: break
            s.version += 1
            work = [s.byid[gid] for gid in grow]
            s._run(work)
            work = list({id(x): x for x in work + [s.byid[i] for i in s.la_dirty]}.values()); s.la_dirty.clear()

    def _run(s, todo):
        work = [(s.order[id(f)], id(f)) for f in todo]; heapq.heapify(work); queued = {id(f) for f in todo}
        n0 = s.runs
        while work:
            f = s.byid[heapq.heappop(work)[1]]; queued.discard(id(f)); s.runs += 1
            t0 = time.time()
            use_, pass_, la = _liveness(f, s)
            if s.LA.get(id(f)) is not None:
                la = {a: (x[0] or y[0], x[1] or y[1]) for a in la for x, y in [(la[a], s.LA[id(f)].get(a, (False, False)))]}
            ch_la = la != s.LA.get(id(f)); s.LA[id(f)] = la
            if ch_la: s.version += 1; s.la_dirty.add(id(f))
            new = _analyse(f, s)
            if DEBUG and (time.time() - t0 > 1 or s.runs % 2000 == 0):
                print('STACKUSE run %d queue %d %s %d insns %.1fs' % (s.runs, len(work), f.name, len(f.ins), time.time() - t0), file=sys.stderr, flush=True)
            old = s.SUM[id(f)]
            for a, b in zip(old, new): _join_use(b, a)   # monotone: join with the old summary, then compare
            use_ = use_ | s.USE[id(f)]; pass_ = pass_ | s.PASS[id(f)]
            if any(a.key() != b.key() for a, b in zip(old, new)) or use_ != s.USE[id(f)] or pass_ != s.PASS[id(f)]:
                s.SUM[id(f)] = new; s.USE[id(f)] = use_; s.PASS[id(f)] = pass_; s.version += 1
                for c in s.callers.get(id(f), ()):
                    if id(c) not in queued: queued.add(id(c)); heapq.heappush(work, (s.order[id(c)], id(c)))
            if s.runs - n0 > 50 * len(s.funcs) + 1000: raise SystemExit('stackuse: no convergence')

    def live_after(s, f, a):
        """(a0 live, a1 live) after the call instruction at f+a: may a path read the register (as the call left
        it) before writing it? A call reads only what its callee's entry liveness says (USE, plus what it may pass
        through to a later read); a return reads a0 and a1; an unmodelled instruction reads every register it
        names; only plain register writes and calls kill."""
        return s.LA.get(id(f), {}).get(a, (True, True))


def summarize(funcs, resolve, symadd, ext=None, copy=(), zero=(), charw=(), noesc=(), log=None):
    """summaries without indirect-call tracking"""
    return Summaries(funcs, resolve, symadd, ext, copy, zero, charw, noesc, log)


def _callee_regs(f, a, ins, prev, S):
    """what the call or jump at f+a reads and may pass through, as (USE, PASS) over a0-a7, or None if it is not a
    call. Tail calls are reported the same way (the caller of _liveness decides)."""
    mn, o = ins['mn'], ins['ops']
    ext = S.ext; COPY, ZERO, CHARW, NOESC = S.sets
    def extern(name):
        e = ext.get(name) if ext is not None else None
        if e is not None:
            n = 8 if e.get('variadic') else e['nargs']
            return frozenset(ARGS[:n]), frozenset(ARGS)
        if ext is None and (name in COPY or name in ZERO or name in CHARW or name in NOESC): return frozenset(ARGS[:3]), frozenset(ARGS)
        return frozenset(ARGS), frozenset(ARGS)
    def named(name):
        g = S.resolve(f.mem, name)
        if g is None: return extern(name)
        if not g.ins: return frozenset(ARGS), frozenset(ARGS)
        return S.USE[id(g)], S.PASS[id(g)]
    pc = _callrel(prev) if prev else []
    if mn in ('jalr', 'jr') and pc: return named(S.symadd(pc[0])[0])
    rels = [x for t, x in ins['rel'] if t in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
    if mn == 'jal' and not (o and o[0] == 'zero'):
        return named(S.symadd(rels[0])[0]) if rels else (frozenset(ARGS), frozenset(ARGS))
    if mn in ('j', 'c.j') or (mn == 'jal' and o and o[0] == 'zero'):
        if rels and not rels[0].startswith('.L') and S.resolve(f.mem, S.symadd(rels[0])[0]) is not f: return named(S.symadd(rels[0])[0])
        return None
    if mn in ('jalr', 'jr'):
        r = S.ires(f, a)
        if r is None: return frozenset(), frozenset()
        if r == TOP: return frozenset(ARGS), frozenset(ARGS)
        if r[0] == 'fns':
            u, p = frozenset(), frozenset()
            for g in r[1]:
                if not g.ins: return frozenset(ARGS), frozenset(ARGS)
                u |= S.USE[id(g)]; p |= S.PASS[id(g)]
            return u, p
        if r[0] == 'ext': return extern(r[1])
        return frozenset(ARGS[:r[1]]), frozenset(ARGS)
    return None


def _liveness(f, S):
    """(USE, PASS, {call site: (a0 live after, a1 live after)}) of f, over a0-a7"""
    addrs = sorted(f.ins)
    if not addrs: return frozenset(ARGS), frozenset(ARGS), {}
    nxt = {addrs[i]: (addrs[i + 1] if i + 1 < len(addrs) else None) for i in range(len(addrs))}
    prv = {addrs[i]: (addrs[i - 1] if i > 0 else None) for i in range(len(addrs))}
    jt_ = getattr(f, 'jt', None); sw_ = getattr(f, 'jr_switch', None)
    reg = lambda x: bool(re.fullmatch(r'[a-z][a-z0-9]*', x or ''))
    AS = frozenset(ARGS)
    # per instruction: ('gk', gen, kill, succ) or ('call', USE, PASS, succ, tail)
    node = {}
    for a in addrs:
        ins = f.ins[a]; mn, o = ins['mn'], ins['ops']
        prev = f.ins.get(prv[a]) if prv[a] is not None else None
        regs = set()
        for x in o:
            m = re.fullmatch(r'-?\d+\((\w+)\)', x)
            if m: regs.add(m[1])
            elif reg(x): regs.add(x)
        sc = [nxt[a]]
        if mn == 'ret' or (mn == 'jr' and o == ['ra']): node[a] = ('ret',); continue
        if mn == 'jr' and not (_callrel(prev) if prev else []) and ((sw_ is not None and a in sw_) or (jt_ and sw_ is None)):
            sc = sorted(t for t in jt_ if t in f.ins) if jt_ else list(addrs)
            node[a] = ('gk', frozenset(regs) & AS, frozenset(), sc); continue
        cr = _callee_regs(f, a, ins, prev, S) if mn in ('jalr', 'jr', 'jal', 'j', 'c.j') else None
        if cr is not None:
            tail = mn in ('jr', 'j', 'c.j') or (mn == 'jal' and o and o[0] == 'zero')
            u = cr[0] | (frozenset(regs) & AS if mn in ('jalr', 'jr') and not (_callrel(prev) if prev else []) else frozenset())
            sc_ = [] if tail else [nxt[a]]
            if tail and mn == 'jr' and jt_ is None and sw_ is None and not (_callrel(prev) if prev else []): sc_ = list(addrs)
            node[a] = ('call', u, cr[1], sc_, tail); continue
        if mn in ('j', 'c.j') or (mn == 'jal' and o and o[0] == 'zero'):
            tgt = int(o[-1], 16); node[a] = ('gk', frozenset(), frozenset(), [tgt] if tgt in f.ins else []); continue
        if mn in CBR:
            tgt = int(o[-1], 16); node[a] = ('gk', frozenset(regs) & AS, frozenset(), [nxt[a]] + ([tgt] if tgt in f.ins else [])); continue
        if mn in STORES: node[a] = ('gk', frozenset(regs) & AS, frozenset(), sc); continue
        if mn in LOADS or mn in ('mv', 'addi', 'li', 'lui', 'auipc') or mn in CMP:
            src = set()
            for x in o[1:]:
                m = re.fullmatch(r'-?\d+\((\w+)\)', x)
                if m: src.add(m[1])
                elif reg(x): src.add(x)
            node[a] = ('gk', frozenset(src) & AS, frozenset({o[0]}) & AS if o else frozenset(), sc); continue
        if mn == 'ecall': node[a] = ('gk', AS, frozenset(), sc); continue
        node[a] = ('gk', frozenset(regs) & AS, frozenset(), sc)   # unmodelled: reads everything it names, kills nothing
    def solve(retgen):
        live = {a: frozenset() for a in addrs}
        def out_of(a, nd):
            sc = nd[3] if nd[0] in ('gk', 'call') else []
            return frozenset().union(*[live[t] for t in sc if t is not None and t in f.ins]) if sc else frozenset()
        changed = True
        while changed:
            changed = False
            for a in reversed(addrs):
                nd = node[a]
                if nd[0] == 'ret': new = retgen
                elif nd[0] == 'gk': new = nd[1] | (out_of(a, nd) - nd[2])
                else:
                    lo = retgen if nd[4] else out_of(a, nd)
                    if nd[4] and nd[3]: lo = lo | out_of(a, nd)   # ROM indirect tail without a table: any instruction too
                    new = nd[1] | (lo & nd[2])
                if new != live[a]: live[a] = new; changed = True
        return live, out_of
    live_u, _ = solve(frozenset())
    live_p, _ = solve(AS)
    # pt-getie --a1-live: a return reads a1 only when a caller may read it after f returns (S.A1)
    live_r, out_r = solve(frozenset(RETREGS) if S.A1 is None or S.A1.get(id(f), True) else frozenset({'a0'}))
    la = {}
    for a in addrs:
        nd = node[a]
        if nd[0] == 'call' and not nd[4]:
            lo = out_r(a, nd); la[a] = ('a0' in lo, 'a1' in lo)
    return live_u[addrs[0]], live_p[addrs[0]], la


def _join_use(u, old):
    if u.reads is None or old.reads is None: u.reads = None
    else: u.reads = u.reads | old.reads
    if u.writes is None or old.writes is None: u.writes = None
    else: u.writes = u.writes | old.writes
    if u.reads is not None and len(u.reads) > MAXRANGES: u.reads = None
    if u.writes is not None and len(u.writes) > MAXRANGES: u.writes = None
    u.retain = u.retain or old.retain; u.ret = u.ret | old.ret; u.why = u.why or old.why
    if u.vreads is None or old.vreads is None: u.vreads = None
    else: u.vreads = u.vreads | old.vreads
    if u.vreads is not None and len(u.vreads) > MAXRANGES: u.vreads = None


def _callrel(ins):
    return [s for t, s in ins['rel'] if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')]


def _call_sites(f, S):
    """pt-getie --a1-live: the direct call and tail-call sites of f, as (address, analysed callee, tail)"""
    out = []; addrs = sorted(f.ins)
    for i, a in enumerate(addrs):
        ins = f.ins[a]; mn, o = ins['mn'], ins['ops']
        prev = f.ins.get(addrs[i - 1]) if i > 0 else None
        pc = _callrel(prev) if prev else []
        name, tail = None, False
        if mn in ('jalr', 'jr') and pc: name, tail = S.symadd(pc[0])[0], mn == 'jr' or (o and o[0] == 'zero')
        elif mn in ('jal', 'j', 'c.j'):
            rels = [x for t, x in ins['rel'] if t in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
            if rels and not rels[0].startswith('.L'):
                name, tail = S.symadd(rels[0])[0], mn in ('j', 'c.j') or (o and o[0] == 'zero')
        if name is None: continue
        g = S.resolve(f.mem, name)
        if g is None or g is f and tail: continue
        out.append((a, g, bool(tail)))
    return out


def _direct_callees(f, resolve, symadd):
    out = set()
    for a, ins in f.ins.items():
        for t, s in ins['rel']:
            if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP') and not s.startswith('.L'):
                g = resolve(f.mem, symadd(s)[0])
                if g is not None: out.add(g)
    return out


def _analyse(f, ctx):
    SUM, resolve, symadd, ext = ctx.SUM, ctx.resolve, ctx.symadd, ctx.ext
    COPY, ZERO, CHARW, NOESC = ctx.sets
    live_after = ctx.live_after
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
    # subword_scalar guard (ruling 2026-12-22): a sub-word load through a parameter tags its result ('B', i); if a tagged
    # value is combined (any ALU op but andi/zext/compares), stored, passed to a call or returned, the bytes may be
    # reassembled into a word, and the dropped sub-word reads count after all
    dropped = []; reasm = [None]
    def btag(vals, why):
        if reasm[0] is None and any(x[0] == 'B' for x in vals): reasm[0] = why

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
    def vread(i, off, lens, why):
        """pt-stack: param i is read over [off, off + len), len the value set lens: constants give a fixed read; the
        unshifted value of one of our own parameters gives a read whose length our caller supplies; else unknown"""
        if lens and all(y[0] == 'C' and y[1] is not None and 0 <= y[1] <= 4096 for y in lens):
            n_ = max(y[1] for y in lens)
            if n_: access({('P', i, off)}, 'reads', 0, n_, why)
        elif len(lens) == 1 and next(iter(lens))[0] == 'P' and next(iter(lens))[2] == 0 and use[i].vreads is not None:
            s_ = use[i].vreads | {(off, next(iter(lens))[1])}
            if len(s_) > MAXRANGES: unknown(i, 'vreads', why + ' (ranges)')
            else: use[i].vreads = frozenset(s_)
        else: unknown(i, 'reads', why + ' (length)')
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
                if u.vreads is None or (u.vreads and x[2] is None): unknown(i, 'reads', 'via ' + g.name)
                elif u.vreads:
                    for (o, jl) in u.vreads: vread(i, x[2] + o, R.get(ARGS[jl], E), 'via ' + g.name)
        return tuple(frozenset(('P', i, None) for i, _ in rets[rr]) for rr in ('a0', 'a1'))
    def apply_ext(name, R, at=None):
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
            if ln is None and at is not None and at in ctx.copy_bounds: ln = ctx.copy_bounds[at]; ctx.cb_used.add(at)   # pt-getie --su-copy-bounds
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
                return apply_ext(name, R, (f.name, a))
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
            if mn in ('jalr', 'jr', 'ret', 'jal', 'j', 'c.j'):
                rr_ = RETREGS if (mn == 'ret' or (mn == 'jr' and o == ['ra'])) else ARGS
                btag(frozenset().union(*[v(r) for r in rr_]), 'call or return at ' + site)   # subword_scalar guard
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
                # an indirect call or indirect tail call. Untracked, or resolved to anything (TOP): whatever it
                # receives may be kept. Tracked (ptsto.py reports what the site resolved to): not reached yet calls
                # nothing; function atoms call exactly those functions; one external is that external; an
                # OS-adapter slot passes its declared arguments (kept unless the slot is in OSI_QUIET)
                tr = o[-1] if o else 'ra'; tr = (re.search(r'\((\w+)\)', tr) or [None, tr])[1]
                for i in params(v(tr)): retain(i, 'called-through at ' + site)
                if (f.name, a) in ctx.ind_arity:
                    # pt-stack --ind-arity: a reviewed callee type passes only the first n argument registers; the rest
                    # are caller-saved and not read by the callee
                    for r in ARGS[ctx.ind_arity[(f.name, a)]:]:
                        if r != tr: R[r] = E
                r_ = ctx.ires(f, a)
                if r_ is None: rets = (E, E)
                elif r_ != TOP and r_[0] == 'fns':
                    rets = (E, E)
                    for g in sorted(r_[1], key=lambda g: (g.mem, g.name, g.lo)):
                        if not g.ins:
                            for r in ARGS:
                                for i in params(v(r)): retain(i, 'no-body:' + g.name)
                            continue
                        r2 = apply_callee(g, R, site); rets = (rets[0] | r2[0], rets[1] | r2[1])
                elif r_ != TOP and r_[0] == 'ext': rets = apply_ext(r_[1], R)
                elif r_ != TOP and r_[0] == 'osi':
                    # the adapter receives only the slot's declared arguments (osi_arity.py; variadic or unknown: 8)
                    rets = (E, E)
                    evc = ctx.event_copy and r_[2] == frozenset({'_event_post'}) and r_[1] == 5
                    qe_ = ctx.queue_items.get((f.name, a)) if r_[2] <= QSEND else None
                    for r in ARGS[:r_[1]]:
                        if qe_ is not None and r == ARGS[qe_['item_arg']]:
                            # pt-getie --queue-items: the queue copies `size` bytes of the item: own-frame slots there hand
                            # their parameter values to the receiver (kept); a parameter pointer as the item is read
                            for x in v(r):
                                if x[0] == 'SP' and x[1] is not None:
                                    for k_ in [k for k in S if x[1] - 3 <= k < x[1] + qe_['size']]:
                                        for i in params(S[k_]): retain(i, 'queued at ' + site)
                                        # review 100: an own-frame address inside the item reaches the receiver: the frame leaks
                                        if hassp(S[k_]): leak[0] = leak[0] or ('own-frame-queued at ' + site)
                                elif x[0] == 'SP': leak[0] = leak[0] or ('own-frame-osi at ' + site)
                            access(v(r), 'reads', 0, qe_['size'], 'queued at ' + site)
                            continue
                        if qe_ is not None and r in {ARGS[j_] for j_ in qe_.get('out_args', [])}:
                            # an out word the adapter writes a scalar into
                            for x in v(r):
                                if x[0] == 'SP' and x[1] is None: leak[0] = leak[0] or ('own-frame-osi at ' + site)
                            access(v(r), 'writes', 0, 4, 'queue out at ' + site)
                            continue
                        if hassp(v(r)) and not (ctx.quiet_frame and r_[2] <= OSI_QUIET): leak[0] = leak[0] or ('own-frame-osi at ' + site)
                        if evc and r == 'a2':
                            # esp_event_post copies `size` (a3) bytes of data and keeps no pointer to it
                            for x in v(r):
                                if x[0] != 'P': continue
                                if x[2] is None: unknown(x[1], 'reads', 'osi _event_post at ' + site)
                                else: vread(x[1], x[2], v('a3'), 'osi _event_post at ' + site)
                            continue
                        if not r_[2] <= OSI_QUIET:
                            for i in params(v(r)): retain(i, 'osi %s at %s' % ('|'.join(sorted(r_[2])), site))
                else:
                    for r in ARGS:
                        for i in params(v(r)): retain(i, 'indirect at ' + site)
                        if hassp(v(r)): leak[0] = leak[0] or ('own-frame-indirect at ' + site)
                    rets = (E, E)
                clobber(rets)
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
            btag(val, 'stored at ' + site)   # subword_scalar guard
            sps = [x for x in base if x[0] == 'SP']
            others = bool(lo) or not base or any(x[0] not in ('SP',) for x in base)
            if params(val):
                if others or any(x[1] is None for x in sps):
                    for i in params(val): retain(i, 'stored at ' + site)
                else:
                    for i in params(val): spilled.add(i)
            if hassp(val) and not (ctx.quiet_frame and mn == 'sw' and sps and not others and all(x[1] is not None for x in sps)):
                # an own-frame address stored anywhere: treat the frame as leaked (pt-getie --su-quiet-frame: except a
                # word store at a known offset of the own frame, which S tracks; a later load hands it back)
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
            # subword_scalar (ptsto --stack-subword-scalar): a byte or halfword load yields a scalar, as ptsto's own load
            # transfer already assumes (a sub-word load is X); such a load reads no pointer out of the caller's frame
            out = set()
            if not (ctx.subword_scalar and LOADS[mn] < 4): access(base, 'reads', imm, LOADS[mn], 'load at ' + site)
            elif params(base):
                dropped.append((base, imm, LOADS[mn], 'load at ' + site)); out |= {('B', i) for i in params(base)}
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
            if mn not in ('andi', 'zext.b', 'zext.h'): btag(srcs, '%s at %s' % (mn, site))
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
    if reasm[0] is not None:
        for b_, imm_, w_, why_ in dropped: access(b_, 'reads', imm_, w_, why_ + ' (bytes reassembled: ' + reasm[0] + ')')
    return use
