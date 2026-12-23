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
import argparse, collections, json, math, re, subprocess, sys, time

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
# OS adapter slots (osi_arity.py names) that keep a pointer argument or copy pointed-to data for
# later use by other code (callbacks, queues, events, NVS): their arguments and contents escape.
OSI_RETAIN = {'_set_isr', '_task_create', '_task_create_pinned_to_core', '_timer_setfn', '_queue_send',
              '_queue_send_from_isr', '_queue_send_to_back', '_queue_send_to_front', '_event_post',
              '_nvs_set_blob', '_coex_wifi_request',
              '_coex_schm_register_cb', '_coex_register_start_cb'}   # pt-stack fix: the adapter keeps the registered callback
# slots that write nothing through their arguments (handles are opaque, no out-parameters)
OSI_NOWRITE = {'_free', '_mutex_lock', '_mutex_unlock', '_mutex_delete', '_semphr_give', '_semphr_take',
               '_semphr_delete', '_log_write', '_log_writev', '_malloc', '_wifi_malloc', '_wifi_zalloc',
               '_wifi_calloc', '_malloc_internal', '_zalloc_internal', '_calloc_internal', '_task_delay',
               '_task_ms_to_tick', '_queue_delete', '_queue_msg_waiting', '_wifi_delete_queue',
               '_event_group_delete', '_ints_on', '_ints_off', '_wifi_int_restore', '_wifi_int_disable',
               '_spin_lock_delete', '_task_delete', '_esp_timer_get_time', '_log_timestamp', '_random',
               '_rand', '_get_free_heap_size', '_coex_pti_get', '_coex_event_duration_get'}
ZERO = {'memset', 'bzero'}
# pt-stack --osi-timer-extent: OS-adapter timer slots (osi_arity.py names)
TIMER_SLOTS = {'_timer_arm', '_timer_disarm', '_timer_done', '_timer_setfn', '_timer_arm_us'}
# pt-types --auto-alloc: OS-adapter slots that return a fresh heap block (osi_arity.py names)
ALLOC_SLOTS = {'_malloc', '_malloc_internal', '_zalloc_internal', '_calloc_internal', '_realloc_internal', '_wifi_malloc',
               '_wifi_zalloc', '_wifi_calloc', '_wifi_realloc'}
REALLOC_SLOTS = {'_realloc_internal', '_wifi_realloc'}
ZEROING_SLOTS = {'_wifi_zalloc', '_zalloc_internal', '_calloc_internal', '_wifi_calloc'}
INS = re.compile(r'^\s*([0-9a-f]+):\t[0-9a-f ]+?\s*\t(\S+)\s*(.*)$')
REL = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)')
X = 'X'
NUL = ('N',)   # the NULL an allocation site returns on failure (removed on the non-NULL edge of beqz/bnez)
# externals that neither keep nor store their arguments (libc compare/length, libgcc arithmetic)
NOESC = {'memcmp', 'strcmp', 'strncmp', 'strlen', 'strnlen', '__bswapsi2', '__bswapdi2', '__divdi3', '__moddi3',
         '__udivdi3', '__umoddi3', '__muldi3', '__ashldi3', '__lshrdi3', '__ashrdi3', '__clzsi2', '__ctzsi2',
         '__popcountsi2', '__divsi3', '__udivsi3', '__modsi3', '__umodsi3', '__mulsi3'}
# externals that write characters (no pointers) through a0: recorded as block writes, nothing escapes
CHARW = {'strcpy', 'strncpy', 'strlcpy', 'strcat', 'strncat'}
import os
DEBUG = os.environ.get('PTSTO_DEBUG')
ROOTS_ONLY = bool(os.environ.get('PTSTO_ROOTS'))   # pt-channels diagnostic: root escapes only (unsound; not evidence)

def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
def ops_of(s): s = re.sub(r'\s*<[^>]*>', '', s.split('#')[0]).strip(); return [o.strip() for o in s.split(',')] if s else []
def symadd(s):
    m = re.fullmatch(r'(.+?)(?:([+-])0x([0-9a-f]+))?', s)
    return m[1], (int(m[3], 16) * (1 if m[2] == '+' else -1) if m[2] else 0)

class Fn:
    def __init__(s, mem, name, sec, lo, hi): s.mem, s.name, s.sec, s.lo, s.hi = mem, name, sec, lo, hi; s.ins = {}

LOCS = {}   # member path -> {symbol: (section, value)}
def canon(mem, sym, k):
    """anchor-aware global identity: (member:section, offset). A local anchor (.LANCHORn), a section
    symbol and a global name that resolve to the same section and offset give the same key."""
    if mem in LOCS and sym in LOCS[mem]:
        sec, val = LOCS[mem][sym]; return ('%s:%s' % (mem.split('/')[-1], sec), val + k)
    d = GDEF.get(sym)
    if d: return ('%s:%s' % (d[0].split('/')[-1], d[1]), d[2] + k)
    return (sym, k)
GDEF = {}
OSIKEY = [None]
COAKEY = [None]; COA_BASE = 0x10000   # pt-stack --coa-arity

def load_member(path, tag):
    secs = {}
    for l in sh(READELF, '-SW', path).splitlines():
        m = re.match(r'\s*\[\s*(\d+)\]\s+(\S+)', l)
        if m: secs[m[1]] = m[2]
    fsyms, gdefs, und = [], set(), set()
    locs = {}   # every symbol defined in a section of this member (incl. .LANCHORn, section symbols) -> (section, value)
    for nm in secs.values(): locs.setdefault(nm, (nm, 0))
    for l in sh(READELF, '-sW', path).splitlines():
        q = l.split()
        if len(q) >= 7 and q[0].endswith(':') and q[6] in secs:
            nm = q[7] if len(q) >= 8 else secs[q[6]]
            if nm: locs[nm] = (secs[q[6]], int(q[1], 16))
        if not (len(q) >= 8 and q[0].endswith(':')): continue
        if q[3] == 'FUNC' and q[6] in secs:
            fsyms.append((secs[q[6]], int(q[1], 16), int(q[2], 0) if not q[2].startswith('0x') else int(q[2], 16), q[7], q[4]))
        if q[6] == 'UND' and q[7]: und.add(q[7])
        elif q[4] in ('GLOBAL', 'WEAK') and q[7]: gdefs.add(q[7])
    # jump tables: R_RISCV_32 relocations (any section) naming a local label inside a function section
    labels = {}
    for l in sh(READELF, '-sW', path).splitlines():
        q = l.split()
        if len(q) >= 8 and q[0].endswith(':') and q[7].startswith('.L') and q[6] in secs:
            labels[q[7]] = (secs[q[6]], int(q[1], 16))
    jt = collections.defaultdict(set)
    for l in sh(READELF, '-rW', path).splitlines():
        q = l.split()
        if len(q) >= 5 and q[2] == 'R_RISCV_32' and q[4] in labels:
            sec_, val_ = labels[q[4]]; add = int(q[6], 16) if len(q) > 6 and q[5] == '+' else 0
            jt[sec_].add(val_ + add)
    fns = {}
    for sec, val, size, name, bind in fsyms:
        fns[(sec, val)] = Fn(tag, name, sec, val, val + size); fns[(sec, val)].bind = bind
        fns[(sec, val)].jt = {t for t in jt.get(sec, ()) if val <= t < val + size}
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
    LOCS[path] = locs
    return list(fns.values()), gdefs, und

ROM_SKIP = COPY | ZERO
ROMDNAME = [None]
# pt-ppbases --rom-init: what the ROM's reset code leaves in ROM data before the application runs.
# ZERO: the (lo, hi) ranges the ROM reset code's clear loop zeroes (its table between the ROM ELF's _bss_start and
# _bss_end symbols, 12-byte entries start, end, 0); ADDR: ROM data name -> address (linker scripts, ROM symbol
# table); RO: linker-script names in the ROM's read-only data (0x3ff00000..0x3ff40000) -> the word the mask ROM holds
ROMINIT = {'on': False, 'ZERO': [], 'ADDR': {}, 'RO': {}}
CTZ_NAMES = {'__ctzsi2', 'rom:__ctzsi2'}   # pt-ppbases --ctz-range
ROMWORDS = set()    # pt-types: every word of the ROM's data segments (ROM tables of function addresses)   # pt-types: load_rom's DRAM address -> (name, offset) map, for ('A', address) bases

