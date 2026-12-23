#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Slot census of a callback table held in a global's field (pt-wpafuncs; derived from lemma-Q fieldflow.py).

For each function of `objdump -dr --no-show-raw-insn` listings, a forward may-dataflow over its control-flow
graph (both arms of every branch, in-function jumps, joins by union, stack spills and reloads) tracks:

  G(off)   the global's address + off: `lui`/`auipc` with a HI20/PCREL_HI20 relocation naming the global
           (or an alias such as a section anchor of the defining object, written MEMBER:NAME so that it
           applies only inside that archive member), completed by `addi` with the LO12_I relocation, moved
           by `mv`/`addi`; loads/stores with a LO12 relocation address it directly
  T(off)   the table pointer + off: a word load from G(HOLDER)
  U        a word load from G at an unknown (widened) offset, which may read the holder (upper bound only)
  F(slot)  a word loaded from T(slot): the slot's function pointer

Reported (one row per site; `--json` writes every row):

  SLOT_LOAD     a load through T: the slot offset (or None: unknown)
  SLOT_CALL     a `jalr` (call) whose target holds F tags: the slots called
  SLOT_TAIL     a `jr` (no call relocation) whose target holds F tags
  MAYBE_SLOT    a load through U (upper-bound rows; see above)
  TABLE_STORE   a store through T (code writing into the table)
  HOLDER_LOAD   a word load of G(HOLDER)
  HOLDER_STORE  a store overlapping [HOLDER, HOLDER+4)
  T_ESCAPE_MEM  T stored to non-stack memory (a copy of the table pointer that later loads may use)
  T_ESCAPE_ARG  T passed to an indirect call; T_UNRESOLVED_CALLEE: to a direct callee with no listing
  T_RET         T returned in a0 (callers' a0 then holds T in pass 2)
  INDIRECT_JUMP a `jr` with no call relocation and no F tag: every local label is a successor

Follow mode (always on): every function is analysed from an untainted entry; each direct callee that receives
G/T-tagged argument registers is analysed again with those tags (memoised). Two passes: pass 2 applies the
return tags seen in pass 1 (a function returning G/T leaves its callers' a0 tagged). Pass 2's rows are printed.

    python3 -B slotflow.py --holder 436 [--json OUT] LISTING=SYM[,ALIAS...] [LISTING=SYM ...]
"""
import json
import re
import sys
from collections import defaultdict

INSN = re.compile(r'^\s*([0-9a-f]+):\t(\S+)\t?([^#]*)')
RELOC = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\S+)\t(\S+)')
FUNC = re.compile(r'^([0-9a-f]+) <(.+)>:$')
SECTION = re.compile(r'^Disassembly of section (\S+):')
FILEFMT = re.compile(r'^(\S+):\s+file format')
RAW = re.compile(r'^\s*[0-9a-f]+:\t[0-9a-f]{4}(?:[0-9a-f]{4})?\s+\t')
MEM = re.compile(r'^(-?\d+)\((\w+)\)$')
LOADS = {'lb': 1, 'lbu': 1, 'lh': 2, 'lhu': 2, 'lw': 4}
STORES = {'sb': 1, 'sh': 2, 'sw': 4}
BR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'bltz', 'bgez', 'blez', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'}
ARGS = ['a%d' % i for i in range(8)]
CALLER = ['ra'] + ['t%d' % i for i in range(7)] + ARGS
ALIAS = {'fp': 's0', 'x8': 's0'}
HOLDER = [436]
RETV = {}       # pass 1: function -> G/T tags its ret sites return in a0
OKEY = lambda x: (x is None, x or 0)  # noqa: E731
TKEY = lambda x: (x[0], OKEY(x[1]))  # noqa: E731


def target(sym_add, names):
    m = re.match(r'^([^+\-]+)([+-]0x[0-9a-f]+)?$', sym_add)
    if not m or m.group(1) not in names:
        return None
    return int(m.group(2)[1:], 16) * (1 if m.group(2)[0] == '+' else -1) if m.group(2) else 0


def parse(path, names):
    """[(member, section, function, [(addr, mnemonic, ops, relocs)], {local labels})]."""
    funcs, cur, sec, obj = [], None, None, None
    glob = {n for n in names if ':' not in n}
    here = set(glob)
    for ln in open(path):
        ln = ln.rstrip('\n')
        m = FILEFMT.match(ln)
        if m:
            obj = m.group(1)
            here = glob | {n.split(':', 1)[1] for n in names if ':' in n and n.split(':', 1)[0] == obj}
            continue
        m = SECTION.match(ln)
        if m:
            sec = m.group(1)
            continue
        m = FUNC.match(ln)
        if m:
            if m.group(2).startswith('.L') and cur is not None:
                cur[4].add(int(m.group(1), 16))
                continue
            cur = [obj, sec, m.group(2), [], set()]
            funcs.append(cur)
            continue
        if cur is None:
            continue
        m = RELOC.match(ln)
        if m and cur[3]:
            cur[3][-1][3].append((m.group(2), target(m.group(3), here), m.group(3)))
            continue
        if RAW.match(ln):
            sys.exit('%s: listing shows raw instruction bytes; make it with objdump -dr --no-show-raw-insn' % path)
        m = INSN.match(ln)
        if m:
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3).strip() else []
            cur[3].append((int(m.group(1), 16), m.group(2), ops, []))
    return funcs


def widen(v):
    out = set(v)
    for k in ('G', 'T'):
        g = {o for t, o in v if t == k}
        if None in g or len(g) > 16 or any(abs(o) > 65536 for o in g if o is not None):
            out = {(t, o) for t, o in out if t != k} | {(k, None)}
    return out


def shift(v, k):
    return {(t, (o + k) if o is not None else None) for t, o in v if t in ('G', 'T')}


def analyse(obj, name, insns, out, init=None, on_call=None, ctx='', labels=(), pass_no=1):
    hold = HOLDER[0]
    index = {a: i for i, (a, *_rest) in enumerate(insns)}
    state_in = {0: (dict(init or {}), {})}
    work = [0]
    seen = set()

    def rec(kind, a, info):
        key = (kind, a, str(info))
        if key not in seen:
            seen.add(key)
            out.append({"kind": kind, "object": obj, "function": name, "addr": hex(a), "info": info, "context": ctx})

    while work:
        i = work.pop()
        regs, stk = state_in[i]
        regs, stk = dict(regs), {k: set(v) for k, v in stk.items()}
        pending = None
        while i < len(insns):
            a, mn, ops, rel = insns[i]
            rtag = {r[0]: r[1] for r in rel}

            def get(r):
                return regs.get(ALIAS.get(r, r), set())

            def setr(r, v):
                if r in ('zero', 'x0'):
                    return
                regs[ALIAS.get(r, r)] = widen(v)

            succ = []
            hi = next((t for k, t in rtag.items() if k in ('R_RISCV_HI20', 'R_RISCV_PCREL_HI20') and t is not None), None)
            lo_i = rtag.get('R_RISCV_LO12_I') if 'R_RISCV_LO12_I' in rtag else rtag.get('R_RISCV_PCREL_LO12_I')
            lo_s = rtag.get('R_RISCV_LO12_S') if 'R_RISCV_LO12_S' in rtag else rtag.get('R_RISCV_PCREL_LO12_S')
            call_rel = next((n for k, _, n in rel if k in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT')), None)
            if mn == 'auipc' and call_rel is not None:
                pending = call_rel
                setr(ops[0], set())
            elif mn in ('lui', 'auipc') and ops:
                setr(ops[0], {('H', hi)} if hi is not None else set())
            elif mn in ('addi', 'mv') and len(ops) >= 2:
                src = get(ops[1])
                if lo_i is not None and any(t == 'H' for t, _ in src):
                    setr(ops[0], {('G', lo_i)})
                elif mn == 'mv':
                    setr(ops[0], set(src))
                elif len(ops) == 3 and re.fullmatch(r'-?\d+', ops[2]):
                    setr(ops[0], shift(src, int(ops[2])))
                else:
                    setr(ops[0], set())
            elif mn in LOADS and len(ops) == 2:
                m = MEM.match(ops[1])
                if m and m.group(2) == 'sp' and int(m.group(1)) in stk:
                    setr(ops[0], set(stk[int(m.group(1))]))
                else:
                    loff, lbase = (int(m.group(1)), m.group(2)) if m else (0, None)
                    bt = get(lbase) if lbase else set()
                    w = LOADS[mn]
                    newv = set()
                    eos = set()
                    if lo_i is not None and any(t == 'H' for t, _ in bt):
                        eos.add(lo_i)   # the LO12 relocation gives the address (the listed immediate is its addend)
                    eos |= {(o + loff) if o is not None else None for t, o in bt if t == 'G'}
                    if mn == 'lw' and hold in eos:
                        rec('HOLDER_LOAD', a, {'width': 4})
                        newv.add(('T', 0))
                    if None in eos and mn == 'lw':
                        newv.add(('U', 0))
                    if any(e is not None and e != hold and e < hold + 4 and hold < e + w for e in eos):
                        rec('HOLDER_SUBWORD_LOAD', a, {'width': w})
                    slots = {(o + loff) if o is not None else None for t, o in bt if t == 'T'}
                    if slots:
                        rec('SLOT_LOAD', a, {'width': w, 'slots': sorted(slots, key=OKEY)})
                        newv |= {('F', s) for s in slots}
                    if any(t == 'U' for t, _ in bt):
                        rec('MAYBE_SLOT', a, {'width': w, 'off': loff})
                    setr(ops[0], newv)
            elif mn in STORES and len(ops) == 2:
                m = MEM.match(ops[1])
                off, base = int(m.group(1)), m.group(2)
                w = STORES[mn]
                offsets = set()
                if lo_s is not None and any(t == 'H' for t, _ in get(base)):
                    offsets.add(lo_s)
                offsets |= {(o + off) if o is not None else None for t, o in get(base) if t == 'G'}
                if None in offsets:
                    rec('G_STORE_ANY_OFFSET', a, {'width': w})
                if any(e is not None and e < hold + 4 and hold < e + w for e in offsets):
                    rec('HOLDER_STORE', a, {'width': w})
                tsl = {(o + off) if o is not None else None for t, o in get(base) if t == 'T'}
                if tsl:
                    rec('TABLE_STORE', a, {'width': w, 'slots': sorted(tsl, key=OKEY)})
                src = {x for x in get(ops[0]) if x[0] in ('G', 'T', 'F', 'U')}
                if base == 'sp':
                    stk[off] = src
                elif any(t == 'T' for t, _ in src):
                    rec('T_ESCAPE_MEM', a, {'width': w})
            elif mn in BR:
                succ.append(int(ops[-1].split()[0], 16))
            elif mn == 'j' or (mn == 'jal' and ops and ops[0] in ('zero', 'x0')):
                succ.append(int(ops[-1].split()[0], 16))
                i = None
            elif mn in ('jal', 'jalr', 'call', 'tail') or (mn == 'jr' and pending is not None):
                callee = pending
                pending = None
                if mn == 'jalr' and callee is None:
                    mm = MEM.match(ops[-1])
                    treg = mm.group(2) if mm else ops[-1]
                    fs = {o for t, o in get(treg) if t == 'F'}
                    if fs:
                        rec('SLOT_CALL', a, {'slots': sorted(fs, key=OKEY)})
                    elif any(t == 'U' for t, _ in get(treg)):
                        rec('MAYBE_SLOT_CALL', a, {})
                live = {r: {x for x in get(r) if x[0] in ('G', 'T')} for r in ARGS}
                live = {r: v for r, v in live.items() if v}
                if live and on_call is not None:
                    if callee is not None:
                        on_call(callee, live)
                    elif any(t == 'T' for v in live.values() for t, _ in v):
                        rec('T_ESCAPE_ARG', a, 'indirect')
                keep = RETV.get(callee) if pass_no == 2 and callee is not None else None
                for r in CALLER:
                    regs.pop(r, None)
                if keep:
                    setr('a0', set(keep))
                if mn in ('jr', 'tail'):
                    i = None
            elif mn == 'ret' or (mn == 'jr' and ops and ops[0] == 'ra'):
                rt = {x for x in get('a0') if x[0] in ('G', 'T')}
                if rt:
                    RETV.setdefault(name, set()).update(rt)
                    if any(t == 'T' for t, _ in rt):
                        rec('T_RET', a, '')
                i = None
            elif mn == 'jr':
                fs = {o for t, o in get(ops[0]) if t == 'F'}
                if fs:
                    rec('SLOT_TAIL', a, {'slots': sorted(fs, key=OKEY)})
                else:
                    rec('INDIRECT_JUMP', a, '')
                    succ.extend(sorted(labels))
                i = None
            elif ops and mn not in ('fence', 'nop', 'ebreak', 'ecall'):
                srcs = [get(o) for o in ops[1:] if re.fullmatch(r'[a-z][a-z0-9]*', o)]
                kinds = {t for s in srcs for t, _ in s}
                if re.fullmatch(r'[a-z][a-z0-9]*', ops[0]):
                    nv = set()
                    if mn in ('add', 'sub', 'sh1add', 'sh2add', 'sh3add'):
                        nv = {(k, None) for k in ('G', 'T') if k in kinds}
                    setr(ops[0], nv)
            for t in succ:
                if t in index:
                    j = index[t]
                    old = state_in.get(j)
                    new = (dict(regs), {k: set(v) for k, v in stk.items()})
                    if old is None:
                        state_in[j] = new
                        work.append(j)
                    else:
                        merged_r = {r: widen(old[0].get(r, set()) | new[0].get(r, set())) for r in set(old[0]) | set(new[0])}
                        merged_s = {k: old[1].get(k, set()) | new[1].get(k, set()) for k in set(old[1]) | set(new[1])}
                        if merged_r != old[0] or merged_s != old[1]:
                            state_in[j] = (merged_r, merged_s)
                            work.append(j)
            if i is None:
                break
            i += 1
            if i < len(insns) and i in state_in:
                old = state_in[i]
                merged_r = {r: widen(old[0].get(r, set()) | regs.get(r, set())) for r in set(old[0]) | set(regs)}
                merged_s = {k: old[1].get(k, set()) | stk.get(k, set()) for k in set(old[1]) | set(stk)}
                if merged_r == old[0] and merged_s == old[1]:
                    break
                state_in[i] = (merged_r, merged_s)
                regs, stk = dict(merged_r), {k: set(v) for k, v in merged_s.items()}


def main():
    argv = list(sys.argv[1:])
    jout = None
    if '--holder' in argv:
        k = argv.index('--holder')
        HOLDER[0] = int(argv[k + 1], 0)
        del argv[k:k + 2]
    if '--json' in argv:
        k = argv.index('--json')
        jout = argv[k + 1]
        del argv[k:k + 2]
    table = {}
    for spec in argv:
        path, names = spec.split('=')
        for obj, sec, name, insns, labels in parse(path, set(names.split(','))):
            key = (obj, name)
            if insns and key not in table:
                table[key] = (sec, insns, labels)
    byname = defaultdict(list)
    for (obj, name) in table:
        byname[name].append(obj)
    for pass_no in (1, 2):
        out, done, queue = [], set(), []

        def on_call(callee, init):
            key = (callee, tuple(sorted((r, tuple(sorted(v, key=TKEY))) for r, v in init.items())))
            if key not in done:
                done.add(key)
                queue.append((callee, init))

        for (obj, name), (sec, insns, labels) in table.items():
            analyse(obj, name, insns, out, on_call=on_call, labels=labels, pass_no=pass_no)
        while queue:
            callee, init = queue.pop()
            objs = byname.get(callee)
            if not objs:
                if any(t == 'T' for v in init.values() for t, _ in v):
                    out.append({"kind": "T_UNRESOLVED_CALLEE", "object": None, "function": callee, "addr": None,
                                "info": {r: sorted(v, key=TKEY) for r, v in init.items()}, "context": "callee"})
                continue
            for obj in objs:   # same-named locals in several members: analyse each (over-approximation)
                sec, insns, labels = table[(obj, callee)]
                analyse(obj, callee, insns, out, init=init, on_call=on_call, labels=labels, pass_no=pass_no,
                        ctx='entry %s' % {r: sorted(v, key=TKEY) for r, v in init.items()})
    counts = defaultdict(int)
    for r in out:
        counts[r["kind"]] += 1
    slots = defaultdict(lambda: {'loads': set(), 'calls': set()})
    for r in out:
        if r['kind'] == 'SLOT_LOAD':
            for s in r['info']['slots']:
                slots[s]['loads'].add('%s %s %s' % (r['object'], r['function'], r['addr']))
        if r['kind'] in ('SLOT_CALL', 'SLOT_TAIL'):
            for s in r['info']['slots']:
                slots[s]['calls'].add('%s %s %s' % (r['object'], r['function'], r['addr']))
    print('# slotflow.py holder %d; functions %d; followed entries %d' % (HOLDER[0], len(table), len(done)))
    for k in sorted(counts):
        print('#  %-20s %d' % (k, counts[k]))
    for s in sorted(slots, key=OKEY):
        print('SLOT %s\tload sites %d\tcall sites %d' % (s, len(slots[s]['loads']), len(slots[s]['calls'])))
    for r in out:
        if r['kind'] not in ('INDIRECT_JUMP',):
            print('%-20s %-24s %-40s %-8s %s %s' % (r['kind'], r['object'], r['function'], r['addr'], r['info'], r['context']))
    if jout:
        json.dump({"holder": HOLDER[0], "listings": [sp.split('=')[0].split('/')[-1] for sp in argv],
                   "functions": len(table), "followed": len(done), "counts": dict(counts),
                   "slots": {str(k): {'loads': sorted(v['loads']), 'calls': sorted(v['calls'])} for k, v in slots.items()},
                   "findings": out}, open(jout, 'w'), indent=1, default=str)


if __name__ == '__main__':
    main()
