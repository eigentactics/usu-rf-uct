#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""guardnn.py (strength-ht, review 52) plus one rule, [P-abort-PMP] (review 70, approved 2026-12-22):

  after a data load or store `OP x, c(r)` with 0 <= c < 2048 and r not sp, r is NN (and so is every
  register holding a plain `mv` copy of r), unless the instruction's destination is r itself.

Why it is sound: if r held 0, the access address would be c < 0x20000000; ESP-IDF v6.1.1 locks PMP
entry 0 over [0, 0x20000000) with no permissions before any application code, so that access raises a
precise access fault and the execution ends in the panic handler (audit-a1222/libespnow/
PROOF-P-abort-pmp-null.md §1-3). Every execution that continues past the instruction therefore has
r != 0. Negative offsets are refused (0 - c wraps above 0x20000000). Atomics (`amo*`, `lr`, `sc`) and
non-memory instructions are left to guardnn's rules.

Everything else (CFG, joins, calls clobbering a0-a7/t0-t6/ra, copies, the guarded-value-plus-constant
and defined-object rules) is guardnn.py's, imported unmodified. Usage as guardnn.py / callers.py:

  python3 guardnn_pmp.py MEMBER.o FN CALL_HEX REG [--nn-entry a0,a1]
  python3 guardnn_pmp.py --callers TARGET REG [--nn-entry FN=a0,...] ARCHIVE.a...
"""
import os, re, runpy, sys
GN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../strength-ht/guardnn')
sys.path.insert(0, GN)
import guardnn

MEM = re.compile(r'^(-?\d+)\((\w+)\)$')
LOADS = {'lb', 'lh', 'lw', 'lbu', 'lhu', 'flw', 'fld'}
STORES = {'sb', 'sh', 'sw', 'fsw', 'fsd'}
_transfer = guardnn.transfer


def deref_base(i):
    """The base register of a data access with a non-negative offset below 2048, or None."""
    if i['mn'] not in LOADS | STORES or len(i['opsl']) < 2:
        return None
    m = MEM.match(i['opsl'][-1])
    if not m:
        return None
    c, r = int(m.group(1)), m.group(2)
    if r in ('sp', 'zero') or not 0 <= c < 2048:
        return None
    return r


def transfer(i, nn, luisym, eq=frozenset()):
    nn2, ls2, eq2 = _transfer(i, nn, luisym, eq)
    r = deref_base(i)
    if r is not None and i.get('dest') != r:
        nn2 = set(nn2) | {r} | {x for p in eq2 if r in p for x in p}
    return nn2, ls2, eq2


guardnn.transfer = transfer

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--callers':
        sys.modules['guardnn'] = guardnn
        sys.argv = [os.path.join(GN, 'callers.py')] + sys.argv[2:]
        runpy.run_path(sys.argv[0], run_name='__main__')
    else:
        member, fn, call, reg = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), sys.argv[4]
        nne = sys.argv[sys.argv.index('--nn-entry') + 1].split(',') if '--nn-entry' in sys.argv else []
        v, ins = guardnn.analyse(member, fn, call, reg, nne)
        print('%s %s+0x%x %s: %s' % (os.path.basename(member), fn, call, reg, v))
        sys.exit(0 if v == 'NN' else 1)
