#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Guarded non-NULL argument check at call sites (strength-ht, 2026-12-20).

For a call or tail jump at CALL in function FN of object MEMBER, decide whether argument register REG
is non-NULL on every path from FN's entry, using an edge-sensitive forward must-analysis over the
register file. A register is NN (known non-NULL) after:
  - the non-NULL arm of `beqz r` (fall-through) or `bnez r` (taken) on that register;
  - `addi rd,sp,c` / `mv rd,sp` (stack address);
  - `mv rd,rs` with rs NN; and a guard on a register also marks every register holding a plain `mv`
    copy of the same value (copy pairs are dropped when either register is redefined or clobbered);  `addi rd,rs,c` with rs NN and 0 <= c < 2048 (ruling 2026-12-18, guarded
    value + constant: the proof must say rs is a dereferenced pointer);
  - `addi/mv rd,rs` carrying R_RISCV_LO12_I of a symbol whose every base definition is a `lui` with the
    HI20 of the same symbol+addend (defined-object rule (b)); a weak undefined symbol of the member is
    refused (it resolves to 0; review 52), and the proof states the symbol is defined;
  - a register named in --nn-entry (a parameter proven non-NULL separately for every caller of FN).
Any other definition of rd removes it; a call removes every caller-saved register (ra, t0-t6, a0-a7);
callee-saved s0-s11 and sp survive calls (psABI). Joins intersect. Unanalysable functions (an indirect
jr that is not an auipc/jr tail call, with no jump table) are refused.

Register values cannot change under concurrency, so the result does not depend on scheduling; the
loads that produced a value are outside this check (the guard tests the loaded value itself).

Uses review-05.s rd.py (an unmodified copy beside this file) for disassembly and the CFG.

  python3 guardnn.py MEMBER.o FN CALL_HEX REG [--nn-entry a0,a1]
