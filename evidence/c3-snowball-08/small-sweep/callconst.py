#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Values an argument register can hold at a call site (small-sweep, 2026-12-22).

Input rows are guardnn_pmp.py --callers output blocks ("== BODY SITE REG exit=N" then one CALL/TAIL/REF/MID
line per relocation). For every CALL/TAIL line, the caller is disassembled from the extracted archive
members (review-05's rd.py) and a forward may-analysis over its CFG gives the value set of REG just
before the transfer: an integer (li, or addi of a known integer, or mv of one), "entry:aN" (the
caller's own incoming register, unchanged), or "?" (anything else: a load, a callee result, a
computed value, or a set larger than 8). Calls clobber ra, t0-t6, a0-a7; joins take the union;
an indirect jump without a jump table makes the caller unanalysable (fails closed: "?").
A body whose block has a REF or MID line, or no call site, is reported open.
Output: BODY SITE REG then one line per call site with the value set; no instruction text.

    python3 -B callconst.py MEMBERS_ROOT GUARD_OUT
MEMBERS_ROOT/<archive>/<member>.o (archives extracted with ar x).
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../libnet80211/strength-ht/guardnn'))
import rd  # noqa: E402

CALLER_SAVED = set(rd.CALLER_SAVED)
CAP = 8
Q = frozenset(['?'])


def cfg(member, fn):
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
            if not jt:
                return ins, addrs, None
            s = sorted(jt)
        elif i['succ_kind'] == 'jump':
            s = [i['target']]
        elif i['succ_kind'] == 'cbr':
            s = [i['target']] + ([nxt] if nxt is not None else [])
        else:
            s = [nxt] if nxt is not None else []
        succ[a] = s
    return ins, addrs, succ


def imm(x):
    try:
        return int(x, 0)
    except ValueError:
        return None


def values_at(member, fn, at, reg):
    ins, addrs, succ = cfg(member, fn)
    if succ is None:
        return Q
    entry = {'a%d' % k: frozenset(['entry:a%d' % k]) for k in range(8)}
    IN = {addrs[0]: entry}
    work = collections.deque([addrs[0]])
    while work:
        a = work.popleft()
        st = dict(IN[a])
        i = ins[a]
        ops = i['opsl']
        if i['call']:
            for r in CALLER_SAVED:
                st[r] = Q
        elif i['dest'] and i['dest'] != 'zero':
            d, mn, v = i['dest'], i['mn'], Q
            if not i['rel']:
                if mn == 'li' and len(ops) == 2 and imm(ops[1]) is not None:
                    v = frozenset([imm(ops[1]) & 0xffffffff])   # review 94: 32-bit values, masked
                elif mn == 'mv' and len(ops) == 2:
                    v = frozenset([0]) if ops[1] == 'zero' else st.get(ops[1], Q)
                elif mn == 'addi' and len(ops) == 3 and imm(ops[2]) is not None:
                    src = frozenset([0]) if ops[1] == 'zero' else st.get(ops[1], Q)
                    v = frozenset((x + imm(ops[2])) & 0xffffffff for x in src) if all(isinstance(x, int) for x in src) else Q
            st[d] = v if len(v) <= CAP else Q
        for t in succ[a]:
            old = IN.get(t)
            new = st if old is None else {r: old.get(r, Q) | st.get(r, Q) for r in set(old) | set(st)}
            new = {r: (v if len(v) <= CAP else Q) for r, v in new.items()}
            if old is None or new != old:
                IN[t] = new
                work.append(t)
    if at not in IN:
        return frozenset(['unreached'])
    return IN[at].get(reg, Q)


LINE = re.compile(r'^(CALL|TAIL|REF|MID) (\S+?):(\S+?):\.text\.(\S+)\+0x([0-9a-f]+)')


def main():
    root, path = sys.argv[1], sys.argv[2]
    head = None
    for line in open(path):
        line = line.rstrip('\n')
        if line.startswith('=='):
            head = line.split()[1:4]
            print('== ' + ' '.join(head))
            continue
        if line.startswith(('REF', 'MID')):
            # any address reference or mid-body reference (incl. the body's own jump table): fail closed
            print('  ' + ' '.join(line.split()[:2]) + ' open')
            continue
        m = LINE.match(line)
        if not m:
            continue
        kind, arch, member, fn, off = m.group(1), m.group(2), m.group(3), m.group(4), int(m.group(5), 16)
        if kind in ('REF', 'MID'):
            print('  %s %s:%s:%s+0x%x open' % (kind, arch, member, fn, off))
            continue
        # the CALL relocation sits on the auipc; the jalr follows it (callers.py)
        v = values_at(os.path.join(root, arch, member), fn, off, head[2])
        print('  %s %s:%s:%s+0x%x %s = %s' % (kind, arch, member, fn, off, head[2],
                                             ' | '.join(sorted(map(str, v)))))


if __name__ == '__main__':
    main()