def load_rom(elf, bound, ld_files, luiflow=False):
    """eb lane (n80-pt-eb): the mask-ROM bodies retail runs. `bound`: the names the retail link binds to ROM
    (their archive copies are dropped). Functions: the bodies behind the bound names, closed under direct
    jal/j targets and under ROM function addresses formed in included code (lui+addi). Relocations are
    synthesised: jal/j targets by name (bound names keep their name, other ROM functions get 'rom:NAME',
    memcpy/memset & co. stay external names), lui+use pairs on absolute DRAM addresses by the name the ROM
    linker scripts (or the ROM symbol table) give them, so ROM and archive code share one global model.
    pt-rompp `luiflow` (--rom-lui-flow): a lui base is tracked by a must-constant dataflow over the body (a register
    holds the value at an instruction only if every path there sets it the same way; calls keep the callee-saved
    registers s0-s11/sp/gp/tp, as the psABI and the main loop's call rule do) instead of being dropped at every
    branch target and call. Without it, the old per-label tracking."""
    syms, fstart, objs = {}, {}, []
    ROMWORDLOC, JTLOC = [], set()   # pt-rompp --rom-lui-flow: (word, location) of ROM data words; switch-table word locations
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
            # pt-ppbases --rom-init: linker-script names in the ROM's read-only data (e.g. our_instances_ptr)
            if m and ROMINIT['on'] and 0x3ff00000 <= int(m[2], 16) < 0x3ff40000: ROMINIT['RO'][m[1]] = int(m[2], 16)
    dnames = sorted(set(names) | set(objs))
    if ROMINIT['on']:
        for a_, sz_, n_ in dnames: ROMINIT['ADDR'].setdefault(n_, a_)
    def dname(A):
        best = None
        for a, sz, n in dnames:
            if a <= A < a + max(sz, 4) and (best is None or a > best[0]): best = (a, n)
        return (best[1], A - best[0]) if best else ('rom_abs_%08x' % A, 0)
    ROMDNAME[0] = dname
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
    # pt-types: ROM jump tables. Words of the ROM's read-only data (LOAD segments in 0x3ff00000..0x3ff40000), read
    # from the ELF, so an indirect jr in a ROM body can follow its switch table instead of being unknown
    import struct
    segs = []
    with open(elf, 'rb') as fh: raw = fh.read()
    phoff, phentsize, phnum = struct.unpack_from('<I', raw, 28)[0], struct.unpack_from('<H', raw, 42)[0], struct.unpack_from('<H', raw, 44)[0]
    for i in range(phnum):
        ptype, off, vaddr, paddr, fsz = struct.unpack_from('<5I', raw, phoff + i * phentsize)
        if ptype == 1 and fsz and 0x3ff00000 <= vaddr < 0x3ff40000: segs.append((vaddr, off, fsz))

    # pt-types: every word of the ROM ELF's non-executable PROGBITS sections (ROM tables of function addresses)
    shoff, shentsize, shnum = struct.unpack_from('<I', raw, 32)[0], struct.unpack_from('<H', raw, 46)[0], struct.unpack_from('<H', raw, 48)[0]
    for i in range(shnum):
        _n, stype, sflags, saddr, soff, ssz = struct.unpack_from('<6I', raw, shoff + i * shentsize)
        if stype == 1 and ssz >= 4 and not (sflags & 4):
            for j_, w_ in enumerate(struct.unpack_from('<%dI' % (ssz // 4), raw, soff)):
                ROMWORDS.add(w_)
                if luiflow: ROMWORDLOC.append((w_, saddr + 4 * j_))   # pt-rompp: value and location
    def romword(A):
        for va, off, fsz in segs:
            if va <= A and A + 4 <= va + fsz: return struct.unpack_from('<I', raw, off + A - va)[0]
        return None
    if ROMINIT['on']:
        # pt-ppbases --rom-init: any word of a PROGBITS section (the clear table lies in .text)
        def anyword(A):
            for i in range(shnum):
                _n, stype, sflags, saddr, soff, ssz = struct.unpack_from('<6I', raw, shoff + i * shentsize)
                if stype == 1 and saddr <= A and A + 4 <= saddr + ssz: return struct.unpack_from('<I', raw, soff + A - saddr)[0]
            return None
        b0, b1 = syms.get('_bss_start'), syms.get('_bss_end')
        assert b0 is not None and b1 is not None and (b1 - b0) % 12 == 0, 'rom-init: no _bss_start/_bss_end clear table'
        for e_ in range(b0, b1, 12):
            lo_, hi_, z_ = anyword(e_), anyword(e_ + 4), anyword(e_ + 8)
            assert z_ == 0 and lo_ <= hi_, ('rom-init: unexpected clear-table entry', hex(e_))
            if lo_ < hi_: ROMINIT['ZERO'].append((lo_, hi_))
        for n_, a_ in list(ROMINIT['RO'].items()):
            w_ = anyword(a_)
            if w_ is None: del ROMINIT['RO'][n_]
            else: ROMINIT['RO'][n_] = (a_, w_)
    def jtable(A, lo, hi):
        out = set()
        while len(out) < 1024:
            w = romword(A)
            if w is None or not (lo <= w < hi): break
            out.add(w); JTLOC.add(A); A += 4
        return out
    roaddr = {a_: n_ for n_, (a_, w_) in ROMINIT['RO'].items()} if ROMINIT['on'] else {}
    roots = [a for a, (n, sz) in fstart.items() if n in bound and 0x40001d80 <= a]
    # pt-rompp --rom-lui-flow: instructions inside a body that something outside it may enter (a branch, j or jal of
    # any other ROM code, or a word of the ROM ELF's data), where the flow assumes nothing
    MIDIN = []
    if luiflow:
        for b_, (mn_, ops_) in dis.items():
            if mn_ in CBR or mn_ in ('j', 'jal'):
                t_, _ = jtarget(ops_)
                if t_ is not None: MIDIN.append((t_, b_))
        # a word of the body's own switch table (found by jtable, read while it points into the body) is the switch
        # jr's edge, which the flow already has; every other data word pointing into a body is an outside entry
        # (checked when the body's flow runs, after its own scan has read its tables)
        MIDIN += [(w_, ('loc', l_)) for w_, l_ in ROMWORDLOC]
    def midin(lo, hi):
        return {t_ for t_, b_ in MIDIN if lo < t_ < hi and not (isinstance(b_, int) and lo <= b_ < hi) and not (isinstance(b_, tuple) and b_[1] in JTLOC)}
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
        def scan(IN):
          # IN (luiflow): instruction -> the lui values every path into it carries; None: the old per-label tracking
          f.ins = {}
          lui = {}; jts = set(); switch_jr = set(); luiany = {}; prev = []
          for b, mn, ops in body(a):
            o = ops_of(ops); rel = []
            if IN is not None: lui = dict(IN.get(b) or {})
            # a switch dispatch: jr rX right after `lw rX,0(rY)` that follows `add rY,..` (table + index); any
            # other indirect jr (`lw t1,N(slot table)`) is an indirect tail call
            if mn == 'jr' and o and o[0] != 'ra':
                def lastdef(r, k):
                    for j in range(k - 1, max(-1, k - 12), -1):
                        mj, oj = prev[j]
                        if mj in STORES or mj in CBR or not oj: continue
                        if oj[0] == r: return j
                    return None
                j = lastdef(o[0], len(prev))
                if j is not None and prev[j][0] == 'lw' and len(prev[j][1]) == 2:
                    mm = re.fullmatch(r'0\((\w+)\)', prev[j][1][1])
                    k = lastdef(mm[1], j) if mm else None
                    if k is not None and prev[k][0] == 'add': switch_jr.add(b)
            # table addresses for the switch search: lui+addi pairs anywhere in the body (not reset at labels)
            if mn == 'lui' and len(o) == 2: luiany[o[0]] = int(o[1], 16) << 12
            elif mn == 'addi' and len(o) == 3 and o[1] in luiany:
                A2 = (luiany[o[1]] + int(o[2])) & 0xffffffff
                if 0x3ff00000 <= A2 < 0x3ff40000: jts |= jtable(A2, a, a + fstart[a][1])
            prev = (prev + [(mn, o)])[-12:]
            if IN is None and b in targets: lui = {}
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
                        # pt-ppbases fix (shared path): the synthesised relocation names the accessed address, NAME+k.
                        # The main loop uses symbol+addend as the address and drops the displayed immediate (stage 0e),
                        # so the addend is k; before, it was k - imm, and every ROM load or store of a named DRAM global
                        # through lui+imm went to NAME + k - imm (e.g. pTxRx+0x698 for `lw a4,-1688(a5)`)
                        nm, k = dname(A); rel.append(('R_RISCV_LO12_S' if mn in STORES else 'R_RISCV_LO12_I', '%s%+#x' % (nm, k) if k else nm))
                    elif A in roaddr:   # pt-ppbases --rom-init: a linker-script name in the ROM's read-only data
                        rel.append(('R_RISCV_LO12_S' if mn in STORES else 'R_RISCV_LO12_I', roaddr[A]))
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
          return switch_jr, jts
        switch_jr, jts = scan(None)
        if luiflow:
            nold = sum(len(i['rel']) for i in f.ins.values())
            switch_jr, jts = scan(rom_lui_flow(body(a), a, a + fstart[a][1], switch_jr, jts, jtarget, midin(a, a + fstart[a][1])))
            ROMLUI[0] += nold; ROMLUI[1] += sum(len(i['rel']) for i in f.ins.values())
        # switch dispatches and the targets of the tables found (empty: unknown, every instruction)
        f.jr_switch = switch_jr; f.jt = jts if switch_jr else set()
        fns.append(f)
    return fns

ROMLUI = [0, 0]   # pt-rompp: synthesised ROM relocations without / with --rom-lui-flow (only counted with it)
CALLEE_SAVED = {'sp', 'gp', 'tp'} | {'s%d' % i for i in range(12)} | {'fp'}
def rom_lui_flow(insns, lo, hi, switch_jr, jts, jtarget, midin=()):
    """pt-rompp --rom-lui-flow: must-constant lui values per instruction of one ROM body. The transfer is
    load_rom's: `lui rd` sets rd; any other instruction whose first operand is a register it writes (not a store,
    branch or j) kills it; a call (jal/jalr) kills every register except the callee-saved ones. Edges: fall-through,
    branch targets and j targets inside the body, a switch jr's table targets (every instruction when no table was
    found), no successor after ret or any other jr (a tail call). Extra edges only lose values, so the edge set is an
    over-approximation. Unreached instructions get nothing; so do `midin` instructions (entered from outside the body)."""
    order = [b for b, _, _ in insns]; at = {b: (mn, ops) for b, mn, ops in insns}
    nxt = {order[i]: order[i + 1] for i in range(len(order) - 1)}
    def succs(b):
        mn, ops = at[b]; o = ops_of(ops); n = [nxt[b]] if b in nxt else []
        if mn in CBR:
            t, _ = jtarget(ops); return n + ([t] if t is not None and t in at else [])
        if mn == 'j':
            t, _ = jtarget(ops); return [t] if t is not None and t in at else []
        if mn == 'ret' or (mn == 'jr' and o == ['ra']): return []
        if mn == 'jr':
            if b in switch_jr: return sorted(t for t in jts if t in at) if jts else list(order)
            return []
        if mn == 'jal':
            t, _ = jtarget(ops); return n + ([t] if t is not None and t in at else [])
        return n
    def transfer(mn, ops, s):
        s = dict(s); o = ops_of(ops)
        if mn == 'lui' and len(o) == 2:
            v = int(o[1], 16) << 12; s[o[0]] = v - (1 << 32) if v >= 1 << 31 else v
        elif o and re.fullmatch(r'[a-z][a-z0-9]*', o[0]) and mn not in STORES and mn not in CBR and mn != 'j':
            s.pop(o[0], None)
        if mn in ('jal', 'jalr'): s = {r: v for r, v in s.items() if r in CALLEE_SAVED}
        return s
    IN = {b: {} for b in [lo] + sorted(midin) if b in at}
    work = list(IN)
    while work:
        b = work.pop(); out = transfer(at[b][0], at[b][1], IN[b])
        for t in succs(b):
            if t not in IN: IN[t] = out; work.append(t)
            else:
                m = {r: v for r, v in IN[t].items() if out.get(r) == v}
                if m != IN[t]: IN[t] = m; work.append(t)
    return IN

EXT_FLAGS = {'ptr', 'retain', 'cesc', 'write', 'wval', 'wdeep', 'note', 'narrow_store', 'xfer'}
def load_ext_table(path):
    """pt-arity: ext_table.json {"functions": {NAME: entry}}. Entry fields (ext_table_schema in
    EXT-TABLE.md): nargs, variadic, kind (call|copy|zero|charw), args[i] and varargs with flags ptr,
    retain, cesc, write (null | "any" | [[off, size], ...]), wval (data|ptr), wdeep; ret (void|scalar|
    untracked|unknown|{"derived": [i, ...], "offset": same|unknown}; "same" needs one i). Malformed entries
    are an error."""
    T = (json.load(open(path)) if isinstance(path, str) else path)['functions']   # pt-stack: or a dict (--cb-tables 'ext')
    for n, e in T.items():
        assert isinstance(e.get('nargs'), int) and 0 <= e['nargs'] <= 8, (n, 'nargs')
        assert e.get('kind', 'call') in ('call', 'copy', 'zero', 'charw'), (n, 'kind')
        assert len(e.get('args', [])) == e['nargs'], (n, 'args length != nargs')
        for f in e.get('args', []) + ([e['varargs']] if e.get('variadic') else []):
            assert set(f) <= EXT_FLAGS, (n, set(f) - EXT_FLAGS)
            w = f.get('write')
            assert w is None or w == 'any' or (isinstance(w, list) and all(len(r) == 2 for r in w)), (n, 'write')
            assert f.get('wval', 'data') in ('data', 'ptr'), (n, 'wval')
            assert f.get('xfer') is None or (isinstance(f['xfer'], int) and 0 <= f['xfer'] < e['nargs']), (n, 'xfer')
        r = e.get('ret')
        assert r in ('void', 'scalar', 'untracked', 'unknown') or (isinstance(r, dict) and r.get('offset') in ('same', 'unknown') and isinstance(r.get('derived'), list)
                and r['derived'] and all(0 <= i < max(e['nargs'], 1) for i in r['derived']) and (r['offset'] == 'unknown' or len(r['derived']) == 1)), (n, 'ret')
        assert e.get('variadic', False) is False or 'varargs' in e, (n, 'variadic without varargs')
    return T

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--alloc', action='append', default=[])
    ap.add_argument('--field', action='append', default=[])
    ap.add_argument('--max-passes', type=int, default=None, help='stop after N passes and print a NOT CONVERGED snapshot (lower bounds only)')
    ap.add_argument('--gfield', action='append', default=[], help='SYMBOL:OFF:SIZE, a field of a global (anchor-aware)')
    ap.add_argument('--extern-entry', action='append', default=[])
    ap.add_argument('--rom-ld', action='append', default=[])
    ap.add_argument('--dump', default=None)
    ap.add_argument('--trace-args', action='append', default=[], help='FN: print the a0-a7 atoms every analysed call site passes to FN (TRACE lines)')
    ap.add_argument('--osi-arity', default=None, help='osi_arity.py output: argument counts of the OS adapter slots')
    ap.add_argument('--coa-arity', default=None, help='pt-stack: osi_arity.py --coex output: the coexistence adapter table '
                    '(g_coa_funcs_p) is an adapter table as g_osi_funcs_p is; its slots keep their own key space (offset + 0x10000)')
    ap.add_argument('--rom', default=None, help='C3 ROM ELF: analyse its pp/net80211 code (node/romview.py)')
    ap.add_argument('--rom-live-ld', action='append', default=[], help='linker scripts whose live names bind flash references to ROM bodies')
    ap.add_argument('--layout', action='append', default=[], help='TYPE=SUB@OFF,SUB@OFF,...: sub-objects of an allocation')
    ap.add_argument('--static-obj', action='append', default=[], help='TYPE=MEMBER_SUFFIX:SYM:STRIDE: a static array of objects')
    ap.add_argument('--rom-elf', default=None, help='eb lane: analyse the mask-ROM bodies retail binds (with --rom-bound)')
    ap.add_argument('--rom-bound', default=None, help='file: names the retail link binds to ROM')
    ap.add_argument('--rom-lui-flow', action='store_true', help='pt-rompp, with --rom-elf: track ROM lui bases by a must-constant '
                    'dataflow over each body (kept across labels where every path agrees, and in callee-saved registers '
                    'across calls) instead of dropping them at every branch target and call (see CHANGES.md)')
    ap.add_argument('--esc-keep-offsets', action='store_true', help='eb lane, assumption A-EXT: code outside the model copies pointers into --layout/--static-obj objects but does not offset them')
    ap.add_argument('--writes-out', default=None, help='eb lane: every recorded write and the escape set, as JSON')
    ap.add_argument('--channels', action='store_true', help='pt-channels: OS-adapter queue/timer/task/isr/event slots as channels, resolved indirect calls, leaky-only PARAM_IND (channels.py)')
    ap.add_argument('--entry-list', default=None, help='pt-channels: entries.py output; only these names (not every GLOBAL) are external entries')
    ap.add_argument('--rom-data-ld', action='append', default=[], help='pt-channels: ROM linker scripts; their DRAM names are ROM data read only through analysed flash twins')
    ap.add_argument('--slots-out', default=None, help='pt-channels (with --channels): function-pointer slot table (what each global or heap field holding a function address can hold), as JSON')
    ap.add_argument('--dispatch', default=None, help='n80-proofs2, with --channels: dispatch/1 JSON, dispatcher call sites resolved to a census-complete handler set (in-run checks; DISPATCH lines)')
    ap.add_argument('--ctx-guard', action='append', default=[], help="n80-proofs2, with --channels: FN+0xADDR=CTX, a call site that runs only in context CTX (e.g. task:ppTask); GUARD lines")
    ap.add_argument('--contexts-out', default=None, help='pt-channels (with --channels): execution contexts per function, as JSON')
    ap.add_argument('--ext-table', default=None, help='ext_table.json: arity, retain, write and return model of every named external (pt-arity); replaces the built-in COPY/ZERO/NOESC/CHARW sets')
    ap.add_argument('--indirect-ext', choices=('escape', 'ignore'), default='escape',
                    help='an indirect call whose target may lie outside the analysed set (its target register holds anything but analysed function addresses): '
                         'escape (default, sound) puts the argument registers into ESC; ignore restores the pre-pt-arity behaviour (analysed targets only)')
    # pt-types lane (claude/pt-types): opt-in precision options, see CHANGES.md
    ap.add_argument('--exact-ret', action='store_true', help='pt-types: a direct call to an analysed function returns only what its ret sites return (no added X)')
    ap.add_argument('--fnptr', action='store_true', help='pt-types: function-pointer model (indirect calls resolved through function atoms, '
                    'initial data relocations, escaped function pointers and globals; see CHANGES.md)')
    ap.add_argument('--entry-refs', default=None, help='pt-types, with --fnptr: file of names code outside the analysed set refers to (entry_refs.py); '
                    'only those (and ROM-script names, --extern-entry, escaped function pointers) are external entry points')
    ap.add_argument('--auto-alloc', action='store_true', help='pt-types: every OS-adapter allocation call not matched by --alloc is its own '
                    'tracked type, named @FUNCTION+0xADDR (allocation-site abstraction for heap containers)')
    ap.add_argument('--diag-no-cascade', action='store_true', help='pt-types, DIAGNOSTIC ONLY (unsound): untracked loads do not return ESC, '
                    'so the ESCAPE lines list root escapes; output is marked and is not evidence')
    ap.add_argument('--asub-sites', default=None, help="pt-types: apply A-SUB only at the sites listed in this file (FN+0xADDR), or 'all'; "
                    'print an ASUB line for every site that needed it')
    ap.add_argument('--zero-init', action='store_true', help='pt-types: never-stored words of zeroed heap objects and .bss globals read 0')
    ap.add_argument('--merge-writes', action='store_true', help='pt-types: one WRITE/GWRITE record per site with the values joined (memory)')
    ap.add_argument('--copy-exact', action='store_true', help='pt-types: memcpy of a constant length from a known offset of a tracked object copies only the overlapping words')
    # pt-index: element-level precision for indexed global tables (all opt-in; see CHANGES.md)
    ap.add_argument('--index', action='store_true', help='pt-index: scalar ranges (R atoms) from byte/half loads, masks, shifts and '
                    'bounds-check guards; a global plus a ranged index is a set of element offsets (E) instead of any offset')
    ap.add_argument('--gtable', action='append', default=[], help='pt-index, with --index: SYM:OFF:STRIDE:N, a table of N elements of '
                    'STRIDE bytes at SYM+OFF (anchor-aware); an index the guards do not bound stays in the table only under A-TIDX')
    ap.add_argument('--tidx-sites', default=None, help="pt-index: apply A-TIDX (an unbounded index into a --gtable stays in the table) "
                    "only at the sites listed in this file (FN+0xADDR); 'none' (the default) nowhere; 'all' everywhere, a DIAGNOSTIC "
                    "mode (ruling 2026-12-21: A-TIDX is not a bare premise); every site is printed (TIDX)")
    # pt-stack: a stack address passed to an analysed callee escapes only what the callee's summary reads (stackuse.py)
    ap.add_argument('--stack-summaries', action='store_true', help='pt-stack: a caller stack address passed to an analysed callee escapes only '
                    'the frame slots the callee may read and joins X | ESC into the slots it may write (stackuse.py summaries), unless the '
                    'callee may retain or return it or its ranges are unknown; every such call site prints a STACK line')
    ap.add_argument('--stack-ires', default=None, help='pt-stack, with --stack-summaries and --fnptr/--channels: a JSON file of indirect-call '
                    'resolutions; read as seeds if it exists (each site joins what this run finds) and written at the end')
    # pt-ppbases: what the ROM leaves in ROM data at application start (opt-in; see CHANGES.md)
    ap.add_argument('--rom-init', action='store_true', help='pt-ppbases, with --rom-elf and --zero-init: a never-stored word of ROM data '
                    'that the ROM reset code zeroes (its clear table) reads 0; a linker-script name in the ROM read-only data holds '
                    'the word the mask ROM holds there (assumption A-ROMBSS, see CHANGES.md)')
    ap.add_argument('--data-zero', action='store_true', help='pt-ppbases, with --zero-init: a never-stored, unrelocated word of an analysed '
                    "member's initialised data whose bytes are 0 reads NULL (pt-channels' zero_word, without --channels)")
    ap.add_argument('--ctz-range', action='store_true', help='pt-ppbases, with --index: a direct call to __ctzsi2 returns 0..31 or -1 '
                    '(the ROM body, read by hand; see CHANGES.md)')
    ap.add_argument('--count-loops', action='store_true', help='pt-ppbases, with --index: a unit-step counting loop that ends at '
                    '`bne r, K` keeps r below K on its back edge (structural check; see CHANGES.md)')
    ap.add_argument('--ptr-ne-refine', action='store_true', help='pt-wpafuncs: on the not-equal edge of beq/bne p, q where q holds '
                    'exactly one atom, the address of a global at a known offset (one concrete address), that atom is removed from p '
                    '(when p holds others): a pointer stepped through a static table until it equals the end address stays inside '
                    'the table; one PTRNE line per site')
    ap.add_argument('--ind-multi-ext', action='store_true', help='pt-wpafuncs, with --fnptr and --ext-table: an indirect call or '
                    'tail call whose target holds only the addresses of two or more undefined symbols, each with an ext-table '
                    'entry of kind call (and NULL), calls one of them: each entry is applied to the same caller state and the '
                    'results are joined (registers, frame, stack-escape flag), instead of an unresolved call; one MULTIEXT line per site')
    ap.add_argument('--cb-tables', default=None, help='pt-stack, with --fnptr and --ext-table: callback tables registered from outside '
                    '(cb-tables/1 JSON: a holder field, its permitted writers, the outside slot contents from a source census, and '
                    'ext-table entries for the slot functions); checked during the run, a CBTABLE line per table')
    ap.add_argument('--osi-tail', action='store_true', help='pt-stack: a tail jump whose target holds only OS-adapter slot atoms is '
                    'that adapter call followed by a return (the jalr form already is)')
    ap.add_argument('--osi-timer-extent', action='store_true', help='pt-stack: the OS-adapter timer slots write only the 20-byte '
                    'ETSTimer their first argument points to (X) and keep no pointer to it; _timer_setfn still keeps its callback and argument')
    ap.add_argument('--stack-subword-scalar', action='store_true', help='pt-stack, with --stack-summaries: a callee byte or halfword '
                    "load from the caller's frame reads no pointer (the main loop's own rule for sub-word loads); block reads still count")
    ap.add_argument('--subword-store-scalar', action='store_true', help='pt-stack (ruling 2026-12-22): a byte or halfword store writes a '
                    'scalar, except in functions that shift a value that may be a pointer (byte-assembled pointers keep their values)')
    ap.add_argument('--scalar-objects', default=None, help='pt-stack: scalar-objects/1 JSON: ranges of globals that a writer census shows hold '
                    'only scalars; loads and copies inside them read X; an exact-offset write by an unlisted function voids the claim')
    ap.add_argument('--scalar-rodata-strings', action='store_true', help='pt-stack: mergeable string sections without relocations are '
                    'pointer-free objects (as --scalar-objects, no writers)')
    ap.add_argument('--ret-uses', default=None, help='pt-stack, with --fnptr: ret-uses/1 JSON: entry points whose outside callers '
                    '(by a source census) only test the returned value against NULL (use null-test), or only read bytes [p, p+max) of it '
                    '(use read-bytes, pt-getie: those words\' contents escape, p does not); claims hold while the address has not escaped')
    ap.add_argument('--bytecopy-offsets', action='store_true', help='pt-stack: a byte-copy-guarded sub-word store at a known offset '
                    'of a global or plain heap object writes the copied content to the overlapping words instead of smearing the object')
    ap.add_argument('--osi-event-copy', action='store_true', help='pt-stack: the adapter _event_post copies size bytes of its '
                    'data argument (esp_event_post): only those bytes\' contents escape, nothing is written through it')
    ap.add_argument('--ind-arity', default=None, help='pt-stack: JSON {"sites": {"FN+0xADDR": {"nargs": N, "provenance": ...}}}: '
                    'the callee type at an indirect call passes only the first N argument registers')
    ap.add_argument('--copy-bounds', default=None, help='pt-stack: JSON {"sites": {"FN+0xADDR": {"max": N, "provenance": ...}}}: '
                    'a reviewed bound on a block copy\'s length at that call (used by --range-copies)')
    ap.add_argument('--range-copies', action='store_true', help='pt-stack: a block copy of a known (or --index-bounded) length into a '
                    'global at a known offset or element set writes only the overlapping words instead of smearing the whole object')
    ap.add_argument('--range-copies-heap', action='store_true', help='pt-maclist: the same for a tracked heap type at a known offset '
                    '(no --layout, --stride or sub-range): the copy writes only the words overlapping [o, o + n), no smear (needs --range-copies)')
    ap.add_argument('--null-edges', action='store_true', help='pt-getie: on the zero edge of beqz/bnez r (taken for beqz, '
                    'fall-through for bnez), r holds exactly 0: its pointer atoms are dropped on that edge')
    ap.add_argument('--null-index', action='store_true', help='pt-getie, with --index: in an add of a pointer set and a bounded '
                    'index, a scalar base (NULL) plus the index stays an exact R when it is below 0x1000 (A-NULL), instead of X')
    ap.add_argument('--const-add', action='store_true', help='pt-getie, with --index: add of a pointer set and an exact constant '
                    '(absolute lui value or constant) moves each pointer by it (as addi) instead of giving unknown offset plus X')
    ap.add_argument('--a1-live', action='store_true', help='pt-getie, with --stack-summaries and --exact-ret: A-RET32 as a checked '
                    'fact. a1 after a call is X where liveness shows it written before any read, and a return defines no a1 '
                    'value where no caller may read it (interprocedural: direct callers\' liveness; entries and address-taken '
                    'functions always count as read, except entries declared void/scalar, A-PROTO)')
    ap.add_argument('--su-quiet-frame', action='store_true', help='pt-getie, with --stack-summaries: an own-frame address handed '
                    'to an OSI_QUIET adapter slot, or word-stored at a known offset of the own frame, does not leak the frame '
                    '(wifi_log\'s va_list)')
    ap.add_argument('--su-copy-bounds', action='store_true', help='pt-getie, with --stack-summaries and --copy-bounds: the summaries '
                    'use the reviewed copy-bounds entries for copy-kind externals (e.g. strcpy of constant strings)')
    ap.add_argument('--event-types', default=None, help='pt-getie, with --stack-summaries: event-types/1 JSON: the event-post '
                    'wrapper and the event ids whose declared payload type has no pointer member: a frame payload it reads '
                    'for such an id (constant id, size within the type) does not escape its contents')
    ap.add_argument('--bl-arith-clears', action='store_true', help='pt-getie: an addi of a non-zero constant drops the '
                    'byte-copy tag of a loaded sub-word value (the sum is not a copy of memory bytes)')
    ap.add_argument('--queue-items', default=None, help='pt-getie: queue-items/1 JSON {"sites": {"FN+0xADDR": {"size": N, '
                    '"item_arg": i, "out_args": [j], "provenance": ...}}}: at that OS-adapter queue-send call the adapter copies N '
                    'bytes of the item into the queue and keeps no pointer (an out argument receives a scalar); also used by '
                    'the stack summaries')
    ap.add_argument('objs', nargs='+')
    A = ap.parse_args()
    if A.data_zero and not A.zero_init:
        ap.error('--data-zero needs --zero-init')
    if A.ctz_range and not A.index:
        ap.error('--ctz-range needs --index')
    if (A.su_quiet_frame or A.su_copy_bounds) and not A.stack_summaries:
        ap.error('--su-quiet-frame and --su-copy-bounds need --stack-summaries')
    if A.su_copy_bounds and not A.copy_bounds:
        ap.error('--su-copy-bounds needs --copy-bounds')
    if A.a1_live and not (A.stack_summaries and A.exact_ret):
        ap.error('--a1-live needs --stack-summaries and --exact-ret')
    if A.null_index and not A.index:
        ap.error('--null-index needs --index')
    if A.const_add and not A.index:
        ap.error('--const-add needs --index')
    if A.count_loops and not A.index:
        ap.error('--count-loops needs --index')
    if A.rom_lui_flow and not A.rom_elf: ap.error('--rom-lui-flow needs --rom-elf')
    if A.rom_init and not (A.rom_elf and A.zero_init):
        ap.error('--rom-init needs --rom-elf and --zero-init')
    ROMINIT['on'] = bool(A.rom_init)
    if A.channels and A.fnptr:
        # pt-channels and pt-types both model function pointers (channels.py / --fnptr); one at a time
        ap.error('--channels and --fnptr are alternative function-pointer models: use one')
    EXT = load_ext_table(A.ext_table) if A.ext_table else None
    RETNULL, FNADDR = set(), set()
    RETREAD = {}   # pt-getie: ret-uses 'read-bytes' entries: name -> bytes read
    if A.ret_uses:
        # pt-stack --ret-uses: only 'null-test' is defined: every outside call site compares the result with NULL and uses
        # it no other way, so the returned pointer reaches no outside code
        ru_ = json.load(open(A.ret_uses)); assert ru_.get('schema') == 'ret-uses/1', 'ret-uses schema'
        for n_, e_ in ru_['functions'].items():
            # pt-getie: 'read-bytes' {max: N}: every outside call site only reads bytes [p, p + N) of the result p (no
            # store through it, no pointer derived from it kept or passed on beyond those reads); the read bytes may be
            # copied into outside memory, so the contents of the words overlapping [p, p + N) escape, p itself does not
            if e_.get('use') == 'read-bytes':
                assert isinstance(e_.get('max'), int) and 0 < e_['max'] <= 4096, ('ret-uses read-bytes max', n_)
                RETREAD[n_] = e_['max']; continue   # (needs --exact-ret: otherwise a1 joins a0, checked below)
            assert e_.get('use') == 'null-test', ('ret-uses', n_)
            RETNULL.add(n_)
    if RETREAD and not (A.fnptr and A.exact_ret):
        # pt-getie: without --exact-ret a1 joins a0 at returns and would be covered by the read-bytes claim too
        ap.error('--ret-uses read-bytes needs --fnptr and --exact-ret')
    CBT = json.load(open(A.cb_tables)) if A.cb_tables else None
    if CBT is not None:
        # pt-stack --cb-tables: the slot functions' ext-table entries join the table
        if not (A.fnptr and EXT is not None): ap.error('--cb-tables needs --fnptr and --ext-table')
        assert CBT.get('schema') == 'cb-tables/1', 'cb-tables schema'
        CBEXT = load_ext_table({'functions': CBT.get('ext', {})})
        for n_ in CBEXT: assert n_ not in EXT, ('--cb-tables ext entry already in the ext table', n_)
        EXT.update(CBEXT)
    OSI = {int(k): v for k, v in json.load(open(A.osi_arity)).items()} if A.osi_arity else {}
    COPYB, COPYB_USED = None, set()
    RCHEAP = {}; HSIZE = {}   # pt-maclist --range-copies-heap: (fn, addr) -> (length, offset, object size) of each heap copy written by
    # range; HSIZE: type -> the constant sizes of its allocation sites (None once a birth has no constant size; review 88)
    EVT, EVT_USED = None, set()
    QITEMS, QIT_USED = None, set()
    QSEND = {'_queue_send', '_queue_send_from_isr', '_queue_send_to_back', '_queue_send_to_front'}
    if A.queue_items:
        qj_ = json.load(open(A.queue_items)); assert qj_.get('schema') == 'queue-items/1', 'queue-items schema'
        assert all(isinstance(e.get('size'), int) and 0 < e['size'] <= 4096 and isinstance(e.get('item_arg'), int) and e.get('provenance')
                   for e in qj_['sites'].values()), 'queue-items: every site needs size, item_arg and a provenance'
        QITEMS = qj_['sites']
    if A.event_types:
        EVT = json.load(open(A.event_types)); assert EVT.get('schema') == 'event-types/1', 'event-types schema'
        assert all(e.get('pointer_free') is True and isinstance(e.get('size'), int) and e.get('provenance') for e in EVT['ids'].values()), \
            'event-types: every id needs pointer_free true, a size and a provenance'
        if not A.stack_summaries: ap.error('--event-types needs --stack-summaries')
    INDAR, INDAR_USED = {}, set()
    if A.ind_arity:
        iaj_ = json.load(open(A.ind_arity)); assert iaj_.get('schema') == 'ind-arity/1', 'ind-arity schema'
        assert all(e.get('provenance') for e in iaj_['sites'].values()), 'ind-arity: every site needs a provenance'
        for k_, e_ in iaj_['sites'].items():
            fn_, ad_ = k_.rsplit('+', 1); INDAR[(fn_, int(ad_, 16))] = int(e_['nargs'])
    if A.copy_bounds:
        cbj_ = json.load(open(A.copy_bounds)); assert cbj_.get('schema') == 'copy-bounds/1', 'copy-bounds schema'
        COPYB = {k: int(e['max']) for k, e in cbj_['sites'].items()}
        assert all(e.get('provenance') for e in cbj_['sites'].values()), 'copy-bounds: every site needs a provenance'
        if not A.range_copies: ap.error('--copy-bounds needs --range-copies')
    if A.range_copies_heap and not A.range_copies: ap.error('--range-copies-heap needs --range-copies')
    if A.coa_arity: OSI.update({COA_BASE + int(k): v for k, v in json.load(open(A.coa_arity)).items()})   # pt-stack
    allocs = {}
    for s in A.alloc:
        # TYPE=SLOT:SIZE, or TYPE=SLOT:*@FN (any size, only at calls inside function FN)
        t, rest = s.split('='); slot, size = rest.split(':', 1)
        if size.startswith('*@'): allocs[(int(slot), '*', size[2:])] = t
        else: allocs[(int(slot), int(size))] = t
    # pt-getie --const-add bounds check: an allocated type's size, when every --alloc entry for it has a fixed size
    TSIZE = {}
    for (k_, t_) in allocs.items():
        sz_ = k_[1] if len(k_) == 2 else None
        TSIZE[t_] = None if (sz_ is None or (t_ in TSIZE and TSIZE[t_] is None)) else max(TSIZE.get(t_, 0), sz_)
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
        return ('G',) + gkey(mem, sym, k)
    funcs, byname, glob_defs = [], collections.defaultdict(list), set()
    GDEFS_BY = collections.defaultdict(list)   # pt-wpafuncs --ptr-ne-refine premise (c): global name -> defining members
    BOUND = set(open(A.rom_bound).read().split()) if A.rom_bound else set()
    for i, p in enumerate(A.objs):
        fl, gd, _ = load_member(p, p)
        for g in gd:
            if g in LOCS[p]: GDEF.setdefault(g, (p, LOCS[p][g][0], LOCS[p][g][1]))
        if A.rom_elf: fl = [f for f in fl if not (f.name in BOUND and f.bind in ('GLOBAL', 'WEAK'))]
        funcs += fl; glob_defs |= gd
        for g in gd: GDEFS_BY[g].append(p)
        for f in fl: byname[(p, f.name)].append(f); byname[(None, f.name)].append(f) if f.bind in ('GLOBAL', 'WEAK') else None
    if A.rom_elf:
        fl = load_rom(A.rom_elf, BOUND, A.rom_ld, luiflow=A.rom_lui_flow)
        if A.rom_lui_flow: print('# rom-lui-flow: %d synthesised ROM relocations (per-label tracking: %d)' % (ROMLUI[1], ROMLUI[0]), file=sys.stderr)
        funcs += fl
        for f in fl: byname[('ROM', f.name)].append(f); byname[(None, f.name)].append(f)
        print('# ROM: %d functions (%d bound roots)' % (len(fl), len([f for f in fl if f.name in BOUND])), file=sys.stderr)
    ROMRO_BY_ADDR = {a_: n_ for n_, (a_, w_) in ROMINIT['RO'].items()} if A.rom_init else {}   # pt-ppbases
    ABS = {}; ROMODD = []
    if A.rom:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'node'))
        import romview
        rfns, rtaken, rlive, ABS, ROMODD = romview.load(A.rom, A.rom_live_ld, Fn)
        # a ROM-bound name's flash copy is never linked in: drop it, and bind the name to the ROM body
        funcs = [f for f in funcs if f.name not in rlive]
        for k in [k for k in byname if k[1] in rlive]: del byname[k]
        for f in rfns: byname[('ROM', f.name)].append(f)
        for n, f in rlive.items(): byname[(None, n)] = [f]
        funcs += rfns
        print('# rom: %d bodies, %d address-taken, %d live names, %d out-of-function branches' % (len(rfns), len(rtaken), len(rlive), len(ROMODD)), file=sys.stderr)
        for x in ROMODD: print('# rom odd branch', x, file=sys.stderr)
    OSI_ABS = ABS.get('g_osi_funcs_p')
    COA_ABS = ABS.get('g_coa_funcs_p') if A.coa_arity else None   # pt-stack --coa-arity
    def gkey(mem, s_, k):
        # flash relocations of ROM-script data names and ROM absolute addresses share the @abs object;
        # every other address is anchor-aware (canon)
        if s_ in ABS and s_ != 'g_osi_funcs_p' and not (A.coa_arity and s_ == 'g_coa_funcs_p'): return ('@abs', ABS[s_] + k)
        return canon(mem, s_, k)
    def resolve(mem, sym):
        r = byname.get((mem, sym)) or byname.get((None, sym))
        return r[0] if r and len(r) == 1 else (r[0] if r else None)
    OSIKEY[0] = canon(None, 'g_osi_funcs_p', 0)
    if A.coa_arity: COAKEY[0] = canon(None, 'g_coa_funcs_p', 0)
    # pt-index: section sizes (a global's object is its defining section, as for the unknown-offset atom) and
    # the declared tables, by section: (base, stride, n)
    GSIZE, TABLES = {}, collections.defaultdict(list)
    if A.index:
        for p in A.objs:
            for l in sh(READELF, '-SW', p).splitlines():
                m = re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+\S+\s+[0-9a-f]+\s+[0-9a-f]+\s+([0-9a-f]+)', l)
                if m: GSIZE['%s:%s' % (p.split('/')[-1], m[1])] = int(m[2], 16)
        for spec in A.gtable:
            sym, off, stride, n = spec.split(':'); sec, base = canon(None, sym, int(off))
            if sec not in GSIZE: raise SystemExit('--gtable %s: %s is not a section of the analysed members' % (spec, sec))
            TABLES[sec].append((base, int(stride), int(n)))
    rom_names = set()
    for ld in A.rom_ld:
        for l in open(ld):
            m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?(\w+)\s*=\s*0x', l)
            if m: rom_names.add(m[1])
    PNE_SECS = set()
    if A.ptr_ne_refine:
        # pt-wpafuncs --ptr-ne-refine (review 96): the rule needs one key = one address. Fail closed: refuse the option
        # unless (a) member basenames are unique, (b) no member has two sections of one name, (c) no global is defined
        # by two members; refine only with keys 'member:section' of an analysed member (PNE_SECS), never a section
        # that defines a name some ROM linker script or the --rom-bound list names (ROM-bound or ROM-derived atoms)
        bases_ = [x.split('/')[-1] for x in A.objs]
        if len(set(bases_)) != len(bases_): raise SystemExit('--ptr-ne-refine: member basenames are not unique')
        for x in A.objs:
            nm_ = [m[1] for m in (re.match(r'\s*\[\s*\d+\]\s+(\S+)', l) for l in sh(READELF, '-SW', x).splitlines()) if m]
            if len(set(nm_)) != len(nm_): raise SystemExit('--ptr-ne-refine: %s has two sections of one name' % x)
        dup_ = sorted(g for g, ms in GDEFS_BY.items() if len(ms) > 1)
        if dup_: raise SystemExit('--ptr-ne-refine: globals defined by two members: %s' % ' '.join(dup_[:10]))
        romn_ = set(rom_names) | set(BOUND)
        for ld in list(A.rom_data_ld) + list(A.rom_live_ld):
            for l in open(ld):
                m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?(\w+)\s*=\s*0x', l)
                if m: romn_.add(m[1])
        for x in A.objs:
            b_ = x.split('/')[-1]; locs_ = LOCS.get(x, {})
            romsec_ = {sec_ for n_, (sec_, _) in locs_.items() if n_ in romn_}
            PNE_SECS |= {'%s:%s' % (b_, sec_) for n_, (sec_, _) in locs_.items() if sec_ not in romsec_}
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
    if A.rom:
        for f in funcs:
            if f.mem == 'ROM' and f.name in rtaken: taken.add(id(f))
    # Anything outside the analysed set (ESP-IDF sources, the application, the mask ROM) can call a
    # global function or an address-taken one: their parameters also get X | ESC.
    FNKEYS = {canon(f.mem, f.name, 0) for f in funcs} | {canon(None, f.name, 0) for f in funcs if f.bind in ('GLOBAL', 'WEAK')}
    ENTRY = None
    RETKIND = {}
    if A.entry_list:
        # entries.py lines: NAME [TAB ret=scalar|ptr|unknown]
        for l in open(A.entry_list):
            q = l.split()
            if q and not l.startswith('#'): RETKIND[q[0]] = next((x[4:] for x in q[1:] if x.startswith('ret=')), 'unknown')
        ENTRY = set(RETKIND)
    def is_entry(f): return (f.bind in ('GLOBAL', 'WEAK')) if ENTRY is None else (f.name in ENTRY)
    # pt-channels: with --channels an address-taken function is an entry only while it is leaky (run_fn)
    if A.channels:
        entry_ext = {id(f) for f in funcs if is_entry(f) or f.name in rom_names or f.name in A.extern_entry}
    else:
        entry_ext = {id(f) for f in funcs if id(f) in taken or f.bind in ('GLOBAL', 'WEAK') or f.name in rom_names or f.name in A.extern_entry}
    # pt-types --fnptr: function atoms. A function's address is the G atom of its defining section and
    # offset (gatom/canon), so FNKEY maps that key back to the analysed body (ROM-bound names map to the
    # ROM body that replaces the dropped archive copy).
    FNKEY = {}
    ENTRY_REFS = {l.split()[0] for l in open(A.entry_refs) if l.strip() and not l.startswith('#')} if A.entry_refs else None
    # functions every C declaration declares `void`: an outside caller never reads what the body leaves in a0/a1
    # (or a non-pointer scalar: entry_refs.py's `scalar`; assumption A-PROTO, outside callers follow the C declarations)
    ENTRY_VOID = {l.split('\t')[0] for l in open(A.entry_refs) if l.rstrip('\n').endswith(('\tvoid', '\tscalar'))} if A.entry_refs else set()
    if A.fnptr:
        for (m_, n_), fl_ in list(byname.items()):
            g_ = resolve(m_, n_) if m_ is not None else (fl_[0] if fl_ else None)
            if g_ is None: continue
            k_ = canon(m_ if m_ not in (None, 'ROM') else None, n_, 0)
            if m_ is None or m_ == 'ROM': FNKEY.setdefault(k_, g_)
            else: FNKEY.setdefault(canon(m_, n_, 0), g_)
        if ENTRY_REFS is not None:
            # closed world: only functions something outside the analysed set names (or a ROM linker script
            # names, or --extern-entry) are entered from outside; address-taken functions are entered from
            # outside only once their address escapes (FNESC below)
            # (ROM bodies analysed by --rom-elf/--rom are entered from outside only like archive bodies: under the
            # ROM-closure assumption, ROM code outside the analysed closure does not run)
            entry_ext = {id(f) for f in funcs if f.name in ENTRY_REFS or f.name in A.extern_entry}
    FNESC = set(); GESC = set()
    # which functions an indirect call through an unknown pointer (X) can reach. Without --fnptr: every
    # address-taken function. With --fnptr a function address is never hidden in X except by escaping (the same
    # invariant ESC gives tracked objects), so: external entry points (named outside, or escaped: FNESC) and the
    # ROM bodies (ROM code may hold their addresses in ROM tables the model does not read)
    def xcallable(f):
        if not A.fnptr: return id(f) in taken
        return id(f) in entry_ext or (f.mem == 'ROM' and f.lo in ROMWORDS)
    def fnatom(x): return isinstance(x, tuple) and x[0] == 'G' and x[2] is not None and (x[1], x[2]) in FNKEY
    PARAM = collections.defaultdict(lambda: {r: frozenset() for r in ARGS})
    RET = collections.defaultdict(frozenset)
    FM = collections.defaultdict(lambda: collections.defaultdict(frozenset))
    GM = collections.defaultdict(lambda: collections.defaultdict(frozenset))
    SCALOBJ, SCALBAD, SCALUNK = {}, {}, collections.defaultdict(set)   # pt-stack --scalar-objects: section -> [(lo, hi, writers, name)]
    def scal_range(sec, lo_, hi_):
        # pt-stack --scalar-objects: [lo_, hi_) of the global section lies inside a census-backed pointer-free range
        if sec not in SCALOBJ or sec in SCALBAD: return False
        dep(('GM', sec))
        return any(l <= lo_ and hi_ <= h for l, h, _, _ in SCALOBJ[sec])
    GUNKSEEN = set()
    LOADC = {}   # pt-stack byte-copy guard: (function id, sub-word load site) -> pointer atoms the loaded object may hold
    SHIFTPTR, SUBWSITES = {}, set()   # pt-stack --subword-store-scalar: guarded functions; scalarised sites with a pointer value
    PTRNE = set()   # pt-wpafuncs --ptr-ne-refine: (function, address) of each branch that removed an atom
    MULTIEXT = set()   # pt-wpafuncs --ind-multi-ext: (function, address, names) of each site joined
    CBHOLD, CBBAD = {}, {}   # pt-stack --cb-tables: holder (section, offset) -> (table, permitted writers, pseudo-global); voided holders
    ESCSITES = collections.defaultdict(set); CURLOC = [None]
    ESC = set(); ESCAPES = collections.defaultdict(set); WILD = set(); WRITES = []
    ESCTYPESITES = collections.defaultdict(set)   # pt-types, PTSTO_DEBUG=escsites: (type, why) -> sites
    # pt-types --diag-no-cascade (DIAGNOSTIC ONLY, unsound): loads from untracked memory do not return ESC, so
    # each escape listed is a root escape of its type, not one reached through an earlier escape
    NOESC_VIEW = set()
    def EV(): return NOESC_VIEW if A.diag_no_cascade else ESC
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
    JCACHE = {}
    # pt-index: R bounds are widened (rhull) everywhere except at a function's forward edges (WR[0] False), so a
    # guard's narrowing survives the join after it; back edges and interprocedural joins widen (termination)
    WR = [True]
    # pt-types: the join cache keeps every cached pair's sets alive; PTSTO_JCACHE bounds it (memory, not results)
    JCAP = int(os.environ.get('PTSTO_JCACHE', '400000'))
    def join(a, b):
        # widening: more than WIDEN distinct offsets of one (kind, object) collapse to an unknown offset,
        # so loops that step a pointer terminate
        if b <= a: return a
        key = (a, b, WR[0]) if A.index else (a, b); r = JCACHE.get(key)
        if r is not None: return r
        u = a | b
        # pt-index: R atoms join into one (widened, rhull); X already covers them
        if A.index:
            rs = [x for x in u if isinstance(x, tuple) and x[0] == 'R']
            if rs and X in u: u = u.difference(rs)
            elif len(rs) > 1:
                h = rhull([x for x in a if isinstance(x, tuple) and x[0] == 'R'] if WR[0] else None, rs)
                u = u.difference(rs) | {h}
        # n80-proofs2 (convergence): X covers every constant and absolute address (the two collapses below
        # put X in their place), so a set holding X keeps only NULL among them. Without this the widening
        # was not monotone: after a collapse to {X, NULL} the same call sites re-added constants one at a
        # time, the set changed on every pass, and the global fixpoint never settled.
        if X in u and any(isinstance(x, tuple) and ((x[0] == 'C' and x[1] != 0) or x[0] == 'A') for x in u):
            u = frozenset(x for x in u if not (isinstance(x, tuple) and ((x[0] == 'C' and x[1] != 0) or x[0] == 'A')))
            if u == a: return a
        # eb lane: more than WIDEN distinct constants collapse to X (NULL is kept: A-NULL)
        if sum(1 for x in u if isinstance(x, tuple) and x[0] == 'C') > WIDEN:
            u = frozenset(x for x in u if not (isinstance(x, tuple) and x[0] == 'C' and x[1] != 0)) | {X}
        # pt-types: the same for absolute addresses ('A'), so a loop stepping one terminates
        if sum(1 for x in u if isinstance(x, tuple) and x[0] == 'A') > WIDEN:
            u = frozenset(x for x in u if not (isinstance(x, tuple) and x[0] == 'A')) | {X}
        if len(u) <= WIDEN and not any(isinstance(x, tuple) and ((x[0] in 'TG' and x[2] is None) or (x[0] == 'S' and x[1] is None)) for x in u):
            r = u
        else:
            # one pass (same result as collapsing group by group): a group collapses when it has more
            # than WIDEN members or already holds its unknown-offset atom
            def grp(x):
                if not (isinstance(x, tuple) and x[0] in 'TGS'): return None
                if x[0] == 'S': return ('S',)
                # eb lane: an atom inside a --layout sub-object groups with that sub-object
                if x[0] == 'T' and x[1] in LAYOUT and x[2] is not None: return ('T', subof(x[1], x[2]))
                return (x[0], x[1])
            groups = collections.Counter(); unk = set()
            for x in u:
                g = grp(x)
                if g is None: continue
                groups[g] += 1
                if (g[0] == 'S' and x == ('S', None)) or (g[0] != 'S' and x[2] is None): unk.add(g)
            coll = {g for g, n in groups.items() if n > WIDEN or g in unk}
            if coll:
                r = frozenset([x for x in u if grp(x) not in coll] + [(('S', None) if g[0] == 'S' else (g[0], g[1], None)) for g in coll])
            else: r = u
        if len(JCACHE) > JCAP: JCACHE.clear()
        JCACHE[key] = r
        return r
    def tracked(v): return {x for x in v if isinstance(x, tuple) and x[0] == 'T'}
    def isptr(x): return isinstance(x, tuple) and x[0] in 'TGS'
    def content_escape(v, why):
        # the pointed-to memory's tracked contents become reachable by code outside the model
        for x in v:
            if isinstance(x, tuple) and x[0] == 'T': esc_add(frozenset().union(*FM[x[1]].values()) if FM[x[1]] else frozenset(), why); dep(('FM', x[1]))
            elif isinstance(x, tuple) and x[0] == 'G': esc_add(frozenset().union(*GM[x[1]].values()) if GM[x[1]] else frozenset(), why); dep(('GM', x[1]))
    def ret_read(v, n):
        # pt-getie: outside code reads bytes [p, p + n) of each returned pointer p and may copy them into its own memory:
        # the contents of the words overlapping that range (and the object's smear) escape, p does not. An unknown offset,
        # a strided/sub-object view or a stack pointer falls back (whole contents, or the pointer itself escapes).
        why = 'ret-read-content'
        for x in v:
            if not isptr(x): continue
            if x[0] == 'T':
                b = base_of(x[1]); dep(('FM', b))
                if isinstance(x[2], int) and x[1] == b and b not in STRIDE and b not in LAYOUT:
                    c = frozenset().union(*[vv for o, vv in FM[b].items() if o is None or not isinstance(o, int) or x[2] - 3 <= o < x[2] + n]) if FM[b] else frozenset()
                # a sub-object view (or a strided/unknown-offset one): N bytes from it may run past the sub-object,
                # so the whole base's contents escape (review 82)
                else: dep(('FM', b)); c = frozenset().union(*FM[b].values()) if FM[b] else frozenset()
                esc_add(c | SMEAR[('T', b)], why)
            elif x[0] == 'G' and not fnatom(x):
                dep(('GM', x[1]))
                if isinstance(x[2], int): c = frozenset().union(*[vv for o, vv in GM[x[1]].items() if o is None or not isinstance(o, int) or x[2] - 3 <= o < x[2] + n]) if GM[x[1]] else frozenset()
                else: c = frozenset().union(*GM[x[1]].values()) if GM[x[1]] else frozenset()
                esc_add(c | SMEAR[('G', x[1])], why)
            else: esc_add(frozenset({x}), 'return-to-external')
    RET1 = collections.defaultdict(frozenset)
    def setRET(f, val, val1=None):
        # pt-getie --a1-live: no caller may read a1 after this function returns (stackuse A1): it carries no value
        if A.a1_live and val1 is not None and SU is not None and SU.A1 is not None:
            dep(('SU',))
            if not SU.A1.get(id(f), True): val1 = frozenset({X})
        val_dbg(('RET', f.name, None), val if val1 is None else join(val, val1))   # pt-maclist diagnostic
        if CHN is not None: CHN.ret(f, val if val1 is None else join(val, val1))   # pt-channels: returns to outside callers escape
        # pt-types --exact-ret: a1 is kept apart from a0 (RET1); without it a1 joins a0 as before
        if val1 is not None:
            if A.exact_ret:
                nv1 = join(RET1[id(f)], val1)
                if nv1 != RET1[id(f)]: RET1[id(f)] = nv1; bump(('RET', id(f)))
                if A.fnptr and id(f) in entry_ext and not ((f.name in ENTRY_VOID and f.name not in FNESC) or (f.name in RETNULL and f.name not in FNADDR)): esc_add(val1, 'return-to-external')
                if xcallable(f):
                    ni = join(RET_IND[0], val1)
                    if ni != RET_IND[0]: RET_IND[0] = ni; bump(('RIND',))
            else: val = join(val, val1)
        # pt-types --fnptr: what an external entry point returns reaches its outside caller
        # pt-getie --ret-uses read-bytes: the outside callers read only [p, p + N) of the returned p (claim voided, as for
        # null-test, once the function's address escapes). Only a0 is covered: a1 (above) escapes as before.
        if A.fnptr and id(f) in entry_ext and f.name in RETREAD and f.name not in FNADDR: ret_read(val, RETREAD[f.name])
        elif A.fnptr and id(f) in entry_ext and not ((f.name in ENTRY_VOID and f.name not in FNESC) or (f.name in RETNULL and f.name not in FNADDR)): esc_add(val, 'return-to-external')
        nv = join(RET[id(f)], val)
        if nv != RET[id(f)]:
            RET[id(f)] = nv; bump(('RET', id(f)))
            if xcallable(f):
                ni = join(RET_IND[0], val)
                if ni != RET_IND[0]: RET_IND[0] = ni; bump(('RIND',))
    def esc_add(v, why):
        if A.fnptr: g_escape(v, why)
        # an escaped object may be reached at any offset: ESC holds ('T', type, None) only
        if CHN is not None: CHN.note_escape(v, why)   # pt-channels: function atoms reaching outside code
        t = set()
        for x in tracked(v):
            b = base_of(x[1])
            if A.esc_keep_offsets and (b in LAYOUT or b in STRIDE): t.add(x)
            elif b in LAYOUT: t |= {('T', b + '.' + n, None) for o, n in LAYOUT[b]}
            else: t.add(('T', x[1], None))
        if t: ESCSITES[why].add(CURLOC[0])
        if t and DEBUG == 'esc' and len(ESCSITES[why]) == 1: print('ESC-FIRST', why, CURLOC[0], file=sys.stderr)
        if t and ROOTS_ONLY:
            # pt-channels diagnostic (PTSTO_ROOTS=1, not evidence): record the escape but keep ESC empty,
            # so nothing is fed back and ESCAPE lines list only root escapes
            ESCAPES[why].update(t); return
        new = t - ESC
        if new:
            if DEBUG in ('esc', 'esctype'):
                for x in sorted(new, key=str): print('ESC-TYPE', x[1], 'first escapes at', CURLOC[0], why, file=sys.stderr)
            ESC.update(new); bump(('ESC',))
        if t: ESCAPES[why].update(t)
        if t and DEBUG == 'escsites':
            for x in t: ESCTYPESITES[(base_of(x[1]), why)].add(CURLOC[0])
        # closure (eb lane): code outside the model that holds an escaped object can load its fields
        for y in new:
            t_ = y[1] if (y[2] is None or base_of(y[1]) not in LAYOUT) else subof(y[1], y[2])
            if CHN is not None and CHN.REGLOC:
                # ctx-fix "closed_words": the closure omits registered functions held in registered words (only there)
                b_ = base_of(t_); dep(('FM', b_))
                esc_add(frozenset().union(*[CHN.closed_filter(b_, k_, FM[b_].get(k_, frozenset())) for k_ in fm_keys(t_)]), 'field-of-escaped')
            else: esc_add(fm_union(t_), 'field-of-escaped')
    def g_escape(v, why):
        # pt-types --fnptr: an escaped function address makes that function an external entry point (its
        # parameters become X | ESC); an escaped global's contents (stored and initial) escape with it
        for x in v:
            if not (isinstance(x, tuple) and x[0] == 'G'): continue
            if fnatom(x):
                g = FNKEY[(x[1], x[2])]
                if g.name not in FNADDR:
                    # pt-stack --ret-uses: an escaped address voids a null-test claim (outside code may call it anywhere)
                    FNADDR.add(g.name)
                    if g.name in RETNULL or g.name in RETREAD: DIRTY.add(id(g)); changed[0] = True
                if id(g) not in entry_ext:
                    entry_ext.add(id(g)); FNESC.add(g.name); DIRTY.add(id(g)); changed[0] = True
                    # it now reads PARAM_IND and returns into RET_IND (xcallable)
                    ni = join(join(RET_IND[0], RET[id(g)]), RET1[id(g)])
                    if ni != RET_IND[0]: RET_IND[0] = ni; bump(('RIND',))
                    if DEBUG in ('esc', 'esctype', 'fnesc'): print('FN-ESC', g.name, 'at', CURLOC[0], why, file=sys.stderr)
            elif x[1] not in GESC:
                GESC.add(x[1]); bump(('GESC',))
                if DEBUG in ('esc', 'esctype', 'fnesc'): print('G-ESC', x[1], 'at', CURLOC[0], why, file=sys.stderr)
                esc_add(frozenset().union(*GM[x[1]].values()) if GM[x[1]] else frozenset(), 'global-content-escaped')
                esc_add(SMEAR[('G', x[1])], 'global-content-escaped')
    # pt-types --asub-sites: A-SUB (an unknown-offset or offset pointer into a --layout sub-object stays in that
    # sub-object) only at listed sites (FN+0xADDR per line, or 'all'); elsewhere such a pointer is "anywhere in
    # the object". Every site where A-SUB was needed is printed (ASUB lines) so each can get its own proof.
    ASUB_ALL = A.asub_sites == 'all'
    ASUB_OK = set() if (A.asub_sites is None or ASUB_ALL) else {l.split()[0] for l in open(A.asub_sites) if l.strip() and not l.startswith('#')}
    ASUBSITES = collections.defaultdict(set)
    def asub_ok(sub):
        if A.asub_sites is None: return True
        site = '%s+%s' % CURLOC[0] if CURLOC[0] else '?'
        ok = ASUB_ALL or site in ASUB_OK
        ASUBSITES[site].add((sub, ok))
        return ok
    def unk(x):
        if x[0] == 'T' and x[1] in LAYOUT:
            if x[2] is None: return ('T', x[1], None)
            sub = subof(x[1], x[2])
            return ('T', sub, None) if asub_ok(sub) else ('T', x[1], None)
        if x[0] == 'T' and x[1] in SUBRANGE and A.asub_sites is not None and x[2] is None:
            return x if asub_ok(x[1]) else ('T', SUBRANGE[x[1]][0], None)
        if DEBUG and DEBUG.startswith('gunk:') and x[0] == 'G' and x[2] is not None and DEBUG[5:] in str(x[1]):
            k_ = (CURLOC[0], x)
            if k_ not in GUNKSEEN: GUNKSEEN.add(k_); print('GUNK-SITE', x, CURLOC[0], file=sys.stderr)   # pt-stack diagnostic
        return (x[0], x[1], None)
    # ---- pt-index (--index): scalar ranges and element offsets
    # ('R', lo, hi, step) is an unsigned 32-bit scalar. Bounded (hi an int): lo <= v <= hi, v = lo (mod step), no
    # wrap. Congruence (hi None): v = lo (mod step) for a power of two step > 1, lo < step. R is X with numeric
    # facts: every path that does not know R treats it as it treats X (a value the model does not track), so R
    # never stands for a tracked object and dropping it for X is always sound.
    # A global atom's offset may be ('E', lo, hi, step): one of lo, lo+step, ..., hi (element offsets of a table).
    M32 = 1 << 32
    RSNAP = (15, 255, 4095, 65535, M32 - 1)
    EMAX = 512   # an element set with more offsets than this is the unknown offset (work bound, not precision)
    def isE(o): return isinstance(o, tuple)
    def oadd(o, d):
        if o is None or d is None: return None
        return ('E', o[1] + d, o[2] + d, o[3]) if isE(o) else o + d
    def eoffs(o): return range(o[1], o[2] + 1, o[3]) if isE(o) else (o,)
    def ioff(o): return o if isinstance(o, int) else None   # an exact offset, or None for unknown/element sets
    def mkE(lo, hi, step): return lo if lo == hi else ('E', lo, hi, step)
    def isR(x): return isinstance(x, tuple) and x[0] == 'R'
    def mkR(lo, hi, step):
        if hi is None:
            step = (step & -step) if step > 0 else 1    # congruence needs a power of two (it survives the 2**32 wrap)
            if step <= 1 or step >= M32: return X
            return ('R', lo % step, None, step)
        if lo < 0 or hi >= M32 or lo > hi: return X
        if lo == hi: return ('R', lo, lo, 1)
        step = max(step, 1)
        return ('R', lo, lo + (hi - lo) // step * step, step)
    def sc(x):
        # the R view of a scalar atom (a constant, or the allocation NULL); None for X and pointers
        if isR(x): return x
        if isinstance(x, tuple) and x[0] == 'C': c = x[1] % M32; return ('R', c, c, 1)
        if x == NUL: return ('R', 0, 0, 1)
        return None
    def rstep(r): return r[3] if (r[2] is None or r[1] != r[2]) else 0   # 0: an exact value
    def radd(r, d):
        lo, hi, st = r[1], r[2], r[3]
        if hi is None: return mkR(lo + d, None, st)
        if 0 <= lo + d and hi + d < M32: return mkR(lo + d, hi + d, st)
        if lo == hi: c = (lo + d) % M32; return ('R', c, c, 1)
        return mkR(lo + d, None, st)
    def rhull(old, rs):
        # join of R atoms (old: those of the left operand). A bound that grows snaps (RSNAP) so loops terminate.
        if any(r[2] is None for r in rs):
            g = 0
            for r in rs: g = math.gcd(g, rstep(r)); g = math.gcd(g, abs(r[1] - rs[0][1]))
            return mkR(rs[0][1], None, g) if g else rs[0]
        lo = min(r[1] for r in rs); hi = max(r[2] for r in rs)
        if old:
            ohi = max(r[2] for r in old); olo = min(r[1] for r in old)
            if hi > ohi: hi = next(t for t in RSNAP if t >= hi)
            if lo < olo: lo = 0
        g = 0
        for r in rs: g = math.gcd(g, rstep(r)); g = math.gcd(g, r[1] - lo)
        return mkR(lo, hi, g or 1)
    TIDXSITES = collections.defaultdict(set)
    # ruling 2026-12-21 (A-TIDX): not a bare premise. Default: applied nowhere; 'all' is a DIAGNOSTIC mode; a file
    # lists the sites whose own proof makes the index stay in the table
    TIDX_ALL = A.tidx_sites == 'all'
    TIDX_OK = set() if (TIDX_ALL or A.tidx_sites in (None, 'none')) else {l.split()[0] for l in open(A.tidx_sites) if l.strip() and not l.startswith('#')}
    def index_g(x, rs):
        # a global atom plus a ranged index: the element offsets it can reach. Inside the object (its section),
        # as for the unknown-offset atom. A range that starts in element 0 of a --gtable table (index >= 0 counted
        # from the table's start) and that the guards do not bound inside the object stays in the table only
        # under A-TIDX, per site (TIDX lines: bounded = the guards prove it, applied/refused = A-TIDX)
        sec, k = x[1], x[2]; S = GSIZE[sec]; out = set()
        site = '%s+%s' % CURLOC[0] if CURLOC[0] else '?'
        for r in rs:
            lo, hi, st = r[1], r[2], max(r[3], 1)
            lo_, hi_ = k + lo, (None if hi is None else k + hi)
            if lo_ == hi_: out.add(('G', sec, lo_)); continue
            tbl = [t for t in TABLES.get(sec, ()) if t[0] <= lo_ < t[0] + t[1] and st % t[1] == 0]
            if hi_ is not None and 0 <= lo_ and hi_ < S:
                for t in tbl:
                    if hi_ <= t[0] + (t[2] - 1) * t[1] + (lo_ - t[0]): TIDXSITES[site].add(('%s+%d' % (sec, t[0]), 'bounded'))
                if (hi_ - lo_) // st + 1 > EMAX: out.add(unk(x)); continue
                out.add(('G', sec, mkE(lo_, hi_, st))); continue
            if tbl:
                t = tbl[0]; ok = TIDX_ALL or site in TIDX_OK
                TIDXSITES[site].add(('%s+%d' % (sec, t[0]), 'applied' if ok else 'refused'))
                if ok:
                    thi = t[0] + (t[2] - 1) * t[1] + (lo_ - t[0])
                    if hi_ is not None: thi = min(thi, hi_)
                    out.add(('G', sec, mkE(lo_, lo_ + (thi - lo_) // st * st, st))); continue
            if hi_ is None:
                first = lo_ % st   # congruence: every offset of the object with this residue
                if first >= S or (S - 1 - first) // st + 1 > EMAX: out.add(unk(x)); continue
                out.add(('G', sec, mkE(first, first + (S - 1 - first) // st * st, st))); continue
            if lo_ < 0 or lo_ >= S: out.add(unk(x)); continue
            hi2 = min(hi_, S - 1)
            if (hi2 - lo_) // st + 1 > EMAX: out.add(unk(x)); continue
            out.add(('G', sec, mkE(lo_, lo_ + (hi2 - lo_) // st * st, st)))
        return out
    def pure(sv): return bool(sv) and all(sc(y) is not None for y in sv)
    def scal(sv): return bool(sv) and all(sc(y) is not None or y == X for y in sv)   # scalars or X, no pointer atom
    def nobl(v0): return lambda r: frozenset(x for x in v0(r) if not (isinstance(x, tuple) and x[0] == 'BL'))   # pt-stack: byte tags
    CADD, CADDOOB = [0, 0], set()   # pt-getie --const-add: exact shifts kept / fallbacks, and the fallback sites
    def idx_op(mn, o, v):
        """pt-index: transfer of andi/slli/srli/mul/add on ranges. None: the instruction keeps the old transfer."""
        v = nobl(v)
        # an operand with no value yet (bottom: not reached, e.g. a parameter before its callers ran) gives bottom;
        # the function reruns when it changes. (The old transfer turns bottom into X, which then sticks.)
        if any(not v(r) for r in o[1:] if re.fullmatch(r'[a-z][a-z0-9]*', r) and r != 'zero'): return frozenset()
        if mn == 'andi' and len(o) == 3 and re.fullmatch(r'0x[0-9a-f]+|\d+', o[2]) and int(o[2], 0) < 0x1000:
            # the result is at most the mask (< 0x1000: no object address, A-NULL), whatever the operand was
            imm = int(o[2], 0); hi = 0
            for y in v(o[1]):
                r = sc(y); hi = max(hi, min(imm, r[2]) if (r is not None and r[2] is not None) else imm)
            return frozenset({mkR(0, hi, 1)})
        if mn in ('slli', 'srli') and len(o) == 3 and re.fullmatch(r'0x[0-9a-f]+|\d+', o[2]):
            sh_ = int(o[2], 0); val = v(o[1])
            if not scal(val) or sh_ == 0: return None
            out = set()
            for y in val:
                r = sc(y)
                if mn == 'srli':
                    out.add(mkR(r[1] >> sh_, r[2] >> sh_, 1) if (r is not None and r[2] is not None) else mkR(0, (M32 - 1) >> sh_, 1))
                elif r is None: out.add(mkR(0, None, 1 << sh_))
                elif r[2] is not None and (r[2] << sh_) < M32: out.add(mkR(r[1] << sh_, r[2] << sh_, max(rstep(r), 1) << sh_))
                elif r[1] == r[2]: c = (r[1] << sh_) % M32; out.add(('R', c, c, 1))
                else: out.add(mkR(r[1] << sh_, None, r[3] << sh_))
            return frozenset(out)
        if mn == 'mul' and len(o) == 3:
            l1, l2 = v(o[1]), v(o[2])
            for cs, other in ((l1, l2), (l2, l1)):
                ns_ = {sc(y)[1] for y in cs if sc(y) is not None and sc(y)[1] == sc(y)[2]}
                if not (pure(cs) and len(ns_) == 1 and all(rstep(sc(y)) == 0 for y in cs)) or not scal(other): continue
                n_ = next(iter(ns_))
                if n_ == 0: return frozenset({('R', 0, 0, 1)})
                out = set()
                for y in other:
                    r = sc(y)
                    if r is None: out.add(mkR(0, None, n_))
                    elif r[2] is not None and r[2] * n_ < M32: out.add(mkR(r[1] * n_, r[2] * n_, max(rstep(r), 1) * n_))
                    else: out.add(mkR(r[1] * n_, None, (r[3] if r[2] is None else max(rstep(r), 1)) * n_))
                return frozenset(out)
            return None
        if mn == 'add' and len(o) == 3:
            l1, l2 = v(o[1]), v(o[2])
            if pure(l1) and pure(l2):
                if not any(isR(y) for y in l1 | l2): return None
                out = set()
                for y1 in l1:
                    for y2 in l2:
                        r1, r2 = sc(y1), sc(y2)
                        if r1[2] is not None and r2[2] is not None and r1[2] + r2[2] < M32:
                            out.add(mkR(r1[1] + r2[1], r1[2] + r2[2], math.gcd(rstep(r1), rstep(r2)) or 1))
                        else: out.add(mkR(r1[1] + r2[1], None, math.gcd(rstep(r1), rstep(r2))))
                return frozenset(out)
            if A.const_add:
                # pt-getie --const-add: a pointer set plus an exact constant (an absolute lui value, a constant or a
                # one-value range) is each pointer moved by that constant, as addi does (shift); no X is added
                for ps, cs in ((l1, l2), (l2, l1)):
                    if not (ps and all(isptr(y) for y in ps)): continue
                    ds = set()
                    for y in cs:
                        r = sc(y) if y != NUL else None
                        if isinstance(y, tuple) and y[0] == 'A': ds.add(y[1])
                        elif r is not None and r[1] == r[2]: ds.add(r[1])
                        else: ds = None; break
                    if not ds: continue
                    out = set()
                    for d in ds:
                        d = d - (1 << 32) if d >= (1 << 31) else d
                        for y in ps:
                            # review 83: the shifted offset is exact, so check it: it must stay in [0, size] of a global
                            # section (GSIZE) or of a fixed-size allocation (TSIZE); anything else (a stack, strided or
                            # sub-object view, an unknown size, an unknown offset) falls back to the old transfer
                            for z in shift(frozenset({y}), d):
                                ok_ = isinstance(z, tuple) and len(z) == 3 and isinstance(z[2], int) and (
                                    (z[0] == 'G' and z[1] in GSIZE and 0 <= z[2] <= GSIZE[z[1]]) or
                                    (z[0] == 'T' and z[1] not in STRIDE and z[1] not in SUBRANGE and TSIZE.get(z[1]) is not None and 0 <= z[2] <= TSIZE[z[1]]))
                                if ok_: out.add(z); CADD[0] += 1
                                else: out |= unknown_off(frozenset({y})) | {X}; CADD[1] += 1; CADDOOB.add('%s+%s' % CURLOC[0] if CURLOC[0] else '?')
                    return frozenset(out)
            for ps, ix in ((l1, l2), (l2, l1)):
                if not (pure(ix) and any(isptr(y) for y in ps)): continue
                rs = [sc(y) for y in ix]; out = set()
                for y in ps:
                    if isinstance(y, tuple) and y[0] == 'G' and isinstance(y[2], int) and y[1] in GSIZE: out |= index_g(y, rs)
                    elif isptr(y): out |= unknown_off(frozenset({y}))
                    elif A.null_index and sc(y) is not None and sc(y)[2] is not None and all(r is not None and r[2] is not None for r in rs) \
                            and sc(y)[2] + max(r[2] for r in rs) < 0x1000:
                        # pt-getie --null-index: a scalar (NULL, or a constant/range) of the base set plus a bounded index
                        # is the exact sum; below 0x1000 it stays an R, a no-access address (isnull, A-NULL), not X
                        y_ = sc(y)
                        for r in rs: out.add(mkR(y_[1] + r[1], y_[2] + r[2], math.gcd(rstep(y_), rstep(r)) or 1))
                    else: out.add(X)
                return frozenset(out)
        return None
    def rbound(val, lo_, hi_):
        """pt-index: val on an edge where it is >= lo_ and <= hi_ (unsigned; None: no bound). Pointer atoms can not
        lie below 0x1000 (A-NULL), so an upper bound below it drops them."""
        out = set()
        for y in val:
            r = sc(y)
            if r is not None:
                rl, rh, st = r[1], r[2], max(r[3], 1)
                if rh is None:
                    if hi_ is None: out.add(y); continue
                    base = lo_ or 0; first = base + ((rl - base) % st)
                    if first <= hi_: out.add(mkR(first, first + (hi_ - first) // st * st, st))
                    continue
                nl = rl if lo_ is None or lo_ <= rl else rl + -(-(lo_ - rl) // st) * st
                nh = rh if hi_ is None or hi_ >= rh else rl + (hi_ - rl) // st * st if hi_ >= rl else -1
                if nl > nh: continue   # infeasible on this edge
                out.add(y if (nl, nh) == (rl, rh) else mkR(nl, nh, st))
            elif y == X:
                out.add(mkR(lo_ or 0, hi_, 1) if hi_ is not None else X)
            elif isptr(y) and hi_ is not None and hi_ < 0x1000: continue
            else: out.add(y)
        return frozenset(out) if out else val
    CBRN = {'beq': 'eq', 'bne': 'ne', 'blt': 'lt', 'bge': 'ge', 'bltu': 'ltu', 'bgeu': 'geu'}
    CBRNEG = {'ltu': 'geu', 'geu': 'ltu', 'lt': 'ge', 'ge': 'lt', 'eq': 'ne', 'ne': 'eq'}
    def cbr_norm(mn, o):
        if mn in ('beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz'):
            r = o[0]
            return {'beqz': ('eq', r, 'zero'), 'bnez': ('ne', r, 'zero'), 'blez': ('ge', 'zero', r), 'bgez': ('ge', r, 'zero'),
                    'bltz': ('lt', r, 'zero'), 'bgtz': ('lt', 'zero', r)}[mn]
        if mn in CBRN: return (CBRN[mn], o[0], o[1])
        sw_ = {'bgt': 'lt', 'ble': 'ge', 'bgtu': 'ltu', 'bleu': 'geu'}
        return (sw_[mn], o[1], o[0]) if mn in sw_ else None
    # pt-ppbases --count-loops: `for (r = c; r != K; r++)` compiled as a do-while whose back edge is `bne r, K, H`.
    # The loop [H, B] (B: the bne) qualifies when (1) r is a callee-saved register (calls keep it), (2) the only
    # instruction in [H, B] that writes r is one `addi r, r, 1`, (3) no other backward branch or jump in [H, B] (no
    # inner cycle, so each iteration adds at most 1), (4) every branch or jump into (H, B] comes from inside
    # [H, B] (one entry, H), and (5) no indirect jump in [H, B]. Then if r is in [0, K-1] on every edge into H from
    # outside the loop, r stays in [0, K-1] at H: each iteration reaches the bne with r <= K and leaves when r == K.
    CLOOP = {}; CLOOPHIT = set(); CLAMPH = {}
    CALLEE = {'s0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11'}
    def count_loop(f, H, B, r):
        key = (id(f), H, B, r)
        if key in CLOOP: return CLOOP[key]
        ok = r in CALLEE and H <= B
        incs = 0
        for a_, ins in (sorted(f.ins.items()) if ok else ()):
            mn_, o_ = ins['mn'], ins['ops']
            inside = H <= a_ <= B
            # branch and jump targets inside the function (a jal with a link register is a call)
            jmp = mn_ in CBR or (mn_ in ('j', 'jal') and (mn_ == 'j' or (o_ and o_[0] == 'zero')))
            tg = int(o_[-1], 16) if jmp and o_ and re.fullmatch(r'[0-9a-f]+', o_[-1]) else None
            if tg is not None and H < tg <= B and not inside: ok = False; break      # (4)
            if not inside: continue
            if mn_ == 'jr' and o_ != ['ra']: ok = False; break                         # (5)
            if tg is not None and tg <= a_ and a_ != B: ok = False; break              # (3)
            if mn_ not in STORES and mn_ not in CBR and mn_ not in ('j', 'jal', 'jalr', 'jr', 'ret') and o_ and o_[0] == r:
                if mn_ == 'addi' and o_[1:] == [r, '1']: incs += 1
                else: ok = False; break                                                  # (2)
        ok = ok and incs == 1
        CLOOP[key] = ok
        return ok
    def cbr_refine(rel, v):
        v = nobl(v)
        """pt-index: registers narrowed on an edge where `r1 op r2` holds (one side a constant)."""
        op, r1, r2 = rel; out = {}
        def const(r):
            cs = {sc(y) for y in v(r)}
            if len(cs) == 1 and None not in cs:
                c = next(iter(cs))
                if c[1] == c[2]: return c[1]
            return None
        for reg, oth, flip in ((r1, r2, False), (r2, r1, True)):
            if reg == 'zero': continue
            c = const(oth)
            if c is None or const(reg) is not None: continue
            o_ = op
            if flip: o_ = {'ltu': 'gtu', 'geu': 'leu', 'lt': 'gt', 'ge': 'le', 'eq': 'eq', 'ne': 'ne'}[op]
            val = v(reg)
            if o_ in ('lt', 'ge', 'gt', 'le'):
                # signed: only for values known non-negative, against a non-negative constant
                if not (pure(val) and all(sc(y)[2] is not None and sc(y)[2] < (1 << 31) for y in val) and 0 <= c < (1 << 31)): continue
                o_ += 'u'
            if o_ == 'ltu': nv = rbound(val, None, c - 1) if c > 0 else None
            elif o_ == 'leu': nv = rbound(val, None, c)
            elif o_ == 'geu': nv = rbound(val, c, None) if any(isR(y) for y in val) else None
            elif o_ == 'gtu': nv = rbound(val, c + 1, None) if any(isR(y) for y in val) and c + 1 < M32 else None
            elif o_ == 'eq': nv = rbound(val, c, c) if any(isR(y) for y in val) and pure(val) else None
            else:
                # ne: an R whose end is the constant loses that end
                nv = None
                if any(isR(y) for y in val):
                    nv = set()
                    for y in val:
                        r = sc(y) if isR(y) else None
                        if r is not None and r[2] is not None and r[1] != r[2] and c in (r[1], r[2]):
                            y = mkR(r[1] + (r[3] if c == r[1] else 0), r[2] - (r[3] if c == r[2] else 0), r[3])
                        elif r is not None and r[1] == r[2] == c: continue
                        nv.add(y)
                    nv = frozenset(nv) or None
            if nv is not None and nv != val: out[reg] = nv
        return out
    def shift(v, d):
        out = set()
        for x in v:
            if A.index and (isR(x) or (d and (x == NUL or (isinstance(x, tuple) and x[0] == 'C')))):
                # pt-index: a constant (or the allocation NULL) moved by d is the exact value, an R; one below 0x1000
                # is still a no-access address (isnull, A-NULL)
                out.add(radd(sc(x), d) if d is not None else X); continue
            if isinstance(x, tuple) and x[0] == 'T' and x[2] is not None and d is not None and x[1] in STRIDE: out.add(('T', x[1], (x[2] + d) % STRIDE[x[1]]))
            elif isinstance(x, tuple) and x[0] == 'T' and x[2] is None and x[1] in SUBRANGE and A.asub_sites is not None and d != 0:
                out.add(unk(x))   # pt-types: "somewhere in SUB" moved by a known amount stays in SUB only under A-SUB
            elif isinstance(x, tuple) and x[0] in 'TG': out.add(x if x[2] is None else (unk(x) if d is None else (x[0], x[1], oadd(x[2], d))))
            elif isinstance(x, tuple) and x[0] == 'S': out.add(('S', None if x[1] is None or d is None else x[1] + d))
            elif isinstance(x, tuple) and x[0] == 'A':
                out.add(('A', (x[1] + d) & 0xffffffff) if d is not None else X)
            elif isinstance(x, tuple) and x[0] == 'C':
                # NULL plus a small offset stays in the no-access page (A-NULL); any other constant
                # after arithmetic is a plain scalar
                out.add(('C', 0) if x[1] == 0 and d is not None and 0 <= d < 0x1000 else X)
            else: out.add(x)
        return frozenset(out)
    # eb lane: NULL. A constant address below 0x1000 lies in PMP entry 0's no-access region
    # (cpu_region_protect.c): a store there writes nothing and a load reads nothing (assumption A-NULL).
    def isnull(x): return isinstance(x, tuple) and ((x[0] == 'C' and 0 <= x[1] < 0x1000) or (x[0] == 'R' and x[2] is not None and x[2] < 0x1000))
    # SMEAR[(kind, obj)]: atoms stored at an unknown offset of the object, or block-copied into it.
    # Every load from the object sees them (a later known-offset load may read the smeared word).
    SMEAR = collections.defaultdict(frozenset)
    def smear(kind, obj, v):
        if kind == 'G' and SCALOBJ and obj in SCALOBJ and scal_range(obj, 0, GSIZE.get(obj, 1 << 30)): v = frozenset({X})   # pt-stack
        old = SMEAR[(kind, obj)]; new = join(old, frozenset(v))
        if new != old: val_dbg(('SM', obj, None), v)   # pt-maclist diagnostic
        if DEBUG and DEBUG.startswith('smear:') and DEBUG[6:] in str(obj) and not frozenset(v) <= old:
            print('SMEAR-SITE', obj, CURLOC[0], sorted(map(str, frozenset(v) - old))[:8], file=sys.stderr)   # pt-stack diagnostic
        if new != old:
            SMEAR[(kind, obj)] = new; bump(('FM', obj) if kind == 'T' else ('GM', obj))
            # pt-arity: as setFM, what is smeared into an escaped object escapes with it
            if kind == 'T' and any(y[0] == 'T' and base_of(y[1]) == obj for y in ESC): esc_add(frozenset(v), 'field-of-escaped')
    def absmap(base, off):
        # pt-types --fnptr: ('A', v) + off inside ROM-visible DRAM names the global load_rom would have named
        if not any(isinstance(x, tuple) and x[0] == 'A' for x in base): return base
        out = set()
        for x in base:
            if isinstance(x, tuple) and x[0] == 'A' and ROMDNAME[0] and 0x3fc80000 <= (x[1] + off) & 0xffffffff < 0x3fce0000:
                nm, k = ROMDNAME[0]((x[1] + off) & 0xffffffff); out.add(gatom('ROM', nm, k - off))
            elif isinstance(x, tuple) and x[0] == 'A' and A.rom_init and (x[1] + off) & 0xffffffff in ROMRO_BY_ADDR:
                out.add(gatom('ROM', ROMRO_BY_ADDR[(x[1] + off) & 0xffffffff], -off))   # pt-ppbases --rom-init
            else: out.add(x)
        return frozenset(out)
    def unknown_off(v): return frozenset((unk(x) if isinstance(x, tuple) and x[0] in 'TG' else (('S', None) if isinstance(x, tuple) and x[0] == 'S' else X)) for x in v)
    def fm_keys(t):
        if t in SUBRANGE:
            b, lo, hi = SUBRANGE[t]; return [k for k in FM[b] if k is not None and lo <= k < hi] or [lo]
        return list(FM[t].keys()) or [0]
    def fm_union(t):
        b = base_of(t); dep(('FM', b))
        return frozenset().union(*[FM[b].get(k, frozenset()) for k in fm_keys(t)])
    def gleak_dbg(where, v):
        # PTSTO_DEBUG=gleak:SUBSTR:OFF prints the sites that store the address SUBSTR+OFF of a global somewhere else
        if DEBUG and DEBUG.startswith('gleak:'):
            sub_, off_ = DEBUG[6:].rsplit(':', 1)
            for y in v:
                if isinstance(y, tuple) and y[0] == 'G' and sub_ in str(y[1]) and str(y[2]) == off_:
                    k_ = (CURLOC[0], where)
                    if k_ not in GUNKSEEN: GUNKSEEN.add(k_); print('GLEAK-SITE', where, CURLOC[0], file=sys.stderr)
    def val_dbg(where, v):
        # pt-maclist diagnostic: PTSTO_DEBUG=val:SUBSTR prints each memory word that first receives a tracked atom whose
        # type contains SUBSTR (where an allocation's pointer is stored)
        if DEBUG and DEBUG.startswith('val:'):
            for y in v:
                if isinstance(y, tuple) and y[0] == 'T' and DEBUG[4:] in str(y[1]):
                    k_ = (CURLOC[0], where[:2])
                    if k_ not in GUNKSEEN: GUNKSEEN.add(k_); print('VAL-SITE', where, CURLOC[0], y, file=sys.stderr)
    def setFM(t, off, v):
        fresh = CHN.reg_store(v, (base_of(t), off)) if CHN is not None and CHN.REGW else None   # n80-proofs2: registration-table census writers (ctx-fix: and their words)
        old = FM[t][off]; new = join(old, v)
        if new != old:
            val_dbg(('FM', t, off), v)   # pt-maclist diagnostic
            gleak_dbg(('FM', t, off), v)   # pt-stack diagnostic
            if DEBUG and DEBUG.startswith('fm:') and DEBUG[3:] in str(t):   # pt-maclist diagnostic: exact-offset growth of a heap type
                print('FM-SITE', t, off, CURLOC[0], sorted(map(str, frozenset(v) - old))[:8], file=sys.stderr)
            FM[t][off] = new; bump(('FM', t))
            if any(y[0] == 'T' and base_of(y[1]) == t or y[1] == t for y in ESC):
                # ctx-fix "closed_words": a registered function stored into a registered word stays out of the escape
                esc_add(CHN.closed_filter(base_of(t), off, v) if CHN is not None and CHN.REGLOC else v, 'field-of-escaped')
        elif fresh and any(y[0] == 'T' and base_of(y[1]) == t or y[1] == t for y in ESC):
            # ctx-fix: a non-writer store of functions the word already held (perhaps filtered before) escapes them now
            esc_add(fresh, 'field-of-escaped')
    def setGM(s, off, v):
        gleak_dbg(('GM', s, off), v)   # pt-stack diagnostic
        val_dbg(('GM', s, off), v)   # pt-maclist diagnostic
        if CHN is not None: CHN.gstore(s, v)   # pt-channels: stores to globals outside code reads
        if CHN is not None and CHN.REGW: CHN.reg_store(v)   # n80-proofs2: registration-table census writers
        if CHN is not None and CHN.CLOSEDSECS: CHN.closed_alias(s, v)   # ctx-fix: "closed" tables report aliasing stores
        if (s, off) in CBHOLD and (s, off) not in CBBAD:
            # pt-stack --cb-tables: a store into a holder word voids the table unless it stores only NULL (the holder then
            # still holds NULL or the outside table) or comes from a function the table permits
            fn_ = CURLOC[0][0] if CURLOC[0] else '?'
            if fn_ not in CBHOLD[(s, off)][1] and not (v and v <= {('C', 0), NUL}):
                CBBAD[(s, off)] = '%s+%s' % CURLOC[0] if CURLOC[0] else '?'; bump(('GM', s))
                print('# cb-tables: %s written by %s: table not applied' % (CBHOLD[(s, off)][0], CBBAD[(s, off)]), file=sys.stderr)
        if SCALOBJ and s in SCALOBJ and scal_range(s, off if isinstance(off, int) else 0, (off + 4) if isinstance(off, int) else 1 << 30):
            # pt-stack --scalar-objects: the census shows no pointer is stored here; a pointer value can only arrive through
            # an aliased base (counted in SCALUNK), so the word keeps a scalar and nothing escapes through it
            v = frozenset({X})
        old = GM[s][off]; new = join(old, v)
        if new != old:
            GM[s][off] = new; bump(('GM', s))
            if s in GESC: esc_add(v, 'global-content-escaped')
    def loadfield(base, off, width):
        out = set()
        for x in base:
            if CHN is not None and isinstance(x, tuple) and x[0] in ('Q', 'QB'): out |= CHN.load(x, off, width); continue   # pt-channels
            if CHN is not None and isinstance(x, tuple) and x[0] == 'G' and CHN.outside(x[1]): dep(('ESC',)); out.add(X); out |= ESC   # pt-channels: outside writers
            if isinstance(x, tuple) and x[0] == 'T': dep(('FM', base_of(x[1]))); dep(('ESC',))
            elif isinstance(x, tuple) and x[0] == 'G': dep(('GM', x[1]))
            elif isnull(x): continue   # A-NULL: no value (pt-index: also an R below 0x1000)
            else: dep(('ESC',))
            if isinstance(x, tuple) and x[0] == 'T':
                if width != 4: out.add(X); continue
                if x[2] is None: out |= fm_union(x[1]); out.add(X); out |= EV()
                else:
                    k = x[2] + off
                    if x[1] in STRIDE: k %= STRIDE[x[1]]
                    out |= FM[x[1]].get(k, frozenset()) or (C0S if zdefault('T', x[1]) else {X})
                    # eb lane: a field of an object that escaped may also hold what outside code stored
                    if any(y[1] == x[1] or base_of(y[1]) == x[1] for y in ESC): out.add(X); out |= EV()
                out |= SMEAR[('T', base_of(x[1]))]
            elif isinstance(x, tuple) and x[0] == 'G' and ((x[1], x[2]) == OSIKEY[0] or (x[1] == '@abs' and OSI_ABS is not None and isinstance(x[2], int) and x[2] + off == OSI_ABS)) and width == 4:
                out.add(('O',))
            elif x == ('O',) and width == 4:
                out.add(('F', off))
            elif isinstance(x, tuple) and x[0] == 'G' and COAKEY[0] is not None and ((x[1], x[2]) == COAKEY[0] or (x[1] == '@abs' and COA_ABS is not None and isinstance(x[2], int) and x[2] + off == COA_ABS)) and width == 4:
                out.add(('OC',))   # pt-stack --coa-arity: the coexistence adapter table
            elif x == ('OC',) and width == 4:
                out.add(('F', COA_BASE + off))
            elif x == NUL:
                # pt-types --zero-init: a load through the allocation's NULL faults and reads nothing (A-NULL)
                if not A.zero_init: out.add(X)
            elif isinstance(x, tuple) and x[0] == 'G':
                if width != 4: out.add(X); continue
                if x[2] is None: out |= set().union(*GM[x[1]].values()) if GM[x[1]] else set(); out.add(X)
                elif isE(x[2]):
                    # pt-index: an element set reads each element's word
                    for o_ in eoffs(x[2]): out |= GM[x[1]].get(o_ + off, frozenset()) or (C0S if (zdefault('G', x[1]) or (CHN is not None and CHN.zero_word(x[1], o_ + off)) or romzero(x[1], o_ + off) or datazero(x[1], o_ + off)) else {X})
                elif scal_range(x[1], x[2] + off, x[2] + off + 4):
                    out.add(X); continue   # pt-stack --scalar-objects: the census shows only scalars are stored there
                elif (x[1], x[2] + off) in CBHOLD and (x[1], x[2] + off) not in CBBAD:
                    # pt-stack --cb-tables: the holder holds NULL or the outside table (its permitted writers store only those;
                    # stores at unknown offsets still arrive through SMEAR, and an escaped holder object adds X | ESC below)
                    dep(('GM', x[1])); out |= C0S | ({('G', CBHOLD[(x[1], x[2] + off)][2], 0)} if CBHOLD[(x[1], x[2] + off)][2] else set())
                    if CBHOLD[(x[1], x[2] + off)][3]:
                        # pt-stack: the table's census (smear_census) covers unknown-offset writes into the holder's object:
                        # its smear is not read here (an escaped holder object still adds X | ESC)
                        if A.fnptr and x[1] in GESC: dep(('GESC',)); out.add(X); out |= EV()
                        continue
                else: out |= GM[x[1]].get(x[2] + off, frozenset()) or (C0S if (zdefault('G', x[1]) or (CHN is not None and CHN.zero_word(x[1], x[2] + off)) or romzero(x[1], x[2] + off) or datazero(x[1], x[2] + off)) else {X})
                out |= SMEAR[('G', x[1])]
                # pt-types --fnptr: outside code holding an escaped global may also have stored into it
                if A.fnptr and x[1] in GESC: dep(('GESC',)); out.add(X); out |= EV()
            else:
                out.add(X); out |= EV()
        return frozenset(out)
    seen_writes = set(); GWRITES = []
    # pt-types --merge-writes: one record per write site (value atoms joined), stringified once at the end
    MERGED = {}
    # pt-types --zero-init: a never-stored word of a zeroed heap object (born only at _wifi_zalloc,
    # _zalloc_internal, _calloc_internal or _wifi_calloc) or of a .bss/.sbss global reads 0, not X; an object
    # that a block write of unknown bytes may have reached (EXTW, CHARW, COPY, memset with a non-zero or
    # unknown value) falls back to X (ZBLOCK)
    ZBORN, ZNONZERO, ZBLOCK = set(), set(), set(); C0S = frozenset({('C', 0)}); ZERO_VAL = [False]
    def zdefault(kind, obj):
        if not A.zero_init: return False
        if kind == 'T':
            dep(('FM', obj)); return obj in ZBORN and obj not in ZNONZERO and ('T', obj) not in ZBLOCK
        dep(('GM', obj)); return (':.bss' in obj or ':.sbss' in obj) and ('G', obj) not in ZBLOCK
    DZ = [None]
    def datazero(key, off):
        # pt-ppbases --data-zero: pt-channels' zero_word (initial bytes of .data/.sdata/.rodata/.dram* read from the
        # member) without --channels; with --channels, channels.py already applies it
        if not A.data_zero or CHN is not None or not isinstance(off, int): return False
        if DZ[0] is None:
            import types, channels
            DZ[0] = types.SimpleNamespace(k=types.SimpleNamespace(objs=A.objs, sh=sh, OBJDUMP=OBJDUMP))
        dep(('GM', key))
        if ('G', key) in ZBLOCK: return False
        import channels
        return channels.Channels.zero_word(DZ[0], key, off)
    def romzero(key, off):
        # pt-ppbases --rom-init: a never-stored word of a ROM data name lies in a range the ROM reset code zeroes
        # (and no block write of unknown bytes reached the object: ZBLOCK, as for .bss)
        if not A.rom_init or not isinstance(key, str) or key not in ROMINIT['ADDR'] or not isinstance(off, int): return False
        dep(('GM', key))
        if ('G', key) in ZBLOCK: return False
        a_ = ROMINIT['ADDR'][key] + off
        return any(lo <= a_ and a_ + 4 <= hi for lo, hi in ROMINIT['ZERO'])
    def zblock(base, kind, val0):
        if not A.zero_init or (kind.startswith('ZERO:') and val0): return
        for x in base:
            if isinstance(x, tuple) and x[0] in 'TG':
                k = ('T', base_of(x[1])) if x[0] == 'T' else ('G', x[1])
                if k not in ZBLOCK: ZBLOCK.add(k); bump(('FM', k[1]) if x[0] == 'T' else ('GM', k[1]))
    def record_write(f, a, kind, base, off, width, val, txt):
        if width is None and not kind.startswith(('sw', 'sh', 'sb')): zblock(base, kind, ZERO_VAL[0])
        if SCALOBJ:
            # pt-stack --scalar-objects: an exact-offset write into a declared range, by a function the census does not list,
            # through a base that can only be the object, voids the object's claim. Unknown-offset writes, and writes through
            # bases that may also be other objects (points-to imprecision the anchor-aware census resolves), are listed
            # (SCALUNK) for review: the census is their authority.
            only_ = {(y[0], y[1]) if isinstance(y, tuple) else y for y in base if not (y == NUL or isnull(y))}
            for x in base:
                if not (isinstance(x, tuple) and x[0] == 'G' and x[1] in SCALOBJ and x[1] not in SCALBAD): continue
                for l, h, wr, nm in SCALOBJ[x[1]]:
                    if isinstance(x[2], int):
                        wo_ = x[2] + off; we_ = wo_ + (width if width is not None else 1 << 20)
                        if wo_ < h and l < we_ and f.name not in wr and len(only_) > 1:
                            SCALUNK[nm].add('%s+0x%x' % (f.name, a))
                        elif wo_ < h and l < we_ and f.name not in wr:
                            SCALBAD[x[1]] = '%s+0x%x' % (f.name, a); bump(('GM', x[1]))
                            print('# scalar-objects: %s written by %s: claim not applied' % (nm, SCALBAD[x[1]]), file=sys.stderr)
                    elif f.name not in wr: SCALUNK[nm].add('%s+0x%x' % (f.name, a))
        for x in base:
            if isinstance(x, tuple) and x[0] == 'G':
                if A.merge_writes:
                    k_ = ('G', f.mem, f.name, a, kind, x[1], oadd(x[2], off), width, txt)
                    MERGED[k_] = MERGED.get(k_, frozenset()) | val
                    continue
                key = (f.mem, f.name, a, kind, x[1], oadd(x[2], off), width, tuple(sorted(map(str, val))), txt)
                if key not in seen_writes: seen_writes.add(key); GWRITES.append(key)
            if isinstance(x, tuple) and x[0] == 'T':
                t, wo = x[1], (x[2] if x[2] is None else x[2] + off)
                if wo is not None and t in STRIDE: wo %= STRIDE[t]
                # a block write through a pointer into a sub-object covers (part of) that sub-object
                if width is None and wo is not None and t in LAYOUT: t, wo = subof(t, wo), None
                if A.merge_writes:
                    k_ = ('T', f.mem, f.name, a, kind, t, wo, width, txt)
                    MERGED[k_] = MERGED.get(k_, frozenset()) | val
                    continue
                key = (f.mem, f.name, a, kind, t, wo, width, tuple(sorted(map(str, val))), txt)
                if key not in seen_writes: seen_writes.add(key); WRITES.append(key)
    TAKEN_FNS = [f for f in funcs if id(f) in taken]
    TRACE = collections.defaultdict(set); TRACED = set(A.trace_args)
    def callees_indirect(): return INDIRECT
    INDIRECT = object()   # sentinel: an indirect call binds the shared PARAM_IND / RET_IND summaries
    PARAM_IND = {r: frozenset() for r in ARGS}; RET_IND = [frozenset()]
    CHN = None   # pt-channels (channels.py), set before the fixpoint when --channels is given
    SU = None    # pt-stack (stackuse.py) summaries, set before the fixpoint when --stack-summaries is given
    STACKSITES = collections.defaultdict(set)   # pt-stack: site -> {(callees, verdict)}
    def jreg(o):
        # the target register of jalr/jr: `jalr a5`, `jalr ra,a5`, `jalr ra,0(a5)`
        m = re.search(r'\((\w+)\)', o[-1]); return m[1] if m else o[-1]
    BRT = {}
    def zext_pair(f, a, prv, r, k):
        # pt-stack --subword-store-scalar guard: is r's last definition before f+a, in the same straight-line run (no
        # branch target in between, at most 8 instructions back), `slli r, _, k`? Then `srli/srai _, r, k` extends r's low bits
        if id(f) not in BRT:
            t_ = set(getattr(f, 'jt', None) or ())
            for ins_ in f.ins.values():
                if (ins_['mn'] in CBR or ins_['mn'] in ('j', 'jal', 'c.j')) and ins_['ops'] and re.fullmatch(r'[0-9a-f]+', ins_['ops'][-1]):
                    t_.add(int(ins_['ops'][-1], 16))
            BRT[id(f)] = t_
        b = a
        for _ in range(8):
            if b in BRT[id(f)]: return False
            b = prv.get(b)
            if b is None: return False
            ins_ = f.ins[b]; mn_, o_ = ins_['mn'], ins_['ops']
            if mn_ in CBR or mn_ in ('j', 'jal', 'jalr', 'jr', 'ret', 'c.j'): return False
            if o_ and o_[0] == r and mn_ not in STORES:
                return mn_ == 'slli' and len(o_) == 3 and o_[2] == k
        return False
    def run_fn(f):
        addrs = sorted(f.ins)
        if not addrs: return
        nxt = {addrs[i]: (addrs[i + 1] if i + 1 < len(addrs) else None) for i in range(len(addrs))}
        prv = {addrs[i]: (addrs[i - 1] if i > 0 else None) for i in range(len(addrs))}
        start = dict(PARAM[id(f)])
        lk = xcallable(f) if CHN is None else (id(f) in taken and CHN.leaky(f))   # pt-channels: only leaky functions
        if lk:
            dep(('PIND',))
            for r in ARGS: start[r] = join(start[r], PARAM_IND[r])
        if id(f) in entry_ext or (CHN is not None and lk):
            dep(('ESC',))
            for r in ARGS: start[r] = start[r] | frozenset({X}) | frozenset(EV())
        st0 = ({**{r: frozenset({X}) for r in CALLER + ['s0','s1','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','gp','tp']}, **start, 'sp': frozenset({('S', 0)}), 'zero': frozenset({('C', 0)})}, {}, False)
        IN = {addrs[0]: st0}; work = [addrs[0]]; inq = {addrs[0]}; labels = set(addrs); EDG = {addrs[0]: {None: st0}}
        import heapq
        EMPTY = frozenset(); XS = frozenset({X})
        def jmap(d1, d2, dflt):
            out = dict(d1); ch = False
            if d1 is d2: return out, False
            for k, b in d2.items():
                a_ = d1.get(k, dflt)
                if a_ is b or b <= a_:
                    if k not in d1: out[k] = a_; ch = True
                    continue
                nv = join(a_, b)
                if k not in d1 or nv != a_: out[k] = nv; ch = True
            if dflt is not EMPTY:
                for k in d1.keys() - d2.keys():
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
            succ = []; v = lambda r: (frozenset({('C', 0)}) if r == 'zero' else R.get(r, frozenset({X})))
            def setr(r, val):
                if r != 'zero': R[r] = frozenset(val)
            def idx_split(o):
                # pt-index: the join at a block head loses which incoming edge brought which register (decap's .L36
                # receives base and index in a5/a4 from one edge and a4/a5 from the other). An add that is the first
                # instruction of a join block is evaluated on each incoming edge's state and the results joined (the
                # union of the edge states is the joined state, so this is the same transfer, edge by edge).
                res = frozenset()
                for est in list(EDG[a].values()):
                    ve = (lambda r, R_=est[0]: frozenset({('C', 0)}) if r == 'zero' else R_.get(r, frozenset({X})))
                    rv = idx_op('add', o, ve)
                    if rv is None:
                        ptr = {x for x in ve(o[1]) | ve(o[2]) if isptr(x)}
                        rv = (unknown_off(frozenset(ptr)) | {X}) if ptr else frozenset({X})
                    res = join(res, frozenset(rv))
                return res
            def resolve_ind(val):
                # pt-types --fnptr: an indirect call whose target register holds only function atoms (and
                # NULL, which faults) calls exactly those functions
                if not A.fnptr: return None
                out = []; ext = set(); unknown = False
                for x in val:
                    if fnatom(x): out.append(FNKEY[(x[1], x[2])])
                    elif isnull(x) or x == NUL: continue
                    elif isinstance(x, tuple) and x[0] == 'G' and x[2] == 0 and ':' not in x[1] and x[1] not in GDEF and x[1] != '@abs':
                        ext.add(x[1])   # the address of an undefined symbol: a call to that external
                    else: unknown = True
                if A.ind_multi_ext and not unknown and not out and len(ext) > 1 and EXT is not None and all(
                        n_ in EXT and EXT[n_].get('kind', 'call') == 'call' for n_ in ext):
                    # pt-wpafuncs --ind-multi-ext: one of several declared externals (each entry is applied, results joined)
                    return ('exts', frozenset(ext))
                if unknown or (ext and (out or len(ext) > 1)):
                    # partly unknown: the function atoms found, plus whatever an unknown pointer can name (XCALL)
                    return ('ind', out)
                return ('ext', next(iter(ext))) if ext else out   # [] when every atom is NULL: nothing is called
            def do_multi_ext(names):
                # pt-wpafuncs --ind-multi-ext: the call goes to exactly one of the named externals. Each one's call is
                # applied to a copy of the caller state at the call; the states after the calls are joined (a register
                # or frame slot absent from a state reads X there, as v() and frame loads read absent entries). Global
                # effects (escapes, writes, smears) are monotone and simply accumulate.
                nonlocal escst
                R0, M0, e0 = dict(R), dict(M), escst
                outs = []
                for n_ in sorted(names):
                    R.clear(); R.update(R0); M.clear(); M.update(M0); escst = e0
                    do_call([], n_)
                    outs.append((dict(R), dict(M), escst))
                R.clear(); M.clear()
                for k_ in set().union(*[set(o_[0]) for o_ in outs]):
                    R[k_] = frozenset().union(*[o_[0].get(k_, frozenset({X})) for o_ in outs])
                for k_ in set().union(*[set(o_[1]) for o_ in outs]):
                    M[k_] = frozenset().union(*[o_[1].get(k_, frozenset({X})) for o_ in outs])
                escst = any(o_[2] for o_ in outs)
                MULTIEXT.add((f.name, a, tuple(sorted(names))))
            def ind_unresolved():
                # pt-types --fnptr: an unresolved target may be code outside the model (an application or
                # ESP-IDF callback): the arguments and what they point to escape
                if not A.fnptr: return
                for r in ARGS:
                    esc_add(v(r), 'indirect-unresolved'); content_escape(v(r), 'indirect-unresolved')
            def ext_call(e, name):
                """pt-arity: a named external with an ext_table entry. Only its declared argument
                registers are passed; each pointer argument is retained (it and its contents escape), has
                its contents escape (cesc), is written through (at the declared ranges, or anywhere), or
                none of these. Returns the abstract return value."""
                nonlocal escst
                n = e['nargs']; flags = list(e.get('args', []))
                if e.get('variadic'): flags += [e['varargs']] * (8 - n); n = 8
                for i, r in enumerate(ARGS[:n]):
                    fl = flags[i]; val = v(r)
                    hasS = any(isinstance(x, tuple) and x[0] == 'S' for x in val)
                    stackvals = frozenset().union(*M.values()) if (hasS and M) else frozenset()
                    if fl.get('retain'):
                        esc_add(val, 'ext-retain:' + name); content_escape(val, 'ext-retain-content:' + name)
                        if hasS: escst = True; esc_add(stackvals, 'stack-escape')
                    elif fl.get('cesc'):
                        content_escape(val, 'ext-content:' + name)
                        if hasS: esc_add(stackvals, 'ext-content:' + name)
                    if fl.get('xfer') is not None and not fl.get('retain') and not fl.get('cesc'):
                        # the argument's contents are copied into the object argument `xfer` points into (and
                        # nowhere else): they flow into that object at an unknown offset, as for a block copy
                        cont = set()
                        for x in val:
                            if isinstance(x, tuple) and x[0] == 'T': cont |= fm_union(x[1]) | SMEAR[('T', base_of(x[1]))]
                            elif isinstance(x, tuple) and x[0] == 'G': dep(('GM', x[1])); cont |= set().union(*GM[x[1]].values()) if GM[x[1]] else set(); cont |= SMEAR[('G', x[1])]
                            elif isinstance(x, tuple) and x[0] == 'S': cont |= stackvals
                            elif x == NUL or isnull(x): pass
                            else: dep(('ESC',)); cont |= ESC
                        cont = frozenset(y for y in cont if isptr(y) or y == X) | {X}
                        dst = v(ARGS[fl['xfer']])
                        record_write(f, a, 'EXTX:' + name, dst, 0, None, cont, 'ext-xfer ' + name)
                        for y in dst:
                            if isinstance(y, tuple) and y[0] == 'T': smear('T', base_of(y[1]), cont)
                            elif isinstance(y, tuple) and y[0] == 'G': smear('G', y[1], cont)
                            elif isinstance(y, tuple) and y[0] == 'S':
                                for k in list(M): M[k] = join(M[k], cont)
                                # pt-stack soundness fix: a slot never stored reads X, which would miss pointers copied
                                # into it; they escape and the frame reads ESC from here on
                                if any(isptr(z) for z in cont): escst = True; esc_add(cont, 'ext-xfer-to-stack:' + name)
                            elif y == NUL or isnull(y): pass
                            else: esc_add(cont, 'ext-xfer-to-untracked:' + name)
                    w = fl.get('write')
                    if w:
                        wv = frozenset({X}) | (frozenset(ESC) if fl.get('wval') == 'ptr' else frozenset())
                        if fl.get('wval') == 'ptr': dep(('ESC',))
                        rngs = [(0, None)] if w == 'any' else [(o_, sz) for o_, sz in w]
                        for o_, sz in rngs:
                            record_write(f, a, 'EXTW:' + name, val, o_, sz, wv, 'ext ' + name)
                        for x in val:
                            if isinstance(x, tuple) and x[0] == 'T':
                                if w == 'any' or x[2] is None:
                                    smear('T', base_of(x[1]), wv)
                                else:
                                    for o_, sz in rngs:
                                        for k in range(x[2] + o_ - (x[2] + o_) % 4, x[2] + o_ + sz, 4):
                                            setFM(x[1], k % STRIDE[x[1]] if x[1] in STRIDE else k, wv)
                            elif isinstance(x, tuple) and x[0] == 'G':
                                if w == 'any' or not isinstance(x[2], int): smear('G', x[1], wv)
                                else:
                                    for o_, sz in rngs:
                                        for k in range(x[2] + o_ - (x[2] + o_) % 4, x[2] + o_ + sz, 4): setGM(x[1], k, wv)
                            elif isinstance(x, tuple) and x[0] == 'S' and SU is not None and w != 'any' and x[1] is not None and all(x[1] + o_ + sz <= 0 for o_, sz in rngs):
                                # pt-stack: the table's write ranges at a known frame offset: only those slots may now
                                # hold what it wrote (absent slots read X otherwise, so they are added)
                                for o_, sz in rngs:
                                    for k in range(x[1] + o_ - 3, x[1] + o_ + sz): M[k] = join(M.get(k, frozenset({X})), wv)
                                STACKSITES[(f.name, a)].add((name, 'refined-ext:writes=%s' % ','.join('%d..%d' % (x[1] + o_, x[1] + o_ + sz) for o_, sz in rngs)))
                            elif isinstance(x, tuple) and x[0] == 'S':
                                # the callee writes the caller's frame: every slot may now hold what it wrote
                                for k in list(M): M[k] = join(M[k], wv)
                                if fl.get('wval') == 'ptr': escst = True
                    if fl.get('wdeep'):
                        # writes into objects reachable from the argument (its contents): unknown offset, data
                        cont = set()
                        for x in val:
                            if isinstance(x, tuple) and x[0] == 'T': cont |= fm_union(x[1]) | SMEAR[('T', base_of(x[1]))]
                            elif isinstance(x, tuple) and x[0] == 'G': dep(('GM', x[1])); cont |= set().union(*GM[x[1]].values()) if GM[x[1]] else set()
                            elif isinstance(x, tuple) and x[0] == 'S': cont |= stackvals
                            else: dep(('ESC',)); cont |= ESC
                        cont = frozenset(unknown_off(frozenset(y for y in cont if isinstance(y, tuple) and y[0] in 'TG')))
                        record_write(f, a, 'EXTWD:' + name, cont, 0, None, frozenset({X}), 'ext-deep ' + name)
                        for y in cont:
                            if y[0] == 'T': smear('T', base_of(y[1]), frozenset({X}))
                            elif y[0] == 'G': smear('G', y[1], frozenset({X}))
                return ext_ret_of(e)
            def ext_ret_of(e):
                rt = e.get('ret')
                if rt in ('void', 'scalar', 'untracked'): return frozenset({X})
                if rt == 'unknown': dep(('ESC',)); return frozenset({X}) | frozenset(ESC)
                src = frozenset().union(*[v(ARGS[i]) for i in rt['derived']])
                return frozenset({X}) | (src if rt['offset'] == 'same' else unknown_off(frozenset(x for x in src if isptr(x))))
            def ind_may_ext(treg):
                # pt-arity soundness fix: the target of an indirect call may lie outside the analysed set
                # unless the register provably holds only addresses of analysed functions
                if A.indirect_ext == 'ignore': return False
                m_ = re.fullmatch(r'(?:-?\d+)?\(?(\w+)\)?', treg); treg = m_[1] if m_ else treg
                return not all(isinstance(x, tuple) and x[0] == 'G' and (x[1], x[2]) in FNKEYS for x in v(treg))
            def ind_ext_of(tg, o):
                # pt-channels: with --channels the target may be outside exactly when it did not resolve
                if CHN is not None: return A.indirect_ext == 'escape' and (tg is INDIRECT or (isinstance(tg, tuple) and len(tg) == 2 and tg[0] is INDIRECT))   # n80-proofs2: (INDIRECT, known) too
                return ind_may_ext(o[-1])
            def ires_note(tg):
                # pt-stack: report what this indirect call site resolved to (stackuse.Summaries.note_indirect); a
                # change in any summary reruns every function that read one
                if SU is None or not SU.track: return
                if isinstance(tg, list): r_ = ('fns', frozenset(tg))
                elif isinstance(tg, tuple) and len(tg) == 2 and tg[0] == 'ext': r_ = ('ext', tg[1])
                elif isinstance(tg, tuple) and len(tg) == 3 and tg[0] == 'osi': r_ = tg
                else: r_ = stackuse.TOP
                if SU.note_indirect(f, a, r_): bump(('SU',))
            def stack_refine(target_fns, indirect):
                """pt-stack: apply the callees' stackuse summaries to the caller stack addresses in a0-a7. Returns
                False (the caller then escapes the whole frame, as before) unless every stack address has a known
                offset, every callee is analysed (a body), its summary for that register is plain (no retain, known
                read and write ranges), every range lies inside this frame (below the entry sp) and no slot it may
                read holds a stack address. Then: the slots it may read escape (their contents reach the callee as
                X | ESC); the slots it may write may now hold X | ESC (what the callee stores through the foreign
                pointer, which its own analysis sees as X: tracked values escape there). Returns 'ret' when a summary
                says the address may come back in a0/a1: do_call then adds ('S', None) to both, so the existing
                stack rules apply to whatever the caller does with it."""
                site = (f.name, a); names = ','.join(sorted({g.name for g in target_fns})) or '?'
                def fb(why): STACKSITES[site].add((names, 'fallback:' + why)); return False
                if indirect: return fb('indirect')
                reads, writes = [], []; rets = frozenset(); treads = []
                # pt-getie --event-types: the event-post wrapper's data argument, for an event id whose declared payload
                # type has no pointer member and a size within it: the bytes it reads reach event handlers only as that
                # type's scalar fields, so their contents do not escape (stack addresses in them still fall back)
                evt_ = None
                if EVT is not None and len(target_fns) == 1 and target_fns[0].name == EVT['wrapper']:
                    ids_ = {sc(y) for y in nobl(v)(ARGS[EVT['id_arg']])}; szs_ = {sc(y) for y in nobl(v)(ARGS[EVT['size_arg']])}
                    if ids_ and szs_ and None not in ids_ and None not in szs_ and all(y[1] == y[2] and str(y[1]) in EVT['ids'] for y in ids_) \
                            and all(y[2] is not None and y[2] <= min(EVT['ids'][str(z[1])]['size'] for z in ids_) for y in szs_):
                        evt_ = EVT['data_arg']; EVT_USED.add('%s+0x%x' % (f.name, a))
                for i_, r in enumerate(ARGS):
                    for x in v(r):
                        if not (isinstance(x, tuple) and x[0] == 'S'): continue
                        for g in target_fns:
                            if not g.ins: return fb('no-body:' + g.name)
                            dep(('SU',)); u = SU[id(g)][i_]
                            if not u.plain(): return fb('%s:%s:%s' % (g.name, r, u))
                            # a register the callee never dereferences, keeps or returns (e.g. a stale a1 holding an
                            # earlier stack address): its offset does not matter
                            if not u.reads and not u.writes and not u.ret and not u.vreads: continue
                            if x[1] is None and (u.reads or u.writes or u.vreads): return fb('unknown-offset:%s:%s' % (g.name, r))
                            rets = rets | u.ret
                            rd_ = treads if i_ == evt_ else reads   # pt-getie --event-types
                            for (o_, w_) in u.reads: rd_.append((x[1] + o_, x[1] + o_ + w_, g.name))
                            for (o_, j_) in u.vreads:
                                # pt-stack --osi-event-copy: a read whose length is our argument j_ (bounded or constant)
                                ls_ = [sc(y) for y in nobl(v)(ARGS[j_])]
                                if not ls_ or any(y is None or y[2] is None for y in ls_): return fb('vread-length:%s:%s' % (g.name, ARGS[j_]))
                                n_ = max(y[2] for y in ls_)
                                if n_ > 4096: return fb('vread-length:%s:%s' % (g.name, ARGS[j_]))
                                if n_: rd_.append((x[1] + o_, x[1] + o_ + n_, g.name))
                            for (o_, w_) in u.writes: writes.append((x[1] + o_, x[1] + o_ + w_, g.name))
                for lo_, hi_, gn in reads + writes + treads:
                    if hi_ > 0: return fb('outside-frame:%s:%d..%d' % (gn, lo_, hi_))
                rk = [(k, gn) for lo_, hi_, gn in reads for k in list(M) if k + 4 > lo_ and k < hi_]
                tk = [(k, gn) for lo_, hi_, gn in treads for k in list(M) if k + 4 > lo_ and k < hi_]
                for k, gn in rk + tk:
                    if any(isinstance(y, tuple) and y[0] == 'S' for y in M[k]): return fb('stack-address-in-read-slot:%d' % k)
                for k, gn in rk: esc_add(M[k], 'stack-read:' + gn)
                if writes:
                    dep(('ESC',)); wv = frozenset({X}) | frozenset(EV())
                    for lo_, hi_, gn in writes:
                        for k in range(lo_ - 3, hi_): M[k] = join(M.get(k, frozenset({X})), wv)
                STACKSITES[site].add((names, 'refined:reads=%s:writes=%s%s' % (
                    ','.join(['%d..%d' % (l_, h_) for l_, h_, _ in sorted(reads)] + ['typed:%d..%d' % (l_, h_) for l_, h_, _ in sorted(treads)]) or '-', ','.join('%d..%d' % (l_, h_) for l_, h_, _ in sorted(writes)) or '-',
                    (':ret=' + '/'.join(sorted(rets))) if rets else '')))
                return rets or True
            def do_call(target_fns, ext_name, indirect=False, ind_ext=False):
                def foreign(val):
                    # the caller's stack is not the callee's: a stack address becomes X in the callee
                    # (stores of tracked atoms through it go to ESC, and the caller's escst re-reads ESC)
                    return frozenset((X if isinstance(x, tuple) and x[0] == 'S' else x) for x in val)
                fargs = {r: foreign(v(r)) for r in ARGS}
                stk = any(isinstance(x, tuple) and x[0] == 'S' for r in ARGS for x in v(r))
                extra = []
                if isinstance(target_fns, tuple) and target_fns[0] is INDIRECT: extra = list(target_fns[1]); target_fns = INDIRECT
                was_indirect = target_fns is INDIRECT
                if CHN is not None:   # pt-channels: call edges; an unresolved target may be outside code
                    if was_indirect:
                        CHN.unresolved_call(fargs)
                        if extra: CHN.edge(f, extra)   # n80-proofs2: a registration table with outside entries: also its known handlers
                    elif ext_name is None: CHN.edge(f, target_fns)
                if was_indirect:
                    # every address-taken function reads PARAM_IND as well as its own parameters
                    for r in ARGS:
                        nv = join(PARAM_IND[r], fargs[r])
                        if nv != PARAM_IND[r]: val_dbg(('PIND', r, None), nv - PARAM_IND[r]); PARAM_IND[r] = nv; bump(('PIND',))   # pt-maclist diagnostic
                    target_fns = extra   # pt-types --fnptr: the function atoms the target also held
                    dep(('RIND',)); ind_ret = RET_IND[0]
                else: ind_ret = frozenset()
                for g in target_fns:
                    if g.name in TRACED:
                        for r in ARGS: TRACE[(g.name, f.name, a, 'indirect' if indirect else 'direct', r)] |= set(fargs[r])
                    P = PARAM[id(g)]
                    # pt-getie --a1-live: a register the callee neither reads for its own use (USE) nor hands back to a
                    # reader of this call (PASS, and live after the call here, or read after this function's return for a
                    # tail call) carries nothing from this site into the callee (its RET/RET1 are shared by every caller)
                    dead_in = set()
                    if A.a1_live and SU is not None and not was_indirect and g.ins and id(g) in SU.USE:
                        dep(('SU',)); tail_ = mn in ('jr', 'j', 'c.j') or (mn == 'jal' and o and o[0] == 'zero')
                        if tail_: lo_ = {'a0'} | ({'a1'} if SU.A1 is None or SU.A1.get(id(f), True) else set())
                        else: la_ = SU.live_after(f, a); lo_ = {r for r, l_ in zip(('a0', 'a1'), la_) if l_}
                        lo_ |= set(ARGS[2:])   # a2..a7: liveness after the call is not computed; count them live
                        dead_in = {r for r in ARGS if r not in SU.USE[id(g)] and not (r in SU.PASS[id(g)] and r in lo_)}
                    for r in ARGS:
                        nv = join(P[r], frozenset({X}) if r in dead_in else fargs[r])
                        if nv != P[r]:
                            if DEBUG == 'bumps': print('PARAM', g.name, r, sorted(map(str, nv - P[r]))[:6], file=sys.stderr)
                            val_dbg(('PARAM', g.name, r), nv - P[r])   # pt-maclist diagnostic
                            P[r] = nv; changed[0] = True; DIRTY.add(id(g))
                sref = False
                if stk and (target_fns or was_indirect):
                    nonlocal escst
                    # pt-stack: with --stack-summaries, a direct (or exactly resolved) call to analysed callees whose
                    # summaries neither retain nor return the address and know every range escapes only what they read
                    sref = SU is not None and stack_refine(target_fns, was_indirect or ind_ext)
                    if not sref:
                        escst = True
                        esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                ext_ret = None
                if ind_ext:
                    for r in ARGS: esc_add(v(r), 'indirect-ext'); content_escape(v(r), 'indirect-ext-content')
                    if stk: escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                    dep(('ESC',)); ext_ret = frozenset({X}) | frozenset(ESC)
                e = EXT.get(ext_name) if (EXT is not None and ext_name is not None) else None
                if ext_name is not None and EXT is not None and e is None:
                    # a table is in use and does not list this name: unknown external, all eight registers escape
                    for r in ARGS: esc_add(v(r), 'extern-untabled:' + ext_name); content_escape(v(r), 'extern-content:' + ext_name)
                    if stk: escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                    ext_name_ = None
                elif e is not None and e.get('kind', 'call') == 'call':
                    ext_ret = ext_call(e, ext_name)
                    ext_name_ = None
                else: ext_name_ = ext_name if (e is None or e.get('kind') in ('copy', 'zero', 'charw')) else None
                if e is not None and e.get('kind') in ('copy', 'zero', 'charw'):
                    kindset = {'copy': COPY, 'zero': ZERO, 'charw': CHARW}[e['kind']]
                    ext_alias = sorted(kindset)[0]; ext_ret = ext_ret_of(e)
                else: ext_alias = None
                if ext_name_ is not None:
                    ext_name = ext_name_
                    if ext_name in COPY or ext_alias in COPY:
                        dst, src = v('a0'), v('a1'); content = set()
                        # a constant length n from a known source offset k copies only the words
                        # that overlap [k, k+n), plus the object's smear
                        n_ = {x[1] for x in v('a2') if isinstance(x, tuple) and x[0] == 'C'}
                        n_ = next(iter(n_)) if len(n_) == 1 and all(isinstance(x, tuple) and x[0] == 'C' for x in v('a2')) else None
                        # pt-stack --range-copies: the copy length, or its bound under --index
                        rc_a2_ = nobl(v)('a2')
                        # review 88: only an entry with a length argument has a length (strcpy has none: a2 is stale)
                        rc_lreg_ = ('a%d' % e['len_args'][0]) if (e is not None and e.get('len_args')) else ('a2' if (e is None and ext_name in ('memcpy', 'memmove')) else None)
                        if rc_lreg_ != 'a2': n_ = None; rc_a2_ = frozenset()
                        rc_len_ = n_ if n_ is not None else (max(sc(y)[2] for y in rc_a2_) if (A.index and rc_a2_ and all(sc(y) is not None and sc(y)[2] is not None for y in rc_a2_)) else None)
                        if rc_len_ is not None and not (0 <= rc_len_ <= 4096): rc_len_ = None
                        # pt-stack --copy-bounds: a reviewed per-site bound on the copy length (the file's provenance)
                        cb_key_ = '%s+0x%x' % (f.name, a)
                        if COPYB is not None and cb_key_ in COPYB and rc_lreg_ is not None:
                            COPYB_USED.add(cb_key_)
                            rc_len_ = COPYB[cb_key_] if rc_len_ is None else min(rc_len_, COPYB[cb_key_])
                        def words(m, k):
                            if k is None or n_ is None: return set().union(*m.values()) if m else set()
                            return set().union(*[vv for o, vv in m.items() if o is None or k - 3 <= o < k + n_]) if m else set()
                        for x in src:
                            dep(('FM', x[1]) if isinstance(x, tuple) and x[0] == 'T' else ('GM', x[1]) if isinstance(x, tuple) and x[0] == 'G' else ('ESC',)); dep(('ESC',))
                            if isinstance(x, tuple) and x[0] == 'T' and A.copy_exact and x[2] is not None and n_ is not None and x[1] not in STRIDE and x[1] not in SUBRANGE:
                                # pt-types --copy-exact: a constant-length copy from a known offset copies only the
                                # words overlapping it (as for globals); an escaped source may hold anything
                                dep(('FM', x[1])); content |= words(FM[x[1]], x[2]) | SMEAR[('T', x[1])]
                                if any(y[1] == x[1] or base_of(y[1]) == x[1] for y in ESC): content |= {X} | EV()
                            elif isinstance(x, tuple) and x[0] == 'T': content |= (fm_union(x[1]) if (x[1] in SUBRANGE or x[2] is None or x[1] not in LAYOUT) else fm_union(subof(x[1], x[2]))) | SMEAR[('T', base_of(x[1]))]
                            elif isinstance(x, tuple) and x[0] == 'G':
                                # pt-stack --scalar-objects: the copy's extent (a constant length, or the length register's range
                                # under --index) lies in a census-backed pointer-free range: it copies scalars only
                                a2_ = nobl(v)('a2')
                                ln_ = n_ if n_ is not None else max((r[2] for r in (sc(y) for y in a2_) if r is not None and r[2] is not None), default=None) \
                                    if A.index and a2_ and all(sc(y) is not None and sc(y)[2] is not None for y in a2_) else n_
                                # an unknown length stays inside the object, as the copy model already assumes (its words(...) are the
                                # object's): the rest of the section
                                if ln_ is None and isinstance(x[2], int) and x[1] in GSIZE: ln_ = max(GSIZE[x[1]] - x[2], 0)
                                if isinstance(x[2], int) and ln_ is not None and scal_range(x[1], x[2], x[2] + ln_):
                                    content |= {X}; continue
                                if A.index and isE(x[2]):
                                    # pt-stack: a copy from an element set reads only the elements' words (before: every word)
                                    for o_ in eoffs(x[2]): content |= words(GM[x[1]], o_)
                                else: content |= words(GM[x[1]], ioff(x[2]))
                                content |= SMEAR[('G', x[1])]
                                # pt-stack soundness fix: outside code may have stored into an escaped global (as loadfield)
                                if A.fnptr and x[1] in GESC: dep(('GESC',)); content |= {X} | EV()
                            elif isinstance(x, tuple) and x[0] == 'S': content |= set().union(*M.values()) if M else set(); content |= EV()
                            else: content |= EV()
                        record_write(f, a, 'COPY:' + ext_name, dst, 0, None, frozenset(content), ext_name)
                        for x in dst:
                            if isinstance(x, tuple) and x[0] == 'T' and A.range_copies_heap and rc_len_ is not None and isinstance(x[2], int) \
                                    and x[1] == base_of(x[1]) and x[1] not in LAYOUT and x[1] not in STRIDE and x[1] not in SUBRANGE \
                                    and HSIZE.get(x[1]) and 0 <= x[2] and x[2] + rc_len_ <= min(HSIZE[x[1]]):
                                # pt-maclist --range-copies-heap: as --range-copies for globals, a copy of a known (or bounded) length
                                # into a heap type at a known offset writes only the words that overlap [o, o + n): no smear. Before,
                                # it smeared the whole type, so the 6-byte MAC copy into a MAC-list element (+4) reached its link
                                # word (+0), and the list code's loads and stores through that word then reached every pointer the
                                # source buffer may hold
                                dep(('FM', x[1])); RCHEAP[(f.name, a)] = (rc_len_, x[2], min(HSIZE[x[1]]))
                                for k in range(x[2] - 3, x[2] + rc_len_): setFM(x[1], k, frozenset(content))
                            elif isinstance(x, tuple) and x[0] == 'T':
                                tt = subof(x[1], x[2]) if (x[1] in LAYOUT and x[2] is not None) else x[1]
                                for off in fm_keys(tt): setFM(base_of(tt), off, frozenset(content))
                                if tt not in SUBRANGE: setFM(x[1], 0, frozenset(content))
                                smear('T', base_of(tt), content)
                            elif isinstance(x, tuple) and x[0] == 'G' and A.range_copies and rc_len_ is not None and (isinstance(x[2], int) or isE(x[2])) \
                                    and len(list(eoffs(x[2]))) * (rc_len_ + 3) <= 4096:
                                # pt-stack --range-copies: a copy of a known (or, under --index, bounded) length into a global at a
                                # known offset or an element set writes only the words that overlap each [o, o + n): no smear
                                for o_ in eoffs(x[2]):
                                    for k in range(o_ - 3, o_ + rc_len_): setGM(x[1], k, frozenset(content))
                            elif isinstance(x, tuple) and x[0] == 'G': setGM(x[1], x[2] if isinstance(x[2], int) else 0, frozenset(content)); smear('G', x[1], content)
                            elif x == NUL or isnull(x): pass
                            elif isinstance(x, tuple) and x[0] == 'S':
                                # pt-stack soundness fix: a copy into this frame. Before, the content escaped but the
                                # slots kept their old values, so a later load of a never-stored slot read X without
                                # what was copied. Now the slots the copy covers hold it (a known length at a known
                                # offset), else every slot may hold it and the frame reads ESC from here on.
                                cv = frozenset(content) | {X}
                                if x[1] is not None and n_ is not None and 0 <= n_ <= 4096:
                                    for k in range(x[1] - 3, x[1] + n_): M[k] = join(M.get(k, frozenset({X})), cv)
                                    if SU is None: esc_add(frozenset(content), 'copy-to-untracked')
                                    else: STACKSITES[(f.name, a)].add((ext_name, 'refined-copy:%d..%d' % (x[1], x[1] + n_)))
                                else:
                                    for k in list(M): M[k] = join(M[k], cv)
                                    escst = True; esc_add(frozenset(content), 'copy-to-untracked')
                            else: esc_add(frozenset(content), 'copy-to-untracked')
                    elif ext_name in NOESC and EXT is None: pass
                    elif ext_name in CHARW or ext_alias in CHARW:
                        record_write(f, a, 'CHARW:' + ext_name, v('a0'), 0, None, frozenset({X}), ext_name)
                    elif ext_name in ZERO or ext_alias in ZERO:
                        ZERO_VAL[0] = 'bzero' in (ext_name, ext_alias) or v('a1') == C0S
                        record_write(f, a, 'ZERO:' + ext_name, v('a0'), 0, None, frozenset({X}), ext_name)
                    else:
                        for r in ARGS: esc_add(v(r), 'extern:' + ext_name); content_escape(v(r), 'extern-content:' + ext_name)
                        # pt-arity soundness fix: a caller stack address handed to an unknown external lets
                        # it read and keep the frame's contents
                        if stk: escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                # pt-types --exact-ret: a direct call whose callee is analysed returns exactly RET (the
                # join of a0/a1 at the callee's ret and tail-exit sites); a callee with no parsed body keeps X
                exact = A.exact_ret and not was_indirect and ext_name is None and target_fns and all(g.ins for g in target_fns)
                ret = ind_ret if exact else join(frozenset({X}), ind_ret)
                ret1 = ret
                for g in target_fns: dep(('RET', id(g))); ret = join(ret, RET[id(g)]); ret1 = join(ret1, RET1[id(g)] if exact else RET[id(g)])
                if ext_ret is not None: ret = join(ret, ext_ret); ret1 = join(ret1, ext_ret)
                elif ext_name is not None or (A.fnptr and was_indirect): dep(('ESC',)); ret = join(ret, frozenset(EV())); ret1 = join(ret1, frozenset(EV()))
                for r in CALLER: R[r] = frozenset({X})
                R['a0'] = ret; R['a1'] = ret1
                if sref is not True and sref:
                    # pt-stack: the callee may return the stack address (unknown offset), where this function may read it;
                    # a tail call's return leaves this function (whose frame is gone), as nost does for ret
                    dep(('SU',)); l0, l1 = SU.live_after(f, a) if mn in ('jalr', 'jal') and not (mn == 'jal' and o and o[0] == 'zero') else (False, False)
                    if l0 and 'a0' in sref: R['a0'] = join(ret, frozenset({('S', None)}))
                    if l1 and 'a1' in sref: R['a1'] = join(ret1, frozenset({('S', None)}))
                # pt-getie --a1-live: a1 is written before any read after this call (liveness): its value is irrelevant
                if A.a1_live and SU is not None and mn in ('jalr', 'jal') and not (mn == 'jal' and o and o[0] == 'zero'):
                    dep(('SU',))
                    if not SU.live_after(f, a)[1]: R['a1'] = frozenset({X})
                # pt-ppbases --ctz-range: the ROM's __ctzsi2 (0x40053020; the archives' calls bind to it) returns the
                # index of the lowest set bit, 0..31, for a nonzero argument, and -1 (0xffffffff) for 0
                # (neg/and leave 0, __clz_tab[0] = 0, plus the shift count 0 minus 1)
                if A.ctz_range and not was_indirect and ((ext_name in CTZ_NAMES) or any(g.name in CTZ_NAMES for g in target_fns)):
                    R['a0'] = frozenset({mkR(0, 31, 1), ('R', M32 - 1, M32 - 1, 1)})
            # ---- control flow and calls
            callrel = [s for t, s in relnames if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')]
            if mn == 'auipc' and callrel:
                setr(o[0], {X}); succ = [nxt[a]]
            elif mn in ('jalr', 'jr', 'ret', 'jal', 'j', 'c.j') or mn in CBR:
                prev = f.ins.get(prv[a]) if prv[a] is not None else None
                prevcall = [s for t, s in prev['rel'] if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')] if prev else []
                fslots = [x[1] for x in v(o[0]) if isinstance(x, tuple) and x[0] == 'F'] if mn == 'jalr' and o else []
                # pt-stack --osi-tail: a tail jump (jr) whose target holds only OS-adapter slot atoms is that adapter call,
                # then this function's return (before, it was an unresolved indirect tail call)
                if A.osi_tail and mn == 'jr' and o and o != ['ra'] and not prevcall and v(o[0]) and all(isinstance(x, tuple) and x[0] == 'F' for x in v(o[0])):
                    fslots = [x[1] for x in v(o[0])]
                sizes = [x[1] for x in v('a0') if isinstance(x, tuple) and x[0] == 'C']
                if mn == 'ret' or (mn == 'jr' and o == ['ra']):
                    nost = lambda val: frozenset((X if isinstance(x, tuple) and x[0] == 'S' else x) for x in val)
                    setRET(f, nost(v('a0')), nost(v('a1'))); succ = []
                elif fslots:
                    # a call through the OS adapter table: allocation sites (--alloc) return a fresh tracked
                    # object; every other slot is an external callee (ESP-IDF's adapter)
                    born = {allocs[(sl, sz)] for sl in fslots for sz in sizes if (sl, sz) in allocs} | {allocs[(sl, '*', f.name)] for sl in fslots if (sl, '*', f.name) in allocs}
                    # pt-types --auto-alloc: an allocation slot call that no --alloc names is its own type
                    # (realloc: the result may also be the old block, and the new block holds its contents)
                    realloc_old = frozenset()
                    if A.auto_alloc and not born and OSI and all(sl in OSI and OSI[sl][0] in ALLOC_SLOTS for sl in fslots):
                        born = {'@%s+0x%x' % (f.name, a)}
                        if any(OSI[sl][0] in REALLOC_SLOTS for sl in fslots):
                            realloc_old = frozenset(x for x in v('a0') if isinstance(x, tuple) and x[0] == 'T')
                            for x in realloc_old: smear('T', '@%s+0x%x' % (f.name, a), fm_union(x[1]) | SMEAR[('T', base_of(x[1]))])
                    # pt-types --zero-init: a type born only at zeroing slots reads 0 where nothing was stored
                    if A.zero_init and born:
                        zs = all(sl in OSI and OSI[sl][0] in ZEROING_SLOTS for sl in fslots)
                        for t in born:
                            if not zs and t not in ZNONZERO: ZNONZERO.add(t); bump(('FM', t))
                            elif zs: ZBORN.add(t)
                    # only the slot's declared arguments are passed (variadic or unknown slot: all eight)
                    n = max((8 if (sl not in OSI or OSI[sl][2]) else OSI[sl][1]) for sl in fslots)
                    names = {OSI[sl][0] if sl in OSI else '?' for sl in fslots}
                    retain = bool(names & OSI_RETAIN) or '?' in names
                    ires_note(('osi', n, frozenset(names)))   # pt-stack
                    chan = CHN.osi_call(f, a, names, v, M, escst) if CHN is not None else None   # pt-channels
                    if chan is not None: escst = chan[2]
                    # pt-stack --osi-timer-extent: the timer slots (ESP-IDF esp_timer/src/ets_timer_legacy.c behind the C3
                    # adapter) touch only the 20-byte ETSTimer a0 points to and keep no pointer to it; _timer_setfn keeps
                    # its callback and argument (esp_timer_create), which therefore escape as before
                    tmode = A.osi_timer_extent and names and names <= TIMER_SLOTS
                    # pt-stack --osi-event-copy: _event_post (ESP-IDF esp_event_post_wrapper -> esp_event_post(base, id,
                    # const void *data, size_t size, ticks)) copies `size` bytes of data and keeps the base pointer. Only the
                    # contents of the copied bytes escape; a frame argument with a bounded size escapes only the frame words
                    # that overlap [data, data + size), and the frame itself does not escape. Nothing is written through data.
                    emode = A.osi_event_copy and names == {'_event_post'} and chan is None and n == 5
                    if emode:
                        ev_sz = [sc(y) for y in nobl(v)('a3')]
                        ev_n = max(y[2] for y in ev_sz) if ev_sz and all(y is not None and y[2] is not None for y in ev_sz) else None
                        for r in ('a0', 'a1', 'a3', 'a4'):
                            esc_add(v(r), 'osi-slot:_event_post'); content_escape(v(r), 'osi-content:_event_post')
                        for x in v('a2'):
                            if isinstance(x, tuple) and x[0] == 'S' and x[1] is not None and ev_n is not None and ev_n <= 4096:
                                for k_ in [k for k in M if isinstance(k, int) and x[1] - 3 <= k < x[1] + ev_n]:
                                    esc_add(M[k_], 'osi-event-copy:_event_post')
                            elif isinstance(x, tuple) and x[0] == 'S':
                                escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                            else:
                                content_escape(frozenset({x}), 'osi-event-copy:_event_post')
                    # pt-getie --queue-items: a reviewed queue send (the queue's item size from its create call): the adapter
                    # copies `size` bytes of the item into the queue and keeps no pointer; an out argument (the from-ISR
                    # "higher priority task woken" flag) is a word the adapter writes a scalar into
                    qk_ = '%s+0x%x' % (f.name, a)
                    qmode = QITEMS is not None and qk_ in QITEMS and names and names <= QSEND and chan is None
                    if qmode:
                        QIT_USED.add(qk_); qe_ = QITEMS[qk_]; qn_ = qe_['size']; qit_ = ARGS[qe_['item_arg']]
                        qout_ = {ARGS[j_] for j_ in qe_.get('out_args', [])}; qnm_ = '|'.join(sorted(names))
                        for r in ARGS[:n]:
                            if r == qit_:
                                for x in v(r):
                                    if isinstance(x, tuple) and x[0] == 'S' and x[1] is not None:
                                        qk2_ = [k for k in M if isinstance(k, int) and x[1] - 3 <= k < x[1] + qn_]
                                        for k_ in qk2_: esc_add(M[k_], 'osi-queue-copy:' + qnm_)
                                        if any(isinstance(y, tuple) and y[0] == 'S' for k_ in qk2_ for y in M[k_]):
                                            # review 100: an own-frame address inside the item reaches the receiver: the frame escapes
                                            escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                                    elif isinstance(x, tuple) and x[0] == 'S':
                                        escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                                    else: content_escape(frozenset({x}), 'osi-queue-copy:' + qnm_)
                            elif r in qout_:
                                for x in v(r):
                                    if isinstance(x, tuple) and x[0] == 'S' and x[1] is not None:
                                        for k_ in range(x[1] - 3, x[1] + 4): M[k_] = join(M.get(k_, frozenset({X})), frozenset({X}))
                                    elif isinstance(x, tuple) and x[0] == 'S':
                                        escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                                record_write(f, a, 'EXTW:' + qnm_, frozenset(x for x in v(r) if not (isinstance(x, tuple) and x[0] == 'S')), 0, 4, frozenset({X}), 'osi ' + qnm_)
                            else:
                                esc_add(v(r), 'osi-slot:' + qnm_); content_escape(v(r), 'osi-content:' + qnm_)
                                if any(isinstance(x, tuple) and x[0] == 'S' for x in v(r)):
                                    escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                    for i_, r in enumerate(ARGS[:n]):
                        if emode or qmode: break
                        if chan is not None and r in chan[0]: continue
                        if tmode:
                            tn_ = '|'.join(sorted(names))
                            if i_ == 0:
                                record_write(f, a, 'EXTW:' + tn_, v(r), 0, 20, frozenset({X}), 'osi-timer ' + tn_)
                                zblock(v(r), 'EXTW:' + tn_, False)
                                for x in v(r):
                                    if isinstance(x, tuple) and x[0] == 'T' and x[2] is not None:
                                        for k in range(x[2], x[2] + 20, 4): setFM(x[1], k % STRIDE[x[1]] if x[1] in STRIDE else k, frozenset({X}))
                                    elif isinstance(x, tuple) and x[0] == 'T': smear('T', base_of(x[1]), frozenset({X}))
                                    elif isinstance(x, tuple) and x[0] == 'G' and isinstance(x[2], int):
                                        for k in range(x[2], x[2] + 20, 4): setGM(x[1], k, frozenset({X}))
                                    elif isinstance(x, tuple) and x[0] == 'G': smear('G', x[1], frozenset({X}))
                                    elif isinstance(x, tuple) and x[0] == 'S': escst = True   # a timer on the stack: as before
                                    elif not (x == NUL or isnull(x)): pass   # untracked: the adapter writes untracked memory
                            elif names == {'_timer_setfn'} and i_ in (1, 2):
                                esc_add(v(r), 'osi-timer-cb:_timer_setfn'); content_escape(v(r), 'osi-timer-cb-content:_timer_setfn')
                                if any(isinstance(x, tuple) and x[0] == 'S' for x in v(r)):
                                    escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                            continue
                        if not (names <= OSI_NOWRITE):
                            # the adapter may write through a pointer argument (unknown length, no tracked values)
                            record_write(f, a, 'EXTW:' + '|'.join(sorted(names)), v(r), 0, None, frozenset({X}), 'osi ' + '|'.join(sorted(names)))
                        if retain:
                            esc_add(v(r), 'osi-slot:%s' % '|'.join(sorted(names)))
                            content_escape(v(r), 'osi-content:%s' % '|'.join(sorted(names)))
                        if any(isinstance(x, tuple) and x[0] == 'S' for x in v(r)):
                            escst = True
                            if retain: esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                    for r in CALLER: R[r] = frozenset({X})
                    # an allocation returns the new object or NULL (NUL: removed on the non-NULL edge of beqz/bnez)
                    for t in born:   # review 88: a type's allocation sizes (None: some birth has no constant size)
                        sz_ = frozenset(sizes) if (len(sizes) == len(v('a0')) and sizes) else None
                        nsz_ = None if (t in HSIZE and HSIZE[t] is None) or sz_ is None else (HSIZE.get(t, frozenset()) | sz_)
                        if t not in HSIZE or nsz_ != HSIZE[t]: HSIZE[t] = nsz_; bump(('FM', t))
                    R['a0'] = frozenset({('T', t, 0) for t in born} | ({NUL} if born else {X}) | realloc_old); R['a1'] = frozenset({X})
                    if chan is not None and chan[1] is not None: R['a0'] = chan[1]
                    succ = [nxt[a]]
                    if mn == 'jr': setRET(f, R['a0'], R['a1'] if A.exact_ret else None); succ = []   # pt-stack --osi-tail
                elif mn in ('jalr', 'jr') and prevcall:
                    name = symadd(prevcall[0])[0]; g = resolve(f.mem, name)
                    do_call([g] if g else [], None if g else name)
                    if mn == 'jr':
                        setRET(f, v('a0'), v('a1') if A.exact_ret else None); succ = []
                    else: succ = [nxt[a]]
                elif mn == 'jalr' and (len(o) == 1 or o[0] == 'ra'):
                    if (f.name, a) in INDAR:
                        # pt-stack --ind-arity: the reviewed callee type passes only the first n argument registers (the
                        # others are caller-saved: the call clobbers them, and the callee does not read them)
                        INDAR_USED.add((f.name, a))
                        for r in ARGS[INDAR[(f.name, a)]:]:
                            if r != jreg(o): setr(r, {X})
                    if CHN is not None:   # pt-channels
                        tg = CHN.resolve(f, v(jreg(o))); ires_note(tg); do_call(tg, None, True, ind_ext=ind_ext_of(tg, o)); succ = [nxt[a]]; tg = 'done'
                    else: tg = resolve_ind(v(o[-1])); ires_note(tg)
                    if tg == 'done': pass
                    elif isinstance(tg, tuple) and tg[0] == 'ext': do_call([], tg[1])
                    elif isinstance(tg, tuple) and tg[0] == 'exts': do_multi_ext(tg[1])
                    elif isinstance(tg, tuple): ind_unresolved(); do_call((INDIRECT, tg[1]), None, True)
                    elif tg is not None: do_call(tg, None)
                    else: ind_unresolved(); do_call(callees_indirect(), None, True, ind_ext=(not A.fnptr) and ind_may_ext(o[-1]))
                    succ = [nxt[a]]
                elif mn == 'jr':
                    # indirect jump: a jump table of this function (R_RISCV_32 to its labels), else an
                    # indirect tail call
                    jt_ = getattr(f, 'jt', None); sw_ = getattr(f, 'jr_switch', None)
                    if sw_ is not None and a in sw_: succ = sorted(t for t in jt_ if t in f.ins) if jt_ else sorted(f.ins)
                    elif jt_ and sw_ is None: succ = sorted(t for t in jt_ if t in f.ins)
                    else:
                        if (f.name, a) in INDAR:   # pt-stack --ind-arity (an indirect tail call)
                            INDAR_USED.add((f.name, a))
                            for r in ARGS[INDAR[(f.name, a)]:]:
                                if r != jreg(o): setr(r, {X})
                        if CHN is not None:   # pt-channels
                            tg = CHN.resolve(f, v(jreg(o))); ires_note(tg); do_call(tg, None, True, ind_ext=ind_ext_of(tg, o)); tg = 'done'
                        else: tg = resolve_ind(v(o[0])); ires_note(tg)
                        if tg == 'done': pass
                        elif isinstance(tg, tuple) and tg[0] == 'ext': do_call([], tg[1])
                        elif isinstance(tg, tuple) and tg[0] == 'exts': do_multi_ext(tg[1])
                        elif isinstance(tg, tuple): ind_unresolved(); do_call((INDIRECT, tg[1]), None, True)
                        elif tg is not None: do_call(tg, None)
                        else: ind_unresolved(); do_call(callees_indirect(), None, True, ind_ext=(not A.fnptr) and ind_may_ext(o[0]))
                        setRET(f, v('a0'), v('a1') if A.exact_ret else None); succ = []
                        # pt-types fix: a ROM body (load_rom/romview) has no relocations, so its jump tables are
                        # unknown (no .jt): an indirect jump may also go to any instruction of the function
                        if jt_ is None and sw_ is None: succ = sorted(f.ins)
                elif mn in ('j', 'jal') and (mn == 'j' or o[0] == 'zero' or len(o) == 1 and mn == 'j'):
                    tgt = int(o[-1], 16); jrel = [s for t, s in relnames if t in ('R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
                    g = resolve(f.mem, symadd(jrel[0])[0]) if jrel and not jrel[0].startswith('.L') else None
                    if g is not None and g is not f: do_call([g], None); setRET(f, v('a0'), v('a1') if A.exact_ret else None); succ = []
                    elif jrel and not jrel[0].startswith('.L') and g is None:
                        # pt-arity fix: a tail jump to an external returns the external's result
                        do_call([], symadd(jrel[0])[0]); setRET(f, R['a0'], R['a1'] if A.exact_ret else None); succ = []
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
                # (a `slli r,_,k` right before `srli/srai _,r,k` is a zero/sign extension of r's low bits, as zext.h is: it
                # extracts no upper part, so it does not trip the guard)
                ext_ = A.subword_store_scalar and mn in ('srli', 'srai') and len(o) == 3 and zext_pair(f, a, prv, o[1], o[2])
                if A.subword_store_scalar and mn in ('srli', 'srai', 'srl', 'sra') and len(o) > 1 and id(f) not in SHIFTPTR \
                        and not ext_ and any(isptr(x) for x in v(o[1])):
                    # pt-stack --subword-store-scalar guard (ruling 2026-12-22): this function shifts a value that may be a
                    # pointer, so its sub-word stores may write a pointer's bytes: they keep their values (rerun)
                    SHIFTPTR[id(f)] = '%s+0x%x' % (f.name, a); DIRTY.add(id(f)); changed[0] = True
                if mn == 'lui' and hi:
                    s_, k = symadd(hi[0]); setr(o[0], {('H',) + gkey(f.mem, s_, k)})
                elif mn in STORES:
                    val = v(o[0]); m = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]); off, b = int(m[1]), m[2]
                    bl_ = [x for x in val if isinstance(x, tuple) and x[0] == 'BL'] if mn in ('sb', 'sh') else []
                    if bl_:
                        # pt-stack: a sub-word store of a byte loaded from memory: the byte-copy guard (a block copy)
                        cont = set()
                        for x in bl_: dep(('BL', x[1:])); cont |= LOADC.get(x[1:], frozenset())
                        cont = frozenset(cont)
                        if cont:
                            sb_ = v(b)
                            if lo: s_, k = symadd(lo[0]); sb_ = frozenset({gatom(f.mem, s_, k)})
                            for x in absmap(sb_, 0 if lo else off):
                                # pt-stack --bytecopy-offsets: a byte at a known offset A of a global or plain heap object can
                                # only become part of the words that overlap it (keys A-3..A+width-1); elsewhere the object smears
                                if A.bytecopy_offsets and isinstance(x, tuple) and x[0] == 'G' and isinstance(x[2], int):
                                    A_ = x[2] + (0 if lo else off)
                                    for k in range(A_ - 3, A_ + STORES[mn]): setGM(x[1], k, cont)
                                elif (A.bytecopy_offsets and isinstance(x, tuple) and x[0] == 'T' and isinstance(x[2], int)
                                        and x[1] not in SUBRANGE and x[1] not in LAYOUT):
                                    A_ = x[2] + off
                                    for k in range(A_ - 3, A_ + STORES[mn]): setFM(x[1], k % STRIDE[x[1]] if x[1] in STRIDE else k, cont)
                                elif isinstance(x, tuple) and x[0] == 'T': smear('T', base_of(x[1]), cont)
                                elif isinstance(x, tuple) and x[0] == 'G': smear('G', x[1], cont)
                                elif isinstance(x, tuple) and x[0] == 'S':
                                    if x[1] is None: escst = True; esc_add(cont, 'bytecopy-to-stack')
                                    else:
                                        for k in range(x[1] + off - 3, x[1] + off + STORES[mn]): M[k] = join(M.get(k, frozenset({X})), cont | {X})
                                elif x == NUL or isnull(x): pass
                                else: esc_add(cont, 'bytecopy-to-untracked')
                    if A.subword_store_scalar and mn in ('sb', 'sh') and id(f) not in SHIFTPTR:
                        # pt-stack --subword-store-scalar: a byte or halfword store writes a scalar (the dual of the sub-word
                        # load rule); a function that shifts a possible pointer keeps its values (SHIFTPTR guard)
                        if any(isptr(x) for x in val): SUBWSITES.add('%s+0x%x' % (f.name, a))
                        val = frozenset({X})
                    base = v(b)
                    if lo:
                        # the address is symbol+addend; objdump also prints the addend as the displayed
                        # immediate, so the displayed offset is not added again
                        s_, k = symadd(lo[0]); base = frozenset({gatom(f.mem, s_, k)}); off = 0
                    base = absmap(base, off)
                    if any(isinstance(x, tuple) and x[0] == 'S' for x in val) and not all(isinstance(x, tuple) and x[0] == 'S' for x in base):
                        escst = True; esc_add(frozenset().union(*M.values()) if M else frozenset(), 'stack-escape')
                    # stored values keep pointers, NULL and small constants (li immediates); anything else is X
                    keep = lambda x: isptr(x) or x == NUL or (isinstance(x, tuple) and x[0] in ('C', 'Q', 'QB'))
                    val = frozenset(x for x in val if keep(x)) | ({X} if any(not keep(x) for x in val) else set())
                    record_write(f, a, mn, base, off, STORES[mn], val, mn + ' ' + ','.join(o))
                    for x in base:
                        if isinstance(x, tuple) and x[0] == 'T':
                            if mn == 'sw':
                                if x[2] is None:
                                    for kk in fm_keys(x[1]): setFM(base_of(x[1]), kk, val)
                                    smear('T', base_of(x[1]), val)
                                    WILD.add((f.mem, f.name, a, 'unknown-offset', x[1]))
                                else: setFM(x[1], (x[2] + off) % STRIDE[x[1]] if x[1] in STRIDE else x[2] + off, val)
                        elif isinstance(x, tuple) and x[0] == 'G':
                            if mn == 'sw' and isE(x[2]):
                                for o_ in eoffs(x[2]): setGM(x[1], o_ + off, val)   # pt-index: a weak update of each element
                            elif mn == 'sw': setGM(x[1], None if x[2] is None else x[2] + off, val)
                            if mn == 'sw' and x[2] is None: smear('G', x[1], val)
                        elif isinstance(x, tuple) and x[0] == 'S':
                            if mn == 'sw' and x[1] is not None:
                                M[x[1] + off] = val
                                if escst: esc_add(val, 'spill-to-escaped-stack')
                            elif mn == 'sw': esc_add(val, 'stack-unknown-slot')
                        elif x == NUL or isnull(x): pass   # NULL + off (A-NULL): no object memory there
                        else:
                            if tracked(val): WILD.add((f.mem, f.name, a, 'tracked-through-X', mn)); esc_add(val, 'store-through-untracked')
                            elif CHN is not None: CHN.note_escape(val, 'store-through-untracked')   # pt-channels: function atoms
                            elif A.fnptr and any(isinstance(y, tuple) and y[0] == 'G' for y in val): esc_add(val, 'store-through-untracked')
                    succ = [nxt[a]]
                elif mn in LOADS:
                    m = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1]); off, b = int(m[1]), m[2]; base = v(b)
                    if lo:
                        # the address is symbol+addend; objdump also prints the addend as the displayed
                        # immediate, so the displayed offset is not added again
                        s_, k = symadd(lo[0]); base = frozenset({gatom(f.mem, s_, k)}); off = 0
                    base = absmap(base, off)
                    out = set()
                    for x in base:
                        if isinstance(x, tuple) and x[0] == 'S':
                            if LOADS[mn] != 4: out.add(X)
                            elif x[1] is None: dep(('ESC',)); out |= set().union(*M.values()) if M else set(); out |= {X} | EV()
                            else:
                                out |= M.get(x[1] + off, frozenset({X}))
                                if escst: dep(('ESC',)); out |= EV()
                        elif isnull(x): pass
                        else: out |= loadfield(frozenset({x}), off, LOADS[mn])
                    # pt-index: a zero-extending byte or halfword load is a value below 256 or 65536 (no pointer)
                    if A.index and out and mn in ('lbu', 'lhu'): out = {mkR(0, 255 if mn == 'lbu' else 65535, 1)}
                    if LOADS[mn] < 4 and any(not isnull(x) and x != NUL for x in base):
                        # pt-stack soundness fix (ruling 2026-12-22): a sub-word load is a scalar, but the byte may be stored
                        # again (a byte-copy loop): it carries a tag ('BL', load site), whose LOADC entry holds what the
                        # loaded object may contain; a sub-word store of a tagged value is a block copy of that content
                        out = set(out) | {('BL', id(f), a)}
                        cont = set()
                        for x in base:
                            # a byte at a known offset belongs to the words that overlap it (keys A-3..A); else the whole object
                            if isinstance(x, tuple) and x[0] == 'T' and x[2] is not None and x[1] not in STRIDE and x[1] not in SUBRANGE and x[1] not in LAYOUT:
                                dep(('ESC',)); dep(('FM', x[1])); A_ = x[2] + off
                                cont |= set().union(*[vv for k_, vv in FM[x[1]].items() if k_ is None or A_ - 3 <= k_ <= A_]) if FM[x[1]] else set()
                                cont |= SMEAR[('T', base_of(x[1]))]
                                if any(y[1] == x[1] or base_of(y[1]) == base_of(x[1]) for y in ESC): cont |= set(EV())
                            elif isinstance(x, tuple) and x[0] == 'T':
                                dep(('ESC',)); cont |= fm_union(x[1]) | SMEAR[('T', base_of(x[1]))]
                                if any(y[1] == x[1] or base_of(y[1]) == base_of(x[1]) for y in ESC): cont |= set(EV())
                            elif isinstance(x, tuple) and x[0] == 'G' and isinstance(x[2], int) and scal_range(x[1], x[2] + off, x[2] + off + LOADS[mn]): pass
                            elif isinstance(x, tuple) and x[0] == 'G' and isinstance(x[2], int):
                                dep(('GM', x[1])); A_ = x[2] + off
                                cont |= set().union(*[vv for k_, vv in GM[x[1]].items() if k_ is None or (isinstance(k_, int) and A_ - 3 <= k_ <= A_)]) if GM[x[1]] else set()
                                cont |= SMEAR[('G', x[1])]
                                if A.fnptr and x[1] in GESC: dep(('GESC',)); cont |= {X} | EV()
                            elif isinstance(x, tuple) and x[0] == 'G':
                                dep(('GM', x[1])); cont |= set().union(*GM[x[1]].values()) if GM[x[1]] else set(); cont |= SMEAR[('G', x[1])]
                                if A.fnptr and x[1] in GESC: dep(('GESC',)); cont |= {X} | EV()
                            elif isinstance(x, tuple) and x[0] == 'S' and x[1] is not None:
                                A_ = x[1] + off; cont |= set().union(*[vv for k_, vv in M.items() if A_ - 3 <= k_ <= A_]) if M else set()
                            elif isinstance(x, tuple) and x[0] == 'S': cont |= set().union(*M.values()) if M else set()
                            else: dep(('ESC',)); cont |= {X} | EV()
                        cont = frozenset(y for y in cont if isptr(y))
                        k_ = (id(f), a); nc_ = LOADC.get(k_, frozenset()) | cont
                        if nc_ != LOADC.get(k_): LOADC[k_] = nc_; bump(('BL', k_))
                    setr(o[0], out); succ = [nxt[a]]
                elif mn in ('addi', 'mv') and lo:
                    s_, k = symadd(lo[0]); setr(o[0], {gatom(f.mem, s_, k)}); succ = [nxt[a]]
                elif mn == 'li' and len(o) == 2 and re.fullmatch(r'-?\d+', o[1]):
                    setr(o[0], {('C', int(o[1]))}); succ = [nxt[a]]
                elif mn == 'mv':
                    setr(o[0], v(o[1])); succ = [nxt[a]]
                elif mn == 'addi':
                    r_ = shift(v(o[1]), int(o[2]))
                    if A.bl_arith_clears and int(o[2]) % 256 != 0:
                        # pt-getie --bl-arith-clears: a loaded byte or halfword plus a non-zero constant is no longer the
                        # memory's bytes: the byte-copy tag (BL) is dropped, so a later sub-word store of it is a scalar
                        # store, not a block copy (an addi of 0 is a move and keeps the tag)
                        # (bottom stays bottom: an operand not reached yet gives no value, as for the other transfers)
                        nr_ = frozenset(x for x in r_ if not (isinstance(x, tuple) and x[0] == 'BL'))
                        r_ = nr_ if (nr_ or not r_) else frozenset({X})
                    setr(o[0], r_); succ = [nxt[a]]
                elif A.index and mn == 'add' and len(EDG.get(a, ())) > 1 and (ixv := idx_split(o)) is not None:
                    setr(o[0], ixv); succ = [nxt[a]]   # pt-index: an add at a join point, once per incoming edge
                elif A.index and mn == 'zext.b' and len(o) == 2 and (ixv := idx_op('andi', [o[0], o[1], '255'], v)) is not None:
                    setr(o[0], ixv | {x for x in v(o[1]) if isinstance(x, tuple) and x[0] == 'BL'}); succ = [nxt[a]]   # pt-stack: zext.b is andi 255 (0..255, as for andi)
                elif A.index and mn in ('andi', 'slli', 'srli', 'mul', 'add') and (ixv := idx_op(mn, o, v)) is not None:
                    # pt-stack: a masked byte (andi) is still that byte (byte-copy guard tag)
                    setr(o[0], ixv | ({x for x in v(o[1]) if isinstance(x, tuple) and x[0] == 'BL'} if mn == 'andi' else set())); succ = [nxt[a]]   # pt-index: ranges and element offsets
                elif mn in ('add', 'sub', 'or', 'xor', 'and'):
                    l1, l2 = v(o[1]), v(o[2]); ptr = {x for x in l1 | l2 if isptr(x)}
                    setr(o[0], (unknown_off(frozenset(ptr)) | {X}) if ptr else {X}); succ = [nxt[a]]
                elif A.fnptr and mn == 'lui' and len(o) == 2 and re.fullmatch(r'0x[0-9a-f]+|\d+', o[1]):
                    # pt-types --fnptr: an absolute address (no relocation; ROM bodies keep callee-saved bases
                    # across labels, which load_rom's per-label lui tracking drops)
                    setr(o[0], {('A', (int(o[1], 0) << 12) & 0xffffffff)}); succ = [nxt[a]]
                elif mn in CMP or mn in ('li', 'lui', 'auipc'):
                    if o and o[0]: setr(o[0], {X})
                    succ = [nxt[a]]
                else:
                    if o and re.fullmatch(r'[a-z][a-z0-9]*', o[0]) and mn not in ('fence', 'nop', 'ecall', 'ebreak', 'csrw', 'csrs', 'csrc'):
                        srcs = set().union(*[v(r) for r in o[1:] if re.fullmatch(r'[a-z][a-z0-9]*', r)]) if len(o) > 1 else set()
                        ptr = {x for x in srcs if isptr(x)}
                        bl_ = {x for x in srcs if isinstance(x, tuple) and x[0] == 'BL'} if mn in ('andi', 'zext.b', 'zext.h') else set()   # pt-stack
                        setr(o[0], ((unknown_off(frozenset(ptr)) | {X}) if ptr else {X}) | bl_)
                    succ = [nxt[a]]
            ns = (R, M, escst); nsnn = None
            if mn in ('beqz', 'bnez') and NUL in R.get(o[0], ()):
                R2 = dict(R); R2[o[0]] = R[o[0]] - {NUL}; nsnn = (R2, M, escst)
            # pt-getie --null-edges: on the edge where beqz/bnez found r == 0, r holds exactly 0 (its pointer atoms are
            # dropped; byte tags kept, as for the --index edge narrowing)
            nsz = None
            if A.null_edges and mn in ('beqz', 'bnez') and o[0] != 'zero':
                R4 = dict(R); R4[o[0]] = frozenset({('C', 0)}) | frozenset(x for x in R.get(o[0], ()) if isinstance(x, tuple) and x[0] == 'BL')
                nsz = (R4, M, escst)
            # pt-index: a compare against a constant narrows the compared register on each edge
            edge_ov = {}
            if A.index and mn in CBR and len(succ) == 2 and succ[0] != succ[1]:
                rel = cbr_norm(mn, o)
                if rel is not None:
                    for t_, rl_ in ((int(o[-1], 16), rel), (nxt[a], (CBRNEG[rel[0]],) + rel[1:])):
                        ov = cbr_refine(rl_, v)
                        if ov: edge_ov[t_] = ov
                    # pt-ppbases --count-loops: the back edge of a unit-step counting loop keeps r in [0, K-1]
                    H_ = int(o[-1], 16)
                    if A.count_loops and mn == 'bne' and H_ <= a and H_ in f.ins:
                        for r_, k_ in ((o[0], o[1]), (o[1], o[0])):
                            cs_ = {sc(y) for y in v(k_)}
                            if len(cs_) != 1 or None in cs_: continue
                            K_ = next(iter(cs_))
                            if K_[1] != K_[2] or K_[1] < 1 or not count_loop(f, H_, a, r_): continue
                            outs_ = [st[0].get(r_, frozenset()) for src_, st in EDG.get(H_, {}).items() if src_ is None or not (H_ <= src_ <= a)]
                            if outs_ and all(pure(w_) and all(sc(y)[2] is not None and sc(y)[2] <= K_[1] - 1 for y in w_) for w_ in outs_):
                                # the invariant holds at H itself: clamp the joined header state (below), so the
                                # back-edge widening at H can not push r past K - 1
                                CLAMPH[(id(f), H_)] = (r_, K_[1], a)
                                CLOOPHIT.add((f.name, hex(a), r_, K_[1]))
                            else: CLAMPH.pop((id(f), H_), None)
            if A.ptr_ne_refine and mn in ('bne', 'beq') and len(o) == 3 and len(succ) == 2 and succ[0] != succ[1]:
                # pt-wpafuncs --ptr-ne-refine: p != q on the edge where the compared values differ (bne taken, beq not
                # taken). A ('G', sym, k) atom with an integer k names one address (a global is one object), so a p
                # that differs from a q holding only that atom does not hold it. Applied to the state the edge carries
                # (after any --index refinement of the same edge)
                tne_ = int(o[-1], 16) if mn == 'bne' else nxt[a]
                for p_, q_ in ((o[0], o[1]), (o[1], o[0])):
                    if 'zero' in (p_, q_): continue
                    qv_ = v(q_)
                    if len(qv_) != 1: continue
                    for y_ in sorted(qv_, key=repr):
                        if not (isinstance(y_, tuple) and y_[0] == 'G' and type(y_[2]) is int and not y_[1].startswith('@')): continue   # '@cb:' tables may be re-allocated
                        if y_[0] == 'G' and y_[1] not in PNE_SECS: continue   # review 96: member-section keys only, no ROM names
                        pv_ = edge_ov.get(tne_, {}).get(p_, v(p_))
                        if y_ in pv_ and len(pv_) > 1:
                            edge_ov.setdefault(tne_, {})[p_] = frozenset(pv_ - {y_})
                            PTRNE.add((f.name, a, p_, q_, '%s+%d' % (y_[1], y_[2])))
            for t in succ:
                if t is None or t not in f.ins: continue
                st_ = ns
                if nsnn is not None and ((mn == 'beqz' and t == nxt[a] and t != int(o[-1], 16)) or (mn == 'bnez' and t == int(o[-1], 16) and t != nxt[a])): st_ = nsnn
                if nsz is not None and ((mn == 'beqz' and t == int(o[-1], 16) and t != nxt[a]) or (mn == 'bnez' and t == nxt[a] and t != int(o[-1], 16))): st_ = nsz
                if t in edge_ov:
                    R3 = dict(st_[0])
                    for r_, nv_ in edge_ov[t].items():
                        if st_ is nsz and r_ == o[0]: continue   # pt-getie --null-edges: already exact
                        if st_ is nsnn and r_ == o[0]: nv_ = (nv_ - {NUL}) or R3.get(r_, nv_)   # keep the non-NULL edge's removal
                        R3[r_] = nv_ | frozenset(x for x in st_[0].get(r_, ()) if isinstance(x, tuple) and x[0] == 'BL')   # pt-stack: keep byte tags
                    st_ = (R3, st_[1], st_[2])
                WR[0] = t <= a
                if A.index: EDG.setdefault(t, {})[a] = st_   # pt-index: the latest state on each edge (idx_split)
                old = IN.get(t); new = st_ if old is None else jn(old, st_)
                WR[0] = True
                if A.count_loops and (id(f), t) in CLAMPH:   # pt-ppbases: r in [0, K-1] at a counting loop's header
                    r_, K_, B_ = CLAMPH[(id(f), t)]
                    outs_ = [e_[0].get(r_, frozenset()) for src_, e_ in EDG.get(t, {}).items() if src_ is None or not (t <= src_ <= B_)]
                    if outs_ and all(pure(w_) and all(sc(y)[2] is not None and sc(y)[2] <= K_ - 1 for y in w_) for w_ in outs_):
                        cl_ = rbound(new[0].get(r_, frozenset()), 0, K_ - 1)
                        if cl_ != new[0].get(r_): R4 = dict(new[0]); R4[r_] = cl_; new = (R4, new[1], new[2])
                        if old is not None and new == old: new = old
                if old is None or new is not old:
                    IN[t] = new
                    if t not in inq: heapq.heappush(work, t); inq.add(t)
    if A.channels:
        import types, channels
        CHN = channels.Channels(types.SimpleNamespace(
            funcs=funcs, canon=canon, resolve=resolve, symadd=symadd, sh=sh, READELF=READELF, LOADS=LOADS, STORES=STORES,
            entry_names=ENTRY, retkind=RETKIND, rom_names=rom_names, extern_entry=set(A.extern_entry), INDIRECT=INDIRECT, bump=bump, dep=dep,
            DIRTY=DIRTY, changed=changed, PARAM=PARAM, PARAM_IND=PARAM_IND, join=join, esc_add=esc_add, ESC=ESC, unk=unk,
            loadfield=loadfield, record_write=record_write, fm_keys=fm_keys, setFM=setFM, setGM=setGM, smear=smear,
            base_of=base_of, STRIDE=STRIDE, CURLOC=CURLOC, objs=A.objs, OBJDUMP=OBJDUMP, rom_data_ld=A.rom_data_ld, GM=GM, FM=FM, SMEAR=SMEAR,
            dispatch=A.dispatch, ctx_guard=A.ctx_guard))
        for p in A.objs: CHN.seed_data(p, setGM, gatom)
    if A.fnptr:
        # pt-types --fnptr: initial contents. Every R_RISCV_32 data relocation is a pointer the word holds
        # before any store (function tables, callback structs); the load model otherwise only sees stores.
        for p in A.objs:
            cur_ = None
            for l in sh(READELF, '-rW', p).splitlines():
                m_ = re.match(r"Relocation section '\.rela(\S+)'", l)
                if m_: cur_ = m_[1]; continue
                q = l.split()
                if cur_ and len(q) >= 5 and q[2] == 'R_RISCV_32':
                    add_ = int(q[6], 16) * (1 if q[5] == '+' else -1) if len(q) > 6 else 0
                    sec_, base_ = canon(p, cur_, int(q[0], 16))
                    GM[sec_][base_] = join(GM[sec_][base_], frozenset({gatom(p, q[4], add_)}))
        if CBT is not None:
            # pt-stack --cb-tables: each outside table is the pseudo-global '@cb:NAME'; a census-listed slot holds the address
            # of its ESP-IDF function (an undefined symbol, so a call through it is a call to that external), others read X
            for t_ in CBT['tables']:
                hs_, ho_ = t_['holder'].rsplit(':', 1); hk_ = canon(None, hs_, int(ho_))
                # null_in_default_config: the only non-NULL writers (disabled_writers) are reachable only under a non-default
                # Kconfig option (a ruling names it): in the default configuration the holder stays NULL
                nd_ = bool(t_.get('null_in_default_config'))
                assert not nd_ or not t_['slots'], ('null_in_default_config tables have no slots', t_['name'])
                CBHOLD[hk_] = (t_['name'], set(t_['writers']) | set(t_.get('disabled_writers', [])), None if nd_ else '@cb:' + t_['name'],
                               bool(t_.get('smear_census')))
                for so_, fn_ in t_['slots'].items():
                    assert fn_ is None or (fn_ in EXT and fn_ not in GDEF), ('--cb-tables slot function', fn_)
                    GM['@cb:' + t_['name']][int(so_)] = frozenset({('C', 0)} if fn_ is None else {('G', fn_, 0)})
        # globals that code outside the analysed set names (entry refs, ROM linker scripts) are escaped:
        # outside code may read the pointers they hold and call the functions they point to
        # ROM-script data names escape only in a flash-only run: with --rom-elf the ROM code retail runs is the
        # analysed closure (the eb lane's ROM-closure assumption), and other ROM code does not run
        named = (ENTRY_REFS or set()) | (rom_names if not (A.rom_elf or A.rom) else set())
        used_ = {symadd(s_)[0] for f in funcs for ins in f.ins.values() for t_, s_ in ins['rel']}
        for nm_ in sorted(named):
            k_ = canon(None, nm_, 0)
            if (nm_ in GDEF or nm_ in used_) and k_ not in FNKEY and not byname.get((None, nm_)):
                CURLOC[0] = ('named-global', nm_); g_escape(frozenset({('G',) + k_}), 'named-global')
        CURLOC[0] = None
    if A.rom_init:
        # pt-ppbases --rom-init: a linker-script name in the ROM's read-only data holds what the mask ROM holds there:
        # NULL, a ROM data object (by the ROM's own names), or else an unknown value
        print('# rom-init: %d zeroed ranges, %d read-only names' % (len(ROMINIT['ZERO']), len(ROMINIT['RO'])), file=sys.stderr)
        for nm_, (a_, w_) in sorted(ROMINIT['RO'].items()):
            if w_ == 0: v_ = ('C', 0)
            elif 0x3fc80000 <= w_ < 0x3fce0000 and ROMDNAME[0]: v_ = gatom('ROM', *ROMDNAME[0](w_))
            else: v_ = X
            k_ = canon(None, nm_, 0)
            GM[k_[0]][k_[1]] = join(GM[k_[0]][k_[1]], frozenset({v_}))
            print('# rom-init RO %s @%#x = %#x -> %s' % (nm_, a_, w_, v_), file=sys.stderr)
    if A.stack_summaries:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import stackuse
        t0_ = time.time()
        FNID = {(f.mem.split('/')[-1], f.name, f.lo): f for f in funcs}
        seeds = {}
        if A.stack_ires and os.path.exists(A.stack_ires):
            # pt-stack: resolutions an earlier run found (each is below this run's fixpoint value, so seeding is sound)
            for k_, r_ in json.load(open(A.stack_ires)).items():
                m_, n_, lo_, a_ = k_.split('|'); g_ = FNID.get((m_, n_, int(lo_)))
                if g_ is None: continue
                if r_ == 'TOP': val = stackuse.TOP
                elif r_[0] == 'fns':
                    gs = [FNID.get((x[0], x[1], x[2])) for x in r_[1]]
                    val = stackuse.TOP if any(x is None for x in gs) else ('fns', frozenset(gs))
                elif r_[0] == 'ext': val = ('ext', r_[1])
                else: val = ('osi', r_[1], frozenset(r_[2]))
                seeds[(id(g_), int(a_))] = val
        A1F = None
        if A.a1_live:
            # pt-getie --a1-live: functions whose return may be read by code outside the analysed set: entries (not
            # declared void/scalar: A-PROTO), address-taken functions, ROM bodies and ROM-script names
            A1F = {id(f) for f in funcs if (id(f) in entry_ext and f.name not in ENTRY_VOID) or id(f) in taken
                   or f.mem == 'ROM' or f.name in rom_names or f.name in A.extern_entry}
        SU = stackuse.Summaries(funcs, resolve, symadd, EXT, COPY, ZERO, CHARW, NOESC, log=lambda m: print(m, file=sys.stderr),
                                track=bool(A.fnptr or A.channels), seeds=seeds, subword_scalar=A.stack_subword_scalar, event_copy=A.osi_event_copy, ind_arity=INDAR,
                                a1_forced=A1F, quiet_frame=A.su_quiet_frame,
                                queue_items={(k_.rsplit('+', 1)[0], int(k_.rsplit('+', 1)[1], 16)): e_ for k_, e_ in QITEMS.items()} if QITEMS else None,
                                copy_bounds={(k_.rsplit('+', 1)[0], int(k_.rsplit('+', 1)[1], 16)): v_ for k_, v_ in COPYB.items()} if A.su_copy_bounds else None)
        print('# stackuse: %d indirect-call resolutions seeded' % len(seeds), file=sys.stderr)
        np_ = sum(1 for f in funcs for u in SU[id(f)] if u.plain())
        print('# stackuse: %.1fs, %d of %d (function, register) summaries plain' % (time.time() - t0_, np_, 8 * len(funcs)), file=sys.stderr)
    if A.scalar_rodata_strings:
        # pt-stack: a mergeable string section (SHF_MERGE|SHF_STRINGS) with no relocation against its contents holds only
        # characters; no instruction may write it (no writer is listed: any exact-offset write through an object-only base
        # voids it, aliased writes are counted)
        for p in A.objs:
            relsec = set(); secs = {}
            for l in sh(READELF, '-SW', p).splitlines():
                m = re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+[0-9a-f]+\s+[0-9a-f]+\s+([0-9a-f]+)\s+\S+\s+([A-Za-z]*)', l)
                if not m: continue
                if m[2] == 'RELA': relsec.add(m[1][len('.rela'):])
                elif m[2] == 'PROGBITS' and 'M' in m[4] and 'S' in m[4]: secs[m[1]] = int(m[3], 16)
            for sn, sz in secs.items():
                if sn in relsec: continue
                k_ = '%s:%s' % (p.split('/')[-1], sn); GSIZE.setdefault(k_, sz)
                SCALOBJ.setdefault(k_, []).append((0, sz, set(), '@rodata-str'))
    if A.scalar_objects:
        so_ = json.load(open(A.scalar_objects)); assert so_.get('schema') == 'scalar-objects/1', 'scalar-objects schema'
        for ob_ in so_['objects']:
            sec_, base_ = canon(None, ob_['sym'], 0)
            # writers by name, or by sha256 of the name (names that tracked text must not carry)
            import hashlib
            wr_ = set(ob_.get('writers', [])) | {f.name for f in funcs if hashlib.sha256(f.name.encode()).hexdigest() in set(ob_.get('writers_sha256', []))}
            for l_, h_ in ob_['ranges']: SCALOBJ.setdefault(sec_, []).append((base_ + l_, base_ + h_, wr_, ob_['sym']))
    it = 0
    DIRTY.update(id(f) for f in funcs)
    while DIRTY:
        changed[0] = False; it += 1
        todo = [f for f in funcs if id(f) in DIRTY]; DIRTY.clear()
        for f in todo:
            for k in list(RDEPS):
                RDEPS[k].discard(id(f))
            CUR[0] = id(f); t0 = time.time(); g0_ = id(f) in SHIFTPTR; run_fn(f)
            if not g0_ and id(f) in SHIFTPTR: run_fn(f)   # pt-stack: the sub-word store guard fired during this run
            CUR[0] = None
            dt = time.time() - t0
            if DEBUG == 'progress' and dt > 2: print('PROGRESS slow function', f.name, '%.1fs' % dt, len(f.ins), file=sys.stderr)
        print('# pass %d: ESC %d, writes %d' % (it, len(ESC), len(WRITES)), file=sys.stderr)
        if A.max_passes and it >= A.max_passes and DIRTY:
            print('## NOT CONVERGED: stopped after %d passes with %d functions still dirty; every count below is a lower bound' % (it, len(DIRTY)))
            break
        if it > 400: raise SystemExit('no global convergence')
    # n80-proofs2: the merged writes are rendered only when something prints them (--field, --gfield,
    # --writes-out). Rendering every write's value set as strings exhausted memory after the fixpoint on
    # the libnet80211+libpp(+libmesh) runs, before the slot and context tables were written.
    if A.field or A.gfield or A.writes_out:
        for k_, val in MERGED.items():
            (WRITES if k_[0] == 'T' else GWRITES).append(k_[1:8] + (tuple(sorted(map(str, val))), k_[8]))
    MERGED.clear()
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
    for spec in A.gfield:
        sym, off, size = spec.split(':'); off, size = int(off), int(size)
        key, base = canon(None, sym, 0)
        print('## GFIELD %s (%s+%d) +%d..+%d' % (sym, key, base, off, off + size - 1))
        for w in sorted(GWRITES, key=str):
            mem, fn, a, kind, wk, wo, width, val, txt = w
            if wk != key: continue
            lo_ = base + off
            if isE(wo):
                # pt-index: an element-set write overlaps the field when one of its elements does
                if width is None or any(o_ < lo_ + size and lo_ < o_ + width for o_ in eoffs(wo)):
                    print('GWRITE\t%s\t%s+0x%x\t%s\toff=E%d..%d/%d\twidth=%s\tvalue=%s' % (mem.split('/')[-1], fn, a, txt, wo[1] - base, wo[2] - base, wo[3], width, '|'.join(val)))
            elif wo is None or width is None or (wo < lo_ + size and lo_ < wo + width):
                print('GWRITE\t%s\t%s+0x%x\t%s\toff=%s\twidth=%s\tvalue=%s' % (mem.split('/')[-1], fn, a, txt, None if wo is None else wo - base, width, '|'.join(val)))
    if ROOTS_ONLY: print('## ROOTS ONLY (PTSTO_ROOTS=1): escapes are not fed back; ESCAPE lines are root escapes; not evidence')
    if A.diag_no_cascade: print('## DIAGNOSTIC --diag-no-cascade: unsound, root escapes only; not evidence')
    if A.index and TIDX_ALL: print('## DIAGNOSTIC --tidx-sites all: A-TIDX applied at every table site without a proof; not evidence')
    print('## ESC (tracked atoms that reached untracked memory):', sorted(map(str, ESC)))
    for why in sorted(ESCAPES): print('ESCAPE\t%s\t%s\t%s' % (why, sorted(map(str, ESCAPES[why])), sorted(ESCSITES[why])[:None if ROOTS_ONLY else 20]))
    for w in sorted(WILD, key=str): print('WILD\t%s' % (w,))
    for (ty, why), sites in sorted(ESCTYPESITES.items(), key=str):
        for st in sorted(sites, key=str): print('ESCSITE\t%s\t%s\t%s' % (ty, why, '%s+%s' % st if st else '?'), file=sys.stderr)
    if QITEMS is not None:
        for k_ in sorted(QITEMS): print('QUEUEITEMS\t%s\t%d\t%s' % (k_, QITEMS[k_]['size'], 'used' if k_ in QIT_USED else 'unused'))
    if EVT is not None:
        print('## EVTYPES %s: typed payload reads at %d sites: %s' % (EVT['wrapper'], len(EVT_USED), ' '.join(sorted(EVT_USED))))
    if A.const_add:
        print('## CONSTADD %d exact shifts in bounds; %d fallbacks (out of bounds, unknown size, stack or unknown offset) at %d sites: %s' % (
            CADD[0], CADD[1], len(CADDOOB), ' '.join(sorted(CADDOOB)[:40])))
    if A.subword_store_scalar:
        print('## SUBWORD %d scalarised sub-word stores of possible pointers; %d functions guarded' % (len(SUBWSITES), len(SHIFTPTR)))
        for fid_, st_ in sorted(SHIFTPTR.items(), key=lambda t: t[1]): print('SUBWGUARD\t%s' % st_)
    strs_ = [sec_ for sec_, rs_ in SCALOBJ.items() if rs_[0][3] == '@rodata-str']
    if strs_:
        print('SCALAROBJ\t@rodata-str\t%d sections\t%d void%s\tunknown-offset or aliased writes: %d' % (len(strs_), sum(1 for x in strs_ if x in SCALBAD),
              ''.join(' (%s: %s)' % (x, SCALBAD[x]) for x in sorted(strs_) if x in SCALBAD), len(SCALUNK['@rodata-str'])))
    for sec_, rs_ in sorted(SCALOBJ.items()):
        nm_ = rs_[0][3]
        if nm_ == '@rodata-str': continue
        print('SCALAROBJ\t%s\t%s\t%s\tunknown-offset or aliased writes outside the census list: %d' % (nm_, ','.join('%d..%d' % (l, h) for l, h, _, _ in rs_),
              ('void:written by ' + SCALBAD[sec_]) if sec_ in SCALBAD else 'applied', len(SCALUNK[nm_])))
    for hk_, (tn_, wr_, _, _) in sorted(CBHOLD.items(), key=str):
        print('CBTABLE\t%s\t%s+%d\t%s' % (tn_, hk_[0], hk_[1], ('void:written by ' + CBBAD[hk_]) if hk_ in CBBAD else 'applied'))
    if A.ptr_ne_refine:
        print('## PTRNE %d sites' % len({(x[0], x[1]) for x in PTRNE}))
        for fn_, a_, p_, q_, y_ in sorted(PTRNE): print('PTRNE\t%s+0x%x\tp=%s\tq=%s\tremoved=%s' % (fn_, a_, p_, q_, y_))
    if A.ind_multi_ext:
        print('## MULTIEXT %d sites' % len(MULTIEXT))
        for fn_, a_, ns_ in sorted(MULTIEXT): print('MULTIEXT\t%s+0x%x\t%s' % (fn_, a_, ','.join(ns_)))
    if A.range_copies_heap:
        print('## RCHEAP %d heap copies written by range' % len(RCHEAP))
        for k_ in sorted(RCHEAP): print('RCHEAP\t%s+0x%x\tlen %d\toff %d\tsize %d' % ((k_[0], k_[1]) + RCHEAP[k_]))
    if COPYB is not None:
        if SU is not None and A.su_copy_bounds: COPYB_USED.update('%s+0x%x' % k_ for k_ in SU.cb_used)   # pt-getie: used by the summaries
        for k_ in sorted(COPYB): print('COPYBOUND\t%s\t%d\t%s' % (k_, COPYB[k_], 'used' if k_ in COPYB_USED else 'unused'))
    for k_ in sorted(INDAR): print('INDARITY\t%s+0x%x\t%d\t%s' % (k_[0], k_[1], INDAR[k_], 'used' if k_ in INDAR_USED else 'unused'))
    for site in sorted(TIDXSITES):
        for tb, st in sorted(TIDXSITES[site]): print('TIDX\t%s\t%s\t%s' % (site, tb, st))
    if SU is not None and A.stack_ires:
        out_ = {}
        for (fid, a_), r_ in SU.IRES.items():
            g_ = FNBYID[fid]; k_ = '%s|%s|%d|%d' % (g_.mem.split('/')[-1], g_.name, g_.lo, a_)
            if r_ == stackuse.TOP: out_[k_] = 'TOP'
            elif r_[0] == 'fns': out_[k_] = ['fns', sorted([x.mem.split('/')[-1], x.name, x.lo] for x in r_[1])]
            elif r_[0] == 'ext': out_[k_] = ['ext', r_[1]]
            else: out_[k_] = ['osi', r_[1], sorted(r_[2])]
        json.dump(out_, open(A.stack_ires, 'w'), indent=0, sort_keys=True)
        print('# stackuse: %d indirect-call resolutions written to %s' % (len(out_), A.stack_ires), file=sys.stderr)
    for site in sorted(STACKSITES):
        for nm_, vd in sorted(STACKSITES[site]): print('STACK\t%s+0x%x\t%s\t%s' % (site[0], site[1], nm_, vd))
    for fn_, a_, r_, k_ in sorted(CLOOPHIT): print('CLOOP\t%s+%s\t%s\t%d' % (fn_, a_, r_, k_))   # pt-ppbases --count-loops
    for site in sorted(ASUBSITES):
        for sub, ok in sorted(ASUBSITES[site]): print('ASUB\t%s\t%s\t%s' % (site, sub, 'applied' if ok else 'refused'))
    for k in sorted(TRACE, key=str):
        print('TRACE\t%s\t%s+0x%x\t%s\t%s\t%s' % (k[0], k[1], k[2], k[3], k[4], '|'.join(sorted(map(str, TRACE[k])))))
    if CHN is not None:
        for l in CHN.report(funcs, entry_ext, taken, A.contexts_out): print(l)
        for l in CHN.slots(A.slots_out): print(l)
    if A.writes_out:
        json.dump(dict(writes=[[w[0].split('/')[-1], w[1], w[2], w[3], w[4], w[5], w[6], list(w[7]), w[8]] for w in sorted(WRITES, key=str)],
                       esc=sorted(map(str, ESC)), layout={k: v for k, v in LAYOUT.items()}, subrange=SUBRANGE),
                  open(A.writes_out, 'w'), indent=0)
    if A.dump:
        json.dump({t: {str(k): sorted(map(str, v)) for k, v in m.items()} for t, m in FM.items()}, open(A.dump, 'w'), indent=1)

if __name__ == '__main__':
    main()
