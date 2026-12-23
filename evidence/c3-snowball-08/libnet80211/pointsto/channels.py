# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""OS-adapter channels for ptsto.py (pt-channels, 2026-12-21). Enabled by `ptsto.py --channels`.

Without this module every retaining OS-adapter slot is an escape: what a queue, timer, task or event
slot receives goes into ESC. Here those slots are typed channels whose far end is analysed code
(ESP-IDF's adapter, esp_adapter.c, ESP-IDF v6.1.1, and ets_timer_legacy.c are the reference):

  _queue_create(len, size)            returns a handle atom ('Q', site); the item size is kept
  _wifi_create_queue(len, size)       returns a box atom ('QB', site); the word at +0 is the handle
  _queue_send*(q, item, _)            copies `size` bytes of *item into channel CH[site] (per word);
                                      the item pointer is not kept. A handle that is not a Q atom is an
                                      unknown queue: the copied words escape.
  _queue_recv(q, item, _)             writes CH[site] | X | ESC into *item (weak update; outside code
                                      holding the handle can only send X or escaped objects). An
                                      unknown handle reads every channel.
  _timer_setfn(ptimer, fn, arg)       fn(arg) later, on the esp_timer task: arg is bound to fn's a0.
                                      *ptimer is written (ETSTimer fields) but not kept.
  _task_create[_pinned_to_core](fn, name, depth, param, prio, handle[, core])
                                      fn(param) on a new task; *handle is written.
  _set_isr(n, fn, arg)                fn(arg) in interrupt context.
  _event_post(base, id, data, size, _) the event loop copies `size` bytes of *data for app handlers:
                                      the copied words escape, the data pointer does not.

A callback value that is not entirely function atoms (G atoms naming an analysed function) or NULL
is an unknown callback: the argument binds to every leaky address-taken function (PARAM_IND) and
escapes to outside code.

Indirect calls (jalr/jr through a register) resolve to exactly the functions named by the target's
function atoms. A target holding anything else is unresolved: it binds PARAM_IND, as before, and its
arguments escape through pt-arity's `indirect-ext` (the target may be outside code, e.g. an app
callback); function atoms among them become leaky.

Leaky functions. With --channels, PARAM_IND (the unresolved-call summary) reaches only the
address-taken functions whose address may reach code the model does not follow:
  - named by the external entry list (--entry-list), or every GLOBAL/WEAK function without one;
  - a relocation other than a call, a lui/addi(%hi/%lo) pair or a data word names it (UNFOLLOWED);
  - its function atom reached ESC's routes (FESC): passed to an external, stored through an
    untracked base or to an escaped stack, returned to outside code, field of an escaped object.
Returns: an entry's return value escapes (`return-to-outside`) unless entries.py found only scalar
return types (void, integers, enums) in its ESP-IDF declarations; an escaped function's always does.
Data words (R_RISCV_32 in data sections) are seeded into GM before the fixpoint, so initialised
function-pointer tables are followed.

Globals defined outside the analysed set (an undefined symbol that is not ROM data named by
--rom-data-ld): a store there escapes (`store-to-outside-global`) and a load also returns X | ESC.

