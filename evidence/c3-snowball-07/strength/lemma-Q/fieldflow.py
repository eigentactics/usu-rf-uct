#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Writes to one byte range of a global struct in relocatable objects (lemma Q evidence).

For each function of an `objdump -dr` listing, run a forward may-dataflow over its control-flow graph
(both arms of every branch, in-function jumps, joins by union, stack spills and reloads). A register is
tagged G(off) when it holds the struct's address + off: from `lui`/`auipc` with a HI20 or PCREL_HI20
relocation naming the struct symbol (or an alias such as pm.o's `.LANCHOR0`), completed by `addi` with
the LO12_I relocation, then moved by `mv`/`addi`. Loads and stores carrying a LO12 relocation to the
symbol address it directly. Reported:

  STORE_FIELD  a store whose bytes overlap [FIELD, FIELD+WIDTH) (the lemma's target)
  STORE        any other store into the struct (informational, with its offset)
  BULK         a call to memset/memcpy/memmove/bzero with a tagged first argument (range not resolved)
  ESCAPE_ARG   a tagged register in a0-a7 at any other call or tail call
  ESCAPE_MEM   a tagged register stored to memory that is not the stack
  ESCAPE_RET   a tagged register in a0 at ret
  DERIVED      a tagged register used in arithmetic other than addi/mv; for add/sub/shNadd the result
               is kept as a pointer with an unknown offset
  STORE_ANY_OFFSET  a store through a pointer whose offset was widened (loops); a possible field write
  LOAD_FIELD   (--loads) a load overlapping the field; LOAD_ANY_OFFSET a load through a widened pointer
  INDIRECT_JUMP a `jr` with no call relocation (tail call through a pointer, or a switch); every local
               label of the function is taken as a successor, so jump-table bodies are analysed

    python3 -B fieldflow.py LISTING SYMBOL[,ALIAS...] FIELD WIDTH [--json OUT]
"""
import json
import re
import sys
from collections import defaultdict

INSN = re.compile(r'^\s*([0-9a-f]+):\t(\S+)\t?([^#]*)')
RELOC = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\S+)\t(\S+)')
FUNC = re.compile(r'^([0-9a-f]+) <(.+)>:$')
SECTION = re.compile(r'^Disassembly of section (\S+):')
RAW = re.compile(r'^\s*[0-9a-f]+:\t[0-9a-f]{4}(?:[0-9a-f]{4})?\s+\t')
MEM = re.compile(r'^(-?\d+)\((\w+)\)$')
LOADS = {'lb', 'lbu', 'lh', 'lhu', 'lw'}
STORES = {'sb': 1, 'sh': 2, 'sw': 4}
BR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'bltz', 'bgez', 'blez', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'}
ARGS = ['a%d' % i for i in range(8)]
CALLER = ['ra'] + ['t%d' % i for i in range(7)] + ARGS
BULK = {'memset', 'memcpy', 'memmove', 'bzero', 'memset_s'}
ALIAS = {'s0': 's0', 'fp': 's0', 'x8': 's0'}
RET_PASS = set()  # functions seen returning a tagged a0; their callers keep a0 tagged across the call
MODE = {'loads': False, 'pointer': False}
OKEY = lambda x: (x is None, x or 0)  # noqa: E731  (offsets may be None: widened)
# --loads: also report loads that overlap the field (LOAD_FIELD), e.g. to find every reader of one slot
#          of a function table.
# --pointer: SYMBOL holds a pointer to the struct (as `net80211_funcs` does). The symbol's own address
#          is tagged A(off); a word load from A(0) yields the struct pointer, tagged G(0).


def target(sym_add, names):
    m = re.match(r'^([^+\-]+)([+-]0x[0-9a-f]+)?$', sym_add)
    if not m or m.group(1) not in names:
        return None
    return int(m.group(2), 16) if m.group(2) else 0


def parse(path, names):
    """[(section, function, [(addr, mnemonic, ops, relocs)], {local label addresses})], with sections
    restarting addresses."""
    funcs, cur, sec = [], None, None
    for ln in open(path):
        ln = ln.rstrip('\n')
        m = SECTION.match(ln)
        if m:
            sec = m.group(1)
            continue
        m = FUNC.match(ln)
        if m:
            if m.group(2).startswith('.L') and cur is not None:
                cur[3].add(int(m.group(1), 16))
                continue
            cur = [sec, m.group(2), [], set()]
            funcs.append(cur)
            continue
        if cur is None:
            continue
        m = RELOC.match(ln)
        if m and cur[2]:
            cur[2][-1][3].append((m.group(2), target(m.group(3), names), m.group(3)))
            continue
        if RAW.match(ln):
            sys.exit('%s: listing shows raw instruction bytes; make it with objdump -dr --no-show-raw-insn' % path)
        m = INSN.match(ln)
        if m:
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3).strip() else []
            cur[2].append((int(m.group(1), 16), m.group(2), ops, []))
    return funcs


def widen(v):
    """Widening: a register whose offsets would grow without bound (a pointer stepped through an array
    in a loop) gets an unknown offset, G(None). Stores through it are reported as STORE_ANY_OFFSET."""
    g = {o for t, o in v if t == 'G'}
    if None in g or len(g) > 16 or any(abs(o) > 65536 for o in g if o is not None):
        return {(t, o) for t, o in v if t != 'G'} | {('G', None)}
    return v


def analyse(sec, name, insns, field, width, out, init=None, on_call=None, ctx='', labels=()):
    index = {a: i for i, (a, *_rest) in enumerate(insns)}
    state_in = {0: (dict(init or {}), {})}
    work = [0]
    seen = set()

    def rec(kind, a, text):
        key = (kind, a)
        if key not in seen:
            seen.add(key)
            out.append({"kind": kind, "section": sec, "function": name, "addr": hex(a), "insn": text,
                        "context": ctx})

    while work:
        i = work.pop()
        regs, stk = state_in[i]
        regs, stk = dict(regs), {k: set(v) for k, v in stk.items()}
        pending = None
        while i < len(insns):
            a, mn, ops, rel = insns[i]
            rtag = {r: t for r, t, _ in [(r[0], r[1], r[2]) for r in rel]}
            text = mn + ' ' + ','.join(ops)

            def get(r):
                return regs.get(ALIAS.get(r, r), set())

            def setr(r, v):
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
                    setr(ops[0], {('A' if MODE['pointer'] else 'G', lo_i)})
                elif mn == 'mv' or (len(ops) == 3 and re.fullmatch(r'-?\d+', ops[2])):
                    k = 0 if mn == 'mv' else int(ops[2])
                    setr(ops[0], {(t, (o + k) if o is not None else None) for t, o in src if t == 'G'})
                else:
                    setr(ops[0], set())
            elif mn in LOADS and len(ops) == 2:
                m = MEM.match(ops[1])
                if m and m.group(2) == 'sp' and int(m.group(1)) in stk:
                    setr(ops[0], set(stk[int(m.group(1))]))
                else:
                    loff, lbase = (int(m.group(1)), m.group(2)) if m else (0, None)
                    bt = get(lbase) if lbase else set()
                    if MODE['loads']:
                        eos = set()
                        if lo_i is not None and not MODE['pointer']:
                            eos.add(lo_i)
                        for t, o in bt:
                            if t == 'G':
                                eos.add(o + loff if o is not None else None)
                        if None in eos:
                            rec('LOAD_ANY_OFFSET', a, '%s  (struct+unknown)' % text)
                            eos.discard(None)
                        w = {'lb': 1, 'lbu': 1, 'lh': 2, 'lhu': 2, 'lw': 4}[mn]
                        for eo in eos:
                            if eo < field + width and field < eo + w:
                                rec('LOAD_FIELD', a, '%s  (struct+%d)' % (text, eo))
                    newv = set()
                    if MODE['pointer'] and mn == 'lw':
                        if lo_i == 0 and any(t == 'H' for t, _ in bt):
                            newv = {('G', 0)}   # lw rd,%lo(sym)(rd): the pointer itself
                        elif any(t == 'A' and o is not None and o + loff == 0 for t, o in bt):
                            newv = {('G', 0)}
                    setr(ops[0], newv)
            elif mn in STORES and len(ops) == 2:
                m = MEM.match(ops[1])
                off, base = int(m.group(1)), m.group(2)
                w = STORES[mn]
                offsets = set()
                if lo_s is not None:
                    offsets.add(lo_s)
                for t, o in get(base):
                    if t == 'G':
                        offsets.add(o + off if o is not None else None)
                if None in offsets:
                    rec('STORE_ANY_OFFSET', a, '%s  (struct+unknown)' % text)
                    offsets.discard(None)
                for eo in offsets:
                    kind = 'STORE_FIELD' if eo < field + width and field < eo + w else 'STORE'
                    rec(kind, a, '%s  (struct+%d)' % (text, eo))
                src = {x for x in get(ops[0]) if x[0] == 'G'}
                if base == 'sp':
                    stk[off] = src
                elif src:
                    rec('ESCAPE_MEM', a, '%s  (struct+%s)' % (text, sorted((o for _, o in src), key=OKEY)))
            elif mn in BR:
                succ.append(int(ops[-1].split()[0], 16))
            elif mn == 'j' or (mn == 'jal' and ops and ops[0] in ('zero', 'x0')):
                succ.append(int(ops[-1].split()[0], 16))
                i = None
            elif mn in ('jal', 'jalr', 'call', 'tail') or (mn == 'jr' and pending is not None):
                callee = pending
                pending = None
                live = [r for r in ARGS if any(t == 'G' for t, _ in get(r))]
                if live:
                    kind = 'BULK' if callee in BULK and 'a0' in live else 'ESCAPE_ARG'
                    offs = {r: sorted((o for t, o in get(r) if t == 'G'), key=OKEY) for r in live}
                    rec(kind, a, '%s -> %s with %s' % (text, callee or 'indirect', offs))
                    if on_call is not None and callee is not None and kind == 'ESCAPE_ARG':
                        on_call(callee, {r: {('G', o) for o in v} for r, v in offs.items()})
                keep_a0 = get('a0') if callee in RET_PASS else None
                for r in CALLER:
                    regs.pop(r, None)
                if keep_a0:
                    setr('a0', set(keep_a0))  # the callee may return its incoming a0 (ESCAPE_RET, previous pass)
                if mn in ('jr', 'tail'):
                    i = None
            elif mn in ('ret',) or (mn == 'jr' and ops and ops[0] == 'ra'):
                if any(t == 'G' for t, _ in get('a0')):
                    rec('ESCAPE_RET', a, text)
                i = None
            elif mn == 'jr':
                # An indirect jump with no call relocation: a tail call through a pointer or a switch.
                # Report it; if an argument register is tagged it is also an escape. Its successors
                # are every local label of the function (a sound over-approximation of any jump
                # table), so case bodies are analysed with the state at the jump.
                live = [r for r in ARGS if any(t == 'G' for t, _ in get(r))]
                offs = {r: sorted((o for t, o in get(r) if t == 'G'), key=OKEY) for r in live}
                rec('INDIRECT_JUMP', a, '%s  tagged %s' % (text, offs))
                if live:
                    rec('ESCAPE_ARG', a, '%s -> indirect (tail) with %s' % (text, offs))
                succ.extend(sorted(labels))
                i = None
            elif ops and mn not in ('fence', 'nop', 'ebreak', 'ecall'):
                srcs = [get(o) for o in ops[1:] if re.fullmatch(r'[a-z][a-z0-9]*', o)]
                derived = any(any(t == 'G' for t, _ in s) for s in srcs)
                if derived:
                    rec('DERIVED', a, text)
                if re.fullmatch(r'[a-z][a-z0-9]*', ops[0]):
                    # A pointer plus an index stays a pointer into the struct at an unknown offset.
                    setr(ops[0], {('G', None)} if derived and mn in ('add', 'sub', 'sh1add', 'sh2add', 'sh3add') else set())
            for t in succ:
                if t in index:
                    j = index[t]
                    old = state_in.get(j)
                    new = (dict(regs), {k: set(v) for k, v in stk.items()})
                    if old is None:
                        state_in[j] = new
                        work.append(j)
                    else:
                        merged_r = {r: old[0].get(r, set()) | new[0].get(r, set()) for r in set(old[0]) | set(new[0])}
                        merged_s = {k: old[1].get(k, set()) | new[1].get(k, set()) for k in set(old[1]) | set(new[1])}
                        if merged_r != old[0] or merged_s != old[1]:
                            state_in[j] = (merged_r, merged_s)
                            work.append(j)
            if i is None:
                break
            i += 1
            if i < len(insns) and i in state_in:
                old = state_in[i]
                merged_r = {r: old[0].get(r, set()) | regs.get(r, set()) for r in set(old[0]) | set(regs)}
                merged_s = {k: old[1].get(k, set()) | stk.get(k, set()) for k in set(old[1]) | set(stk)}
                if merged_r == old[0] and merged_s == old[1]:
                    break
                state_in[i] = (merged_r, merged_s)
                regs, stk = dict(merged_r), {k: set(v) for k, v in merged_s.items()}


def main():
    """Single listing:  fieldflow.py LISTING SYMBOLS FIELD WIDTH [--json OUT]
    Follow mode:       fieldflow.py --follow LISTING=SYMBOLS [LISTING=SYMBOLS ...] FIELD WIDTH [--json OUT]
    In follow mode every function of every listing is analysed from an untainted entry, and each direct
    callee that receives a tagged argument register is analysed again with those registers tagged
    (memoised by callee and incoming tags); callees found in no listing are reported as UNRESOLVED."""
    argv = [x for x in sys.argv[1:]]
    jout = None
    entries = []
    while '--entry' in argv:
        # --entry FUNC:REG=OFF[,REG=OFF]: also analyse FUNC entered with those registers tagged (for
        # example a timer callback registered with the struct's address as its argument).
        k = argv.index('--entry')
        fn, regs = argv[k + 1].split(':')
        entries.append((fn, {r: {('G', int(o, 0))} for r, o in (x.split('=') for x in regs.split(','))}))
        del argv[k:k + 2]
    for flag in ('loads', 'pointer'):
        if '--' + flag in argv:
            MODE[flag] = True
            argv.remove('--' + flag)
    if '--json' in argv:
        k = argv.index('--json')
        jout = argv[k + 1]
        del argv[k:k + 2]
    if argv[0] == '--follow':
        specs, field, width = argv[1:-2], int(argv[-2], 0), int(argv[-1], 0)
    else:
        specs, field, width = ['%s=%s' % (argv[0], argv[1])], int(argv[2], 0), int(argv[3], 0)
    table = {}
    for spec in specs:
        path, names = spec.split('=')
        for sec, name, insns, labels in parse(path, set(names.split(','))):
            if insns and name not in table:
                table[name] = (sec, insns, path.split('/')[-1], labels)
    for _pass in (1, 2):
        out, done, queue = [], set(), []

        def on_call(callee, init):
            key = (callee, tuple(sorted((r, tuple(sorted((o for _, o in v), key=OKEY))) for r, v in init.items())))
            if key not in done:
                done.add(key)
                queue.append((callee, init, key))

        for name, (sec, insns, _, labels) in table.items():
            analyse(sec, name, insns, field, width, out, on_call=on_call if specs[0:1] and argv[0] == '--follow' else None,
                    labels=labels)
        for fn, init in entries:
            on_call(fn, init)
        while queue:
            callee, init, key = queue.pop()
            if callee not in table:
                out.append({"kind": "UNRESOLVED", "section": None, "function": callee, "addr": None,
                            "insn": 'tagged %s' % {r: sorted((o for _, o in v), key=OKEY) for r, v in init.items()}, "context": "callee"})
                continue
            sec, insns, _, labels = table[callee]
            analyse(sec, callee, insns, field, width, out, init=init, on_call=on_call, labels=labels,
                    ctx='entry %s' % {r: sorted((o for _, o in v), key=OKEY) for r, v in init.items()})

        RET_PASS.update(f["function"] for f in out if f["kind"] == 'ESCAPE_RET')
    counts = defaultdict(int)
    for r in out:
        counts[r["kind"]] += 1
    for k in sorted(counts):
        print('  %-12s %d' % (k, counts[k]))
    for r in out:
        if r["kind"] not in ('STORE',):
            print('%-12s %-40s %-8s %s %s' % (r["kind"], r["function"], r["addr"], r["insn"], r["context"]))
    if jout:
        json.dump({"listings": [sp.split('=')[0].split('/')[-1] for sp in specs], "field": field, "width": width,
                   "functions": len(table), "followed": len(done), "counts": dict(counts), "findings": out},
                  open(jout, 'w'), indent=1)


if __name__ == '__main__':
    main()
