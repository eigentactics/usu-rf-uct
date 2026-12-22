#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Which one-way sites test an incoming argument register (small-sweep, 2026-12-22)?

For each (body, site) in SITES_JSON ({body: [site_hex, ...]}) this disassembles the body from the
extracted libmesh.a members (review-05's rd.py, the same disassembler guardnn.py uses) and runs a forward
may-analysis of register origins from the body's entry: a0..a7 start as "aN" (the caller's argument),
every other register as "?"; `mv rd,rs` copies rs's origins; any other write, and every call (for the
caller-saved registers), makes rd "?"; joins take the union. At the site's conditional branch each
register operand gets its origin set. A site is

  arg-zero    a zero test (beqz/bnez, or beq/bne against zero) of a register whose only origin is one
              argument aN (the review-78 entry NULL-test shape);
  arg-const   a test of such a register against an immediate-loaded register or zero in a relational
              branch (blt/bge/bltu/bgeu), i.e. the tested value is the argument itself;
  other       anything else (a loaded value, a callee result, a computed value).

Only the shape is decided here; whether the callers fix the argument is callers.py/guardnn_pmp.py's job.
Output: one row per site, body, site, kind, register origin (no instruction text).

    python3 -B argtests.py MEMBERS_DIR SITES_JSON
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../libnet80211/strength-ht/guardnn'))
import rd  # noqa: E402

CALLER_SAVED = set(rd.CALLER_SAVED)
ARGS = ['a%d' % k for k in range(8)]
ZERO_TESTS = {'beqz', 'bnez'}
REL_TESTS = {'blt', 'bge', 'bltu', 'bgeu', 'bgt', 'ble', 'bgtu', 'bleu', 'beq', 'bne', 'blez', 'bgez', 'bltz', 'bgtz'}


_SECS = {}


def member_of(mdir, fn):
    sec = '.text.' + fn
    for f in sorted(os.listdir(mdir)):
        p = os.path.join(mdir, f)
        if p not in _SECS:
            out = rd.subprocess.run(['riscv32-esp-elf-readelf', '-SW', p], capture_output=True, text=True).stdout
            _SECS[p] = set(out.split())
        if sec in _SECS[p]:
            return p
    raise SystemExit('no member defines ' + sec)


def analyse(member, fn):
    ins, _ = rd.disasm(member, fn)
    addrs = list(ins)
    for a in addrs:
        rd.semantics(ins[a], ins)
    jt = rd.jumptable_labels(member).get('.text.' + fn, set())
    succ = {}
    for k, a in enumerate(addrs):
        i = ins[a]
        nxt = addrs[k + 1] if k + 1 < len(addrs) else None
        if i['exit']:
            s = []
        elif i['indirect']:
            s = sorted(jt) if jt else None
        elif i['succ_kind'] == 'jump':
            s = [i['target']]
        elif i['succ_kind'] == 'cbr':
            s = [i['target']] + ([nxt] if nxt is not None else [])
        else:
            s = [nxt] if nxt is not None else []
        succ[a] = s
    if any(s is None for s in succ.values()):
        return ins, None          # unanalysable (indirect jump without a table): fail closed
    entry = {r: frozenset([r]) for r in ARGS}
    IN = {addrs[0]: entry}
    work = collections.deque([addrs[0]])
    while work:
        a = work.popleft()
        st = dict(IN[a])
        i = ins[a]
        if i['call']:
            for r in CALLER_SAVED:
                st[r] = frozenset('?')
        elif i['dest'] and i['dest'] != 'zero':
            ops = i['opsl']
            if i['mn'] == 'mv' and len(ops) == 2 and not i['rel']:
                st[i['dest']] = st.get(ops[1], frozenset('?'))
            else:
                st[i['dest']] = frozenset('?')
        for t in succ[a]:
            old = IN.get(t)
            new = st if old is None else {r: old.get(r, frozenset('?')) | st.get(r, frozenset('?'))
                                          for r in set(old) | set(st)}
            if old is None or new != old:
                IN[t] = new
                work.append(t)
    return ins, IN


def classify(ins, IN, site):
    i = ins.get(site)
    if i is None or i.get('succ_kind') != 'cbr':
        return 'not-a-branch', None
    if IN is None or site not in IN:
        return 'unanalysable', None
    st = IN[site]
    regs = [o for o in i['opsl'][:-1]]
    orig = {r: sorted(st.get(r, frozenset('?'))) if r != 'zero' else ['zero'] for r in regs}
    single = [r for r in regs if r != 'zero' and len(orig[r]) == 1 and orig[r][0] in ARGS]
    zero = i['mn'] in ZERO_TESTS or (i['mn'] in ('beq', 'bne') and 'zero' in regs)
    if zero and single:
        return 'arg-zero', {r: orig[r][0] for r in single}
    if single and i['mn'] in REL_TESTS:
        return 'arg-const', {r: orig[r] for r in regs}
    return 'other', {r: orig[r] for r in regs}


def main():
    mdir, sites = sys.argv[1], json.load(open(sys.argv[2]))
    for body in sorted(sites):
        member = member_of(mdir, body)
        ins, IN = analyse(member, body)
        for s in sorted(sites[body], key=lambda x: int(x, 16)):
            kind, orig = classify(ins, IN, int(s, 16))
            print('%s\t%s\t%s\t%s\t%s' % (body, s, kind, os.path.basename(member), json.dumps(orig, sort_keys=True)))


if __name__ == '__main__':
    main()