Contexts (`--contexts-out FILE`). After the fixpoint every function gets the set of execution
contexts that can run it: 'ext' (any task: external entries and leaky functions), ('task', fn) for
each task body delivered by _task_create, 'esp_timer' for timer callbacks and 'isr' for _set_isr
handlers, closed under direct and resolved indirect call edges. A function whose set is exactly
{('task', T)} runs only on task T."""
import collections, os, json, re

X = 'X'
QUEUE_CREATE = {'_queue_create'}
BOX_CREATE = {'_wifi_create_queue'}
SEND = {'_queue_send', '_queue_send_to_back', '_queue_send_to_front', '_queue_send_from_isr'}
RECV = {'_queue_recv'}
TIMER_SETFN = {'_timer_setfn'}
TASK = {'_task_create', '_task_create_pinned_to_core'}
ISR = {'_set_isr'}
EVENT = {'_event_post'}
CLAIMED = QUEUE_CREATE | BOX_CREATE | SEND | RECV | TIMER_SETFN | TASK | ISR | EVENT
ITEM_MAX = 256   # larger or unknown item sizes are copied as one unknown-offset blob
FOLLOWED_REL = {'R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH', 'R_RISCV_JAL',
                'R_RISCV_RVC_JUMP', 'R_RISCV_RELAX', 'R_RISCV_HI20'}

def isq(x): return isinstance(x, tuple) and x[0] in ('Q', 'QB')
def isnull(x): return isinstance(x, tuple) and x[0] == 'C' and 0 <= x[1] < 0x1000
def const1(v):
    c = {x[1] for x in v if isinstance(x, tuple) and x[0] == 'C'}
    return next(iter(c)) if len(c) == 1 and all(isinstance(x, tuple) and x[0] == 'C' for x in v) else None

class Channels:
    def __init__(s, k):
        """k: namespace of ptsto.py internals (see ptsto.py, `channels.Channels(...)`)."""
        s.k = k
        s.CH = collections.defaultdict(lambda: collections.defaultdict(frozenset))   # site -> word offset (None: unknown) -> atoms
        s.QSIZE = {}
        s.FESC = set()        # id(fn): function atoms that reached outside code
        s.FWHY = {}           # name -> (reason, first site) for FESC
        s.FKEY = {}           # G-atom key (sym, off) -> Fn
        s.ENTRY = k.entry_names    # names outside code may call (None: every GLOBAL/WEAK)
        s.UNFOLLOWED = set()
        s.EDGES = collections.defaultdict(set)     # id(caller) -> {id(callee)} (direct and resolved)
        s.UNRES = set()                            # id(caller) with an unresolved indirect call
        s.ROOTS = collections.defaultdict(set)     # context -> {id(fn)}
        s.DELIV = collections.defaultdict(set)     # (kind, site) -> callee names ('?' unresolved)
        s.SENDS = collections.defaultdict(set)     # site -> sender sites
        s.RECVS = collections.defaultdict(set)
        # ROM data (DRAM names in the ROM linker scripts): in a flash-only run their ROM readers are
        # represented by the analysed flash twins (ptsto.py's flash-twin premise)
        s.ROMDATA = set()
        for ld in k.rom_data_ld:
            for l in open(ld):
                m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?(\w+)\s*=\s*(0x[0-9a-fA-F]+)', l)
                if m and 0x3fc80000 <= int(m[2], 16) < 0x3fce0000: s.ROMDATA.add(m[1])
        for f in k.funcs:
            s.FKEY.setdefault(k.canon(f.mem, f.name, 0), f)
        # n80-proofs2 (ruling "n80-proofs2 contexts" (1)): dispatcher sites resolved to a census-complete
        # handler set (dispatch/1 JSON), and (ruling "contexts 2" (d)) call sites that run only in one context
        s.DISPATCH, s.DSTAT, s.GUARD, s.GSITE, s.GHIT = {}, {}, {}, collections.defaultdict(set), collections.defaultdict(set)
        s.REGW, s.REGC, s.REGVOID, s.REGX = {}, collections.defaultdict(set), set(), set()   # writer site -> tables; table -> {id(fn)}; voided tables
        # ctx-fix (2026-12-22), all opt-in per dispatch/1 entry:
        #  "table": [SYM, ...]   several named table globals behind one dispatcher (each its own section)
        #  "closed": true        a named table whose address only its dispatchers use (an address census in the entry's
        #                        provenance): exact-offset non-function atoms the model puts into it are aliasing
        #                        artefacts; they are reported (REGALIAS lines, with the storing site) instead of voiding it
        #  "closed_words": true  the heap words this table's census writers store into are registered words: the escape
        #                        closure of their object, and stores into such a word of an escaped object, do not leak
        #                        the functions registered in this table (they still leak through any other word)
        s.REGCLOSED, s.REGCW, s.REGLOC, s.REGALIAS, s.CLOSEDSECS, s.REGCWHIT = set(), set(), {}, collections.defaultdict(set), {}, {}
        s.DROPPED = collections.defaultdict(set)   # review 99
        s.NONW = {}   # ctx-fix: (object, offset) -> {id(fn)} stored there at sites that are not census writers
        dp = getattr(k, 'dispatch', None)
        if dp:
            D = json.load(open(dp))
            assert D.get('schema') == 'dispatch/1', 'dispatch schema'
            byname = {f.name: f for f in k.funcs}
            for e in D['sites']:
                if 'table' in e and 'registered' not in e: s.DISPATCH[e['site']] = ('table', e['table'], None)
                elif 'registered' in e:
                    # ruling "n80-proofs2 contexts" (3): a registration table. Its contents are the function atoms its
                    # census writers store (in-run); those stores do not make the functions leaky
                    tab = e.get('table')
                    tab = tuple(tab) if isinstance(tab, list) else ((tab,) if tab else None)
                    s.DISPATCH[e['site']] = ('reg', e['registered'], tab)
                    for w in e['writers']: s.REGW.setdefault(w, set()).add(e['registered'])
                    if e.get('closed'):
                        assert tab, ('"closed" needs a named table', e['site'])
                        s.REGCLOSED.add(e['registered'])
                        for t_ in tab:
                            for pre in ('.data.', '.sdata.', '.bss.', '.sbss.'): s.CLOSEDSECS[pre + t_] = e['registered']
                    if e.get('closed_words'): s.REGCW.add(e['registered'])
                else:
                    miss = [n for n in e['handlers'] if n not in byname]
                    assert not miss, ('--dispatch handlers not analysed', e['site'], miss)
                    s.DISPATCH[e['site']] = ('census', None, [byname[n] for n in e['handlers']])
        for g in getattr(k, 'ctx_guard', None) or []:
            site, c = g.split('=', 1)
            s.GUARD[site] = c if c in ('ext', 'esp_timer', 'isr') else ('task', c[5:]) if c.startswith('task:') else c
        # address formation the model does not follow
        for f in k.funcs:
            for ins in f.ins.values():
                for t, sym in ins['rel']:
                    if t in FOLLOWED_REL: continue
                    if t == 'R_RISCV_LO12_I' and ins['mn'] in ('addi', 'mv'): continue
                    g = k.resolve(f.mem, k.symadd(sym)[0])
                    if g is not None: s.UNFOLLOWED.add(id(g))

    # ---- function atoms
    def fn_of(s, x):
        if isinstance(x, tuple) and x[0] == 'G' and x[2] is not None: return s.FKEY.get((x[1], x[2]))
        return None
    def reg_store(s, v, loc=None):
        """n80-proofs2: a store at a registration table's census writer site registers its function atoms there.
        ctx-fix: loc = (object key, offset) of an exact-offset heap store; for a "closed_words" table it becomes a
        registered word"""
        site = '%s+%s' % s.k.CURLOC[0] if s.k.CURLOC[0] else None
        fresh = set()
        if loc is not None and isinstance(loc[1], int) and s.REGCW:
            if any(t in s.REGCW for t in s.REGW.get(site, ())):
                for t in s.REGW.get(site, ()):
                    if t in s.REGCW and t not in s.REGLOC.get(loc, ()):
                        s.REGLOC.setdefault(loc, set()).add(t); s.k.bump(('REG', t))
            else:
                # a function stored into this word at any other site is never filtered there (NONW only grows); the
                # caller lets the newly recorded ones escape if the object already has (even when the word held them)
                for x in v:
                    g = s.fn_of(x)
                    if g is not None and id(g) not in s.NONW.get(loc, ()):
                        s.NONW.setdefault(loc, set()).add(id(g)); s.k.bump(('NONW', loc)); fresh.add(x)
        for t in s.REGW.get(site, ()):
            for x in v:
                g = s.fn_of(x)
                if g is not None and id(g) not in s.REGC[t]: s.REGC[t].add(id(g)); s.k.bump(('REG', t))
                elif g is None and not isnull(x) and t not in s.REGX:
                    # a writer stored something other than an analysed function (outside code's handler): the
                    # dispatchers then also call outside code
                    s.REGX.add(t); s.k.bump(('REG', t))
        return frozenset(fresh) if fresh else None
    def closed_filter(s, b, off, v):
        """ctx-fix "closed_words": the atoms of word (b, off) that may reach outside code. A function registered in a
        live closed_words table whose census writers store into this word is dropped: outside code that reads the word
        does not call it (the registration census assumption, extended to the table's words; see CHANGES.md)"""
        ts = [t for t in s.REGLOC.get((b, off), ()) if t not in s.REGVOID]
        if not ts: return v
        for t in ts: s.k.dep(('REG', t))
        s.k.dep(('NONW', (b, off))); nonw = s.NONW.get((b, off), ())
        keep = frozenset(x for x in v if not ((lambda g: g is not None and id(g) not in nonw and any(id(g) in s.REGC[t] for t in ts))(s.fn_of(x))))
        if keep != v: s.REGCWHIT[(b, off)] = s.REGCWHIT.get((b, off), 0) + 1
        return keep
    def closed_alias(s, key, v):
        """ctx-fix "closed": record a non-function, non-constant atom stored into a closed table and the storing site"""
        sec = key.split(':', 1)[-1] if isinstance(key, str) else None
        t = s.CLOSEDSECS.get(sec)
        if t is None: return
        site = '%s+%s' % s.k.CURLOC[0] if s.k.CURLOC[0] else '?'
        for x in v:
            if s.fn_of(x) is None and not isnull(x) and not (isinstance(x, tuple) and x[0] == 'C'): s.REGALIAS[t].add((site, str(x)))
    def note_escape(s, v, why=None):
        """atoms that reached outside code: function atoms make their function leaky"""
        site = '%s+%s' % s.k.CURLOC[0] if s.k.CURLOC[0] else None
        live = [t for t in s.REGW.get(site, ()) if t not in s.REGVOID]
        if live and why in ('field-of-escaped', 'store-through-untracked', 'global-content-escaped', 'store-to-outside-global'):
            # n80-proofs2 registration table: a census writer's store of a function into the table registers it there
            # (its dispatchers run it); it does not leak it. Other atoms of the stored value still go the usual way.
            rest = []
            for x in v:
                g = s.fn_of(x)
                if g is None: rest.append(x); continue
                for t in live:
                    if id(g) not in s.REGC[t]: s.REGC[t].add(id(g)); s.k.bump(('REG', t))
            v = rest
        for x in v:
            g = s.fn_of(x)
            if g is not None and id(g) not in s.FESC:
                s.FESC.add(id(g)); s.k.bump(('FESC',)); s.k.DIRTY.add(id(g))
                s.FWHY[g.name] = (why, s.k.CURLOC[0])
    def is_entry_name(s, f):
        return (f.bind in ('GLOBAL', 'WEAK')) if s.ENTRY is None else (f.name in s.ENTRY)
    def leaky(s, f):
        s.k.dep(('FESC',))
        return s.is_entry_name(f) or id(f) in s.UNFOLLOWED or id(f) in s.FESC or f.name in s.k.rom_names or f.name in s.k.extern_entry
    def resolve(s, f, val):
        """jalr/jr target atoms -> list of Fn, or k.INDIRECT if any atom is not a function or NULL"""
        out, other = [], False
        for x in val:
            if isnull(x): continue
            g = s.fn_of(x)
            if g is None: other = True; continue
            out.append(g)
        site = '%s+%s' % s.k.CURLOC[0] if s.k.CURLOC[0] else None
        if site in s.DISPATCH and s.DSTAT.get(site, ('',))[0] != 'void':
            r = s.dispatch(site, out, other)
            if r is not None: return r
        if other: s.UNRES.add(id(f)); return s.k.INDIRECT
        return out
    def table_key(s, tab):
        """the GM key of a table global that starts its own section (a local symbol: its -fdata-sections section)"""
        key, base = s.k.canon(None, tab, 0)
        if ':' not in key:
            ks = sorted({g for g in s.k.GM if g.split(':', 1)[-1] in ('.data.' + tab, '.sdata.' + tab, '.bss.' + tab, '.sbss.' + tab)})
            if len(ks) != 1: return None
            key, base = ks[0], 0
        return key if base == 0 else None
    def dispatch(s, site, out, other):
        """n80-proofs2: a census-listed dispatcher. Its targets are the census set when the value also holds
        non-function atoms (X), else the observed function atoms. In-run checks, which void the site for the rest
        of the run (it then falls back to an unresolved call): every observed function is in the census; in table
        mode the table global holds only function atoms and NULL (no X, nothing smeared into it)."""
        mode, tab, cen = s.DISPATCH[site]
        if mode == 'reg':
            s.k.dep(('REG', tab))
            byid = {id(g): g for g in s.k.funcs}
            ids = set(s.REGC[tab])
            for cen1 in (cen or ()):
                # a named table global: its exact-offset contents (initial relocations and stores) are registered too
                # (ctx-fix: one or more tables)
                key = s.table_key(cen1)
                if key is None: s.DSTAT[site] = ('void', 'table %s not found as one section' % cen1); return None
                s.k.dep(('GM', key))
                for w in s.k.GM[key].values():
                    for x in w:
                        g = s.fn_of(x)
                        if g is not None: ids.add(id(g))
                        elif not isnull(x) and not (isinstance(x, tuple) and x[0] == 'C') and tab not in s.REGCLOSED:
                            # an exact-offset store of a non-function into the table contradicts the writer census
                            # (constants are the entries' id/flag words); smeared stores are left to the census.
                            # ctx-fix "closed": the address census shows no code but the dispatchers forms the table's
                            # address, so such atoms are aliasing artefacts (REGALIAS lines name the storing sites)
                            s.DSTAT[site] = ('void', 'table %s holds %s at a known offset' % (cen1, x)); s.REGVOID.add(tab)
                            for i in s.REGC[tab]: s.note_escape(frozenset({('G',) + next(k for k, f in s.FKEY.items() if id(f) == i)}), 'registration-void')
                            return None
            if mode == 'reg' and s.DISPATCH[site][2]:
                # a named table: the site's load is (by review, see the entry's provenance) a load from this table, so the
                # writer census and the table's exact contents decide the targets; other functions in the loaded value
                # come from the model's untracked-pointer or smear fallback and are replaced like X
                drop = [g for g in out if id(g) not in ids]
                if drop:
                    other = True
                    # review 99 (fail closed): a dropped function held at a known offset of some other global is the
                    # content of a table the entry did not name; the site voids instead of losing that table's targets
                    named = {s.table_key(c_) for c_ in cen}
                    dids = {id(g) for g in drop}
                    for gk, words in s.k.GM.items():
                        if gk in named: continue
                        hit = sorted({s.fn_of(x).name for w in words.values() for x in w if s.fn_of(x) is not None and id(s.fn_of(x)) in dids})
                        if hit:
                            s.DSTAT[site] = ('void', 'unnamed table %s holds %s' % (gk, hit[:5])); s.REGVOID.add(tab)
                            for g in sorted((byid[i] for i in ids), key=lambda g: g.name): s.note_escape(frozenset({('G',) + next(k for k, f in s.FKEY.items() if f is g)}), 'registration-void')
                            return None
                    s.DROPPED[site] |= {g.name for g in drop}
                out = [g for g in out if id(g) in ids]
            cen = sorted((byid[i] for i in ids), key=lambda g: g.name)
            extra = [g.name for g in out if g not in cen]
            if extra or tab in s.REGVOID:
                # void: the table holds something its census writers did not register; what they did register leaks again
                s.DSTAT[site] = ('void', 'observed outside the registered set: %s' % sorted(extra)[:5]); s.REGVOID.add(tab)
                for g in cen: s.note_escape(frozenset({('G',) + next(k for k, f in s.FKEY.items() if f is g)}), 'registration-void')
                return None
            if other and tab in s.REGX:
                # outside handlers are registered too: an outside call (arguments escape) plus every registered function
                s.DSTAT[site] = ('applied', '%d registered, plus outside handlers' % len(cen))
                return (s.k.INDIRECT, list(cen))
            res = list(cen) if other else out
            s.DSTAT[site] = ('applied', '%d registered%s' % (len(res), ', X replaced by the registered set' if other else ''))
            return res
        if mode == 'table':
            key = s.table_key(tab)
            if key is None: s.DSTAT[site] = ('void', 'table %s not found as one section, or not at its start' % tab); return None
            s.k.dep(('GM', key))
            atoms = set().union(*s.k.GM[key].values()) if s.k.GM[key] else set()
            atoms |= set(s.k.SMEAR.get(('G', key), ()))
            bad = [x for x in atoms if not isnull(x) and s.fn_of(x) is None]
            if bad:
                s.DSTAT[site] = ('void', 'table %s holds %s' % (tab, sorted(map(str, bad))[:3])); return None
            cen = sorted({s.fn_of(x) for x in atoms if s.fn_of(x) is not None}, key=lambda g: g.name)
        extra = [g.name for g in out if g not in cen]
        if extra:
            s.DSTAT[site] = ('void', 'observed outside the census: %s' % sorted(extra)[:5]); return None
        res = list(cen) if other else out
        old = s.DSTAT.get(site)
        s.DSTAT[site] = ('applied', '%d handlers%s' % (len(res), ', X replaced by the census' if other else ''))
        return res
    def edge(s, f, targets):
        site = '%s+%s' % s.k.CURLOC[0] if s.k.CURLOC[0] else None
        for g in targets:
            s.EDGES[id(f)].add(id(g))
            # n80-proofs2 guard model: an edge counts as guarded only while every site creating it is guarded
            s.GSITE[(id(f), id(g))].add(s.GUARD.get(site))
            if site in s.GUARD: s.GHIT[site].add(g.name)
    def unresolved_call(s, args):
        # the arguments themselves escape through ptsto.py's `indirect-ext` (pt-arity); here only the
        # function atoms among them become leaky (an outside callee may keep and call them)
        for r, v in args.items(): s.note_escape(v, 'indirect-ext')
    def ret(s, f, val):
        # an outside caller reads a0 (and a1) as the declared type: a scalar return (void, integer, enum)
        # carries no pointer for it to use
        if s.ENTRY is not None and f.name in s.ENTRY and s.k.retkind.get(f.name) == 'scalar' and id(f) not in s.FESC: return
        if s.ENTRY is not None and (f.name in s.ENTRY or id(f) in s.FESC):
            s.k.dep(('FESC',)); s.k.esc_add(val, 'return-to-outside'); s.note_escape(val)

    # ---- globals defined outside the analysed set (ESP-IDF, the app; ROM data without --rom-data-ld)
    def outside(s, key):
        return isinstance(key, str) and ':' not in key and key not in ('@abs', 'g_osi_funcs_p') and key not in s.ROMDATA
    def gstore(s, key, v):
        if s.outside(key): s.k.esc_add(v, 'store-to-outside-global')

    # ---- initial bytes of initialised data
    def zero_word(s, key, off):
        """a never-stored word of a .data/.sdata/.rodata/.dram* global whose initial bytes are all zero and that
        carries no relocation reads NULL (a relocated word is seeded by seed_data; any other initial value
        stays X)"""
        if not hasattr(s, 'INIT'): s.INIT = {}
        if not (isinstance(key, str) and ':' in key): return False
        mem, sec = key.split(':', 1)
        if not sec.startswith(('.data', '.sdata', '.rodata', '.srodata', '.dram')): return False
        if key not in s.INIT:
            s.INIT[key] = None
            path = next((p for p in s.k.objs if p.split('/')[-1] == mem), None)
            if path:
                b = bytearray()
                for l in s.k.sh(s.k.OBJDUMP, '-s', '-j', sec, path).splitlines():
                    m = re.match(r'\s+[0-9a-f]+ ((?:[0-9a-f]{2,8} ?){1,4})', l)
                    if m: b += bytes.fromhex(''.join(m[1].split()))
                s.INIT[key] = bytes(b)
        b = s.INIT[key]
        return b is not None and 0 <= off and off + 4 <= len(b) and b[off:off + 4] == bytes(4)

    # ---- data words
    def seed_data(s, path, setGM, gatom):
        """R_RISCV_32 words in data sections: the initial contents of initialised pointer tables"""
        k = s.k
        cur = None
        for l in k.sh(k.READELF, '-rW', path).splitlines():
            m = re.match(r"Relocation section '\.rela(\S+)'", l)
            if m: cur = m[1]; continue
            q = l.split()
            if cur is None or cur.startswith('.text') or len(q) < 5 or q[2] != 'R_RISCV_32': continue
            off = int(q[0], 16); add = int(q[6], 16) * (-1 if q[5] == '-' else 1) if len(q) > 6 else 0
            key = k.canon(path, cur, off)
            if q[4].startswith('.L'): continue   # jump-table labels
            setGM(key[0], key[1], frozenset({gatom(path, q[4], add)}))

    # ---- item contents
    def words(s, P, n, M, escst, f, a):
        k = s.k; out = collections.defaultdict(frozenset)
        if n is not None and n > ITEM_MAX: n = None
        for x in P:
            if isnull(x): continue
            if isinstance(x, tuple) and x[0] == 'S':
                if x[1] is None or n is None:
                    w = frozenset().union(*M.values()) if M else frozenset()
                    k.dep(('ESC',)); out[None] |= w | {X} | frozenset(k.ESC)
                else:
                    for o in range(0, n, 4):
                        w = M.get(x[1] + o, frozenset({X}))
                        if escst: k.dep(('ESC',)); w = w | frozenset(k.ESC)
                        out[o] |= w
            elif n is None:
                y = k.unk(x) if isinstance(x, tuple) and x[0] in 'TG' and x[2] is not None else x
                out[None] |= k.loadfield(frozenset({y}), 0, 4)
            else:
                for o in range(0, n, 4): out[o] |= k.loadfield(frozenset({x}), o, 4)
        return out
    def write_item(s, P, n, val, M, escst, f, a, why):
        """recv: weak write of val (offset -> atoms) into *P; returns the new escst"""
        k = s.k
        if n is not None and n > ITEM_MAX: n = None
        allv = frozenset().union(*val.values()) if val else frozenset({X})
        for x in P:
            if isnull(x): continue
            if isinstance(x, tuple) and x[0] == 'S':
                if x[1] is None or n is None:
                    # an unknown stack range: later loads must see it, so it goes through ESC
                    k.esc_add(allv, why + '-stack-unknown'); s.note_escape(allv); escst = True
                else:
                    for o in range(0, n, 4): M[x[1] + o] = M.get(x[1] + o, frozenset({X})) | val.get(o, frozenset()) | val.get(None, frozenset())
            elif isinstance(x, tuple) and x[0] in 'TG':
                if n is None or not isinstance(x[2], int):   # pt-index: an element set ('E', ...) is written as unknown-offset
                    k.record_write(f, a, 'CHAN:' + why, frozenset({x}), 0, None, allv, why)
                    if x[0] == 'T':
                        for kk in k.fm_keys(x[1]): k.setFM(k.base_of(x[1]), kk, allv)
                        k.smear('T', k.base_of(x[1]), allv)
                    else: k.setGM(x[1], x[2] if isinstance(x[2], int) else 0, allv); k.smear('G', x[1], allv)
                else:
                    for o in range(0, n, 4):
                        w = val.get(o, frozenset()) | val.get(None, frozenset())
                        k.record_write(f, a, 'CHAN:' + why, frozenset({x}), o, 4, w, why)
                        if x[0] == 'T':
                            t = x[1]; off = x[2] + o
                            if t in k.STRIDE: off %= k.STRIDE[t]
                            k.setFM(t, off, w)
                        else: k.setGM(x[1], x[2] + o, w)
            else:
                k.esc_add(allv, why + '-to-untracked'); s.note_escape(allv)
        return escst

    # ---- callbacks
    def deliver(s, kind, f, a, fnv, args, M, escst):
        """fn(args) later in context `kind`; returns the new escst"""
        k = s.k
        site = '%s+0x%x' % (f.name, a)
        stk = any(isinstance(x, tuple) and x[0] == 'S' for v in args.values() for x in v)
        if stk:
            # the callback keeps a pointer into this frame
            escst = True; k.esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape'); s.note_escape(frozenset().union(*M.values()) if M else frozenset())
        fargs = {r: frozenset((X if isinstance(x, tuple) and x[0] == 'S' else x) for x in v) for r, v in args.items()}
        unres = False
        for x in fnv:
            if isnull(x): continue
            g = s.fn_of(x)
            if g is None: unres = True; continue
            s.DELIV[(kind, site)].add(g.name); s.ROOTS[kind if kind != 'task' else ('task', g.name)].add(id(g))
            P = k.PARAM[id(g)]
            for r, v in fargs.items():
                nv = k.join(P[r], v)
                if nv != P[r]: P[r] = nv; k.changed[0] = True; k.DIRTY.add(id(g))
        if unres:
            s.DELIV[(kind, site)].add('?'); s.UNRES.add(('chan', kind))
            for r, v in fargs.items():
                nv = k.join(k.PARAM_IND[r], v)
                if nv != k.PARAM_IND[r]: k.PARAM_IND[r] = nv; k.bump(('PIND',))
                k.esc_add(v, 'chan-%s-unknown-callback' % kind); s.note_escape(v)
        return escst

    # ---- the slot hook
    def osi_call(s, f, a, names, v, M, escst):
        """returns None (not a channel slot: ptsto.py's default model applies) or
        (handled argument registers, a0 value or None, escst)"""
        if len(names) != 1: return None
        nm = next(iter(names))
        if nm not in CLAIMED: return None
        k = s.k; site = '%s+0x%x' % (f.name, a)
        if nm in QUEUE_CREATE or nm in BOX_CREATE:
            s.QSIZE[site] = const1(v('a1'))
            return ({'a0', 'a1'}, frozenset({('Q' if nm in QUEUE_CREATE else 'QB', site), ('C', 0)}), escst)
        if nm in SEND:
            H, P = v('a0'), v('a1')
            qs = [x for x in H if isinstance(x, tuple) and x[0] == 'Q']
            other = [x for x in H if not (isinstance(x, tuple) and x[0] == 'Q') and not isnull(x)]
            ns = {s.QSIZE.get(q[1]) for q in qs}
            n = ns.pop() if len(ns) == 1 and not other else None
            w = s.words(P, n, M, escst, f, a)
            for q in qs:
                s.SENDS[q[1]].add(site)
                for o, val in w.items():
                    old = s.CH[q[1]][o]; new = k.join(old, val)
                    if new != old: s.CH[q[1]][o] = new; k.bump(('CH', q[1])); k.bump(('CH',))
            if other:
                allv = frozenset().union(*w.values()) if w else frozenset()
                k.esc_add(allv, 'chan-send-unknown-queue'); s.note_escape(allv)
            handled = {'a0', 'a1', 'a2'}
            if nm == '_queue_send_from_isr':
                # a2: BaseType_t *pxHigherPriorityTaskWoken, written with a scalar
                k.record_write(f, a, 'EXTW:' + nm, v('a2'), 0, None, frozenset({X}), 'osi ' + nm)
            return (handled, None, escst)
        if nm in RECV:
            H, P = v('a0'), v('a1')
            qs = [x for x in H if isinstance(x, tuple) and x[0] == 'Q']
            other = [x for x in H if not (isinstance(x, tuple) and x[0] == 'Q') and not isnull(x)]
            val = collections.defaultdict(frozenset)
            k.dep(('ESC',)); base = frozenset({X}) | frozenset(k.ESC)
            for q in qs:
                k.dep(('CH', q[1])); s.RECVS[q[1]].add(site)
                for o, w in s.CH[q[1]].items(): val[o] |= w
            ns = {s.QSIZE.get(q[1]) for q in qs}
            n = ns.pop() if len(ns) == 1 and not other else None
            if other:
                k.dep(('CH',))
                for ch in s.CH.values():
                    for w in ch.values(): val[None] |= w
            if n is None:
                allv = frozenset().union(*val.values()) if val else frozenset()
                val = {None: allv | base}
            else:
                val = {o: val.get(o, frozenset()) | val.get(None, frozenset()) | base for o in range(0, n, 4)}
            escst = s.write_item(P, n, val, M, escst, f, a, 'recv')
            return ({'a0', 'a1', 'a2'}, None, escst)
        if nm in TIMER_SETFN:
            k.record_write(f, a, 'EXTW:' + nm, v('a0'), 0, None, frozenset({X}), 'osi ' + nm)
            escst = s.deliver('esp_timer', f, a, v('a1'), {'a0': v('a2')}, M, escst)
            return ({'a0', 'a1', 'a2'}, None, escst)
        if nm in TASK:
            k.record_write(f, a, 'EXTW:' + nm, v('a5'), 0, None, frozenset({X}), 'osi ' + nm)
            escst = s.deliver('task', f, a, v('a0'), {'a0': v('a3')}, M, escst)
            return ({'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6'}, None, escst)
        if nm in ISR:
            escst = s.deliver('isr', f, a, v('a1'), {'a0': v('a2')}, M, escst)
            return ({'a0', 'a1', 'a2'}, None, escst)
        if nm in EVENT:
            w = s.words(v('a2'), const1(v('a3')), M, escst, f, a)
            allv = frozenset().union(*w.values()) if w else frozenset()
            k.esc_add(allv, 'event-copy'); s.note_escape(allv)
            return ({'a0', 'a1', 'a2', 'a3', 'a4'}, None, escst)
        return None

    # ---- loads from a queue box
    def load(s, x, off, width):
        if isinstance(x, tuple) and x[0] == 'QB': return frozenset({('Q', x[1])}) if off == 0 and width == 4 else frozenset({X})
        if isinstance(x, tuple) and x[0] == 'Q': return frozenset({X})
        return None

    # ---- function-pointer slot table
    def slots(s, path=None):
        """every global word (GM) and heap field (FM) that may hold a function address, with what it can
        hold: analysed functions by name, `X` when it may also hold a value the model does not follow
        (an outside function, or one formed outside), `outside:SYM` for a function atom naming an
        external symbol. Smeared contents (unknown-offset stores) are listed under offset None."""
        k = s.k; rows = []
        def names(v):
            fs = sorted({g.name for g in (s.fn_of(x) for x in v) if g is not None})
            return fs, sorted({'outside:' + str(x[1]) for x in v if isinstance(x, tuple) and x[0] == 'G' and x[2] == 0 and ':' not in str(x[1]) and s.fn_of(x) is None and x[1] not in s.ROMDATA}), X in v
        for kind, mp in (('G', k.GM), ('T', k.FM)):
            for obj, offs in mp.items():
                items = list(offs.items()) + [(None, k.SMEAR.get((kind, obj), frozenset()))]
                for off, v in items:
                    fs, outs, hasx = names(v)
                    if fs: rows.append(dict(kind=kind, slot=str(obj), off=off, fns=fs, outside=outs, untracked=hasx))
        rows.sort(key=lambda r: (r['kind'], r['slot'], -1 if r['off'] is None else r['off']))
        if path: json.dump(rows, open(path, 'w'), indent=0)
        out = ['SLOT\t%s\t%s+%s\t%s%s%s' % (r['kind'], r['slot'], r['off'], '|'.join(r['fns']), ''.join('|' + o for o in r['outside']), '|X' if r['untracked'] else '') for r in rows]
        out.append('## slot table: %d slots hold function addresses, %d of them may also hold X' % (len(rows), sum(1 for r in rows if r['untracked'])))
        return out

    # ---- contexts
    def contexts(s, funcs, entry_ext, taken, noleak=False):
        byid = {id(f): f for f in funcs}
        ctx = collections.defaultdict(set); why = {}
        work = []
        def add(i, c, frm):
            if c not in ctx[i]:
                ctx[i].add(c); why.setdefault((i, c), frm); work.append(i)
        for f in funcs:
            if id(f) in entry_ext or (not noleak and id(f) in taken and s.leaky(f)): add(id(f), 'ext', 'entry' if id(f) in entry_ext else 'leaky')
        for c, ids in s.ROOTS.items():
            for i in ids: add(i, c, 'root')
        while work:
            i = work.pop()
            for j in s.EDGES.get(i, ()):
                gs = s.GSITE.get((i, j), {None})
                for c in list(ctx[i]):
                    if None in gs: add(j, c, byid[i].name)
                    # a guarded site runs only in its context: reached when the caller can run there
                    # (in it, or 'ext', any task); other contexts do not pass
                    for gc in gs - {None}:
                        if c == gc or c == 'ext': add(j, gc, byid[i].name)
        out = {}
        for f in funcs:
            cs = sorted((c if isinstance(c, str) else 'task:' + c[1]) for c in ctx[id(f)])
            out.setdefault(f.name, set()).update(cs)
        return out, ctx, why, byid

    def report(s, funcs, entry_ext, taken, path=None):
        lines = []
        for site, (st, why) in sorted(s.DSTAT.items()): lines.append('DISPATCH\t%s\t%s\t%s' % (site, st, why))
        for t in sorted(s.REGALIAS):
            for site, x in sorted(s.REGALIAS[t]): lines.append('REGALIAS\t%s\t%s\t%s' % (t, site, x))
        for (b, off), t in sorted(((k, '|'.join(sorted(v))) for k, v in s.REGLOC.items()), key=str):
            lines.append('REGWORD\t%s+%s\t%s\t%s' % (b, off, t, 'filtered %d times' % s.REGCWHIT.get((b, off), 0)))
        for site in sorted(s.DROPPED): lines.append('DROPPED\t%s\t%s' % (site, ' '.join(sorted(s.DROPPED[site]))))
        for site in sorted(set(s.DISPATCH) - set(s.DSTAT)): lines.append('DISPATCH\t%s\tnot reached' % site)
        for site, c in sorted(s.GUARD.items()):
            hit = sorted(s.GHIT.get(site, ()))
            lines.append('GUARD\t%s\t%s\t%s' % (site, c if isinstance(c, str) else 'task:' + c[1], '|'.join(hit) if hit else '(no call recorded at this site)'))
        for (kind, site), callees in sorted(s.DELIV.items()):
            lines.append('DELIVER\t%s\t%s\t%s' % (kind, site, '|'.join(sorted(callees))))
        for q in sorted(set(s.SENDS) | set(s.RECVS) | set(s.QSIZE)):
            lines.append('CHANNEL\t%s\tsize=%s\tsenders=%d\treceivers=%s\tcontents=%s' % (
                q, s.QSIZE.get(q), len(s.SENDS.get(q, ())), '|'.join(sorted(s.RECVS.get(q, ()))),
                '|'.join(sorted({str(x) for w in s.CH[q].values() for x in w if x != X}))[:400]))
        lines.append('## FESC (function atoms that reached outside code): %s' % sorted(f.name for f in funcs if id(f) in s.FESC))
        for n, (w, loc) in sorted(s.FWHY.items()): lines.append('FESC\t%s\t%s\t%s' % (n, w, loc))
        lines.append('## leaky address-taken functions: %d of %d' % (sum(1 for f in funcs if id(f) in taken and s.leaky(f)), sum(1 for f in funcs if id(f) in taken)))
        if path:
            out, ctx, why, byid = s.contexts(funcs, entry_ext, taken)
            only = collections.defaultdict(list)
            for n, cs in out.items():
                if len(cs) == 1 and next(iter(cs)).startswith('task:'): only[next(iter(cs))].append(n)
            def chain(i, c):
                p = []
                while i is not None and len(p) < 64:
                    p.append(byid[i].name); fr = why.get((i, c))
                    if fr in (None, 'root', 'entry', 'leaky'): break
                    i = next((j for j, g in byid.items() if g.name == fr and c in ctx[j]), None)
                return list(reversed(p))
            json.dump(dict(contexts={n: sorted(cs) for n, cs in sorted(out.items())},
                           only={c: sorted(v) for c, v in only.items()},
                           roots={(c if isinstance(c, str) else 'task:' + c[1]): sorted(byid[i].name for i in ids) for c, ids in s.ROOTS.items()},
                           evidence={n: chain(id(f), next(iter(ctx[id(f)]))) for c, v in only.items() for n in v for f in [next(g for g in funcs if g.name == n)]},
                           unresolved_callers=sorted(byid[i].name for i in s.UNRES if isinstance(i, int)),
                           unresolved_callbacks=sorted(c[1] for c in s.UNRES if isinstance(c, tuple))),
                      open(path, 'w'), indent=0)
            for c, v in sorted(only.items()): lines.append('## ONLY %s: %d functions' % (c, len(v)))
            # n80-proofs2 DIAGNOSTIC (PTSTO_CTX_DIAG=fn,fn,...): for each named function, the call chain behind each of its
            # contexts (back to a root, an entry or a leaky function), and its contexts if no function were leaky (only
            # entries ext): an upper bound on what removing leaky escapes could settle. Not evidence by itself.
            diag = [n for n in os.environ.get('PTSTO_CTX_DIAG', '').split(',') if n]
            if diag:
                out2, ctx2, why2, _ = s.contexts(funcs, entry_ext, taken, noleak=True)
                byname = {}
                for i, g in byid.items(): byname.setdefault(g.name, i)
                for n in diag:
                    i = byname.get(n)
                    if i is None: lines.append('CTXWHY\t%s\t(not analysed)' % n); continue
                    for c in sorted(ctx[i], key=str):
                        cs = c if isinstance(c, str) else 'task:' + c[1]
                        p = chain(i, c); root = why.get((byname.get(p[0], i), c)) if p else None
                        lines.append('CTXWHY\t%s\t%s\t%s\t%s' % (n, cs, root, ' <- '.join(reversed(p))))
                    lines.append('CTXNOLEAK\t%s\t%s' % (n, ','.join(sorted(out2.get(n, ())))))
                only2 = sum(1 for n, cs in out2.items() if len(cs) == 1 and next(iter(cs)).startswith('task:'))
                lines.append('## CTXNOLEAK: %d functions ext, %d single-task-only (diagnostic)' % (sum(1 for cs in out2.values() if 'ext' in cs), only2))
        return lines