prints NN or NOT-NN with the first failing predecessor path summary; exit 0 if NN."""
import collections, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # rd.py: review-05's, unmodified copy
import rd

PLUS = os.environ.get('GUARDNN_NO_PLUS') is None   # GUARDNN_NO_PLUS=1: refuse guarded value + c (c > 0), to list the sites relying on it
CALLER_SAVED = {'ra','t0','t1','t2','t3','t4','t5','t6','a0','a1','a2','a3','a4','a5','a6','a7'}

def cfg(member, fn):
    ins, labels = rd.disasm(member, fn)
    addrs = list(ins)
    for a in addrs: rd.semantics(ins[a], ins)
    jt = rd.jumptable_labels(member).get('.text.' + fn, set())
    succ = {}
    for k, a in enumerate(addrs):
        i = ins[a]; nxt = addrs[k + 1] if k + 1 < len(addrs) else None
        if i['exit']: s = []
        elif i['indirect']:
            if not jt: raise SystemExit('unanalysable: indirect jr at 0x%x with no jump table' % a)
            s = sorted(jt)
        elif i['succ_kind'] == 'jump': s = [i['target']]
        elif i['succ_kind'] == 'cbr': s = [i['target']] + ([nxt] if nxt is not None else [])
        else: s = [nxt] if nxt is not None else []
        succ[a] = s
    return ins, addrs, succ

def transfer(i, nn, luisym, eq=frozenset()):
    """state after instruction i on its fall-through/sequential effect (branches handled on edges).
    eq: pairs of registers known to hold the same value (plain `mv` copies, strength-ht2), so that a
    guard on one marks its copies too."""
    nn = set(nn); luisym = dict(luisym)
    mn = i['mn']; ops = i['opsl']
    if i['call']:
        return (nn - CALLER_SAVED, {r: v for r, v in luisym.items() if r not in CALLER_SAVED},
                frozenset(p for p in eq if not (p & CALLER_SAVED)))
    d = i['dest']
    if not d or d == 'zero':
        return nn, luisym, eq
    lo = [s for t, s in i['rel'] if t == 'R_RISCV_LO12_I']
    hi = [s for t, s in i['rel'] if t == 'R_RISCV_HI20']
    new = False; newsym = None
    if mn == 'lui' and hi:
        newsym = hi[0]
    elif mn in ('addi', 'mv') and lo and luisym.get(ops[1]) == lo[0]:
        # review 52: a weak undefined symbol resolves to 0, so its address is not a defined object
        new = re.split(r'[+-]', lo[0])[0] not in WEAKUND
    elif mn == 'mv' and not i['rel'] and len(ops) == 2:
        new = ops[1] == 'sp' or ops[1] in nn
    elif mn == 'addi' and not i['rel'] and len(ops) == 3 and re.fullmatch(r'\d+', ops[2]) and int(ops[2]) < 2048:
        new = ops[1] == 'sp' or (ops[1] in nn and (PLUS or ops[2] == '0'))
    nn.discard(d); luisym.pop(d, None)
    eq = {p for p in eq if d not in p}
    if mn == 'mv' and not i['rel'] and len(ops) == 2 and ops[1] != d and ops[1] not in ('sp', 'zero'):
        s_ = ops[1]
        eq |= {frozenset((d, s_))} | {frozenset((d, x)) for p in eq if s_ in p for x in p if x != s_}
    if new: nn.add(d)
    if newsym: luisym[d] = newsym
    return nn, luisym, frozenset(eq)

WEAKUND = set()
def weak_undefined(member):
    out = set()
    for l in subprocess.run(['riscv32-esp-elf-readelf', '-sW', member], capture_output=True, text=True).stdout.splitlines():
        q = l.split()
        if len(q) >= 8 and q[0].endswith(':') and q[4] == 'WEAK' and q[6] == 'UND':
            out.add(q[7])
    return out

def analyse(member, fn, call, reg, entry_nn):
    WEAKUND.clear(); WEAKUND.update(weak_undefined(member))
    ins, addrs, succ = cfg(member, fn)
    if call not in ins: raise SystemExit('no instruction at 0x%x' % call)
    TOP = None
    IN = {a: TOP for a in addrs}
    IN[addrs[0]] = (frozenset({'sp'} | set(entry_nn)), {}, frozenset())
    work = collections.deque([addrs[0]])
    while work:
        a = work.popleft(); st = IN[a]
        if st is TOP: continue
        i = ins[a]
        nn, ls, eq = transfer(i, st[0], st[1], st[2])
        outs = []
        for t in succ[a]:
            e = set(nn)
            if i['mn'] in ('beqz', 'bnez'):
                r = i['opsl'][0]
                k = addrs.index(a); nxt = addrs[k + 1] if k + 1 < len(addrs) else None
                if i['target'] != nxt:          # a branch to the next instruction says nothing
                    taken = t == i['target']
                    nonnull_arm = (not taken) if i['mn'] == 'beqz' else taken
                    same = {r} | {x for p in eq if r in p for x in p}
                    if nonnull_arm: e |= same
                    else: e -= same
            outs.append((t, frozenset(e), ls, eq))
        for t, e, l, q in outs:
            old = IN[t]
            if old is TOP: newst = (e, l, q)
            else: newst = (old[0] & e, {r: v for r, v in old[1].items() if l.get(r) == v}, old[2] & q)
            if old is TOP or newst != old:
                IN[t] = newst; work.append(t)
    st = IN[call]
    if st is TOP: return 'UNREACHED', ins
    return ('NN' if reg in st[0] else 'NOT-NN'), ins

if __name__ == '__main__':
    member, fn, call, reg = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), sys.argv[4]
    nne = sys.argv[sys.argv.index('--nn-entry') + 1].split(',') if '--nn-entry' in sys.argv else []
    v, ins = analyse(member, fn, call, reg, nne)
    print('%s %s+0x%x %s: %s' % (os.path.basename(member), fn, call, reg, v))
    sys.exit(0 if v == 'NN' else 1)
