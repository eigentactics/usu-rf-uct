#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Census of the handlers posted to ieee80211_ioctl (the IPC dispatcher's msg->fn, msg+4).

    python3 -B ipccensus.py ALL.dis ARCHIVE.a... > ipc-census.txt

ALL.dis is `objdump -dr --no-show-raw-insn` of the pinned archives (all 17). A poster is any function with a
call or tail call to ieee80211_ioctl. Per poster, a linear scan tracks registers that hold the address of a
function symbol (a `lui`/`auipc` HI20 + LO12_I pair, or a `mv` of such a register) and reports each word store
`sw rX,4(rY)`: a handler when rX holds a function address, `NONCONST` otherwise. A NONCONST row needs
review (a wrapper that forwards a caller's function pointer). Function symbols are the T/t symbols of the
archives given. Every function address a poster materialises is listed too (a superset of its handlers).
The census for the run (dispatch/1 "handlers") is the union of the handler rows, reviewed NONCONST rows
resolved by hand.
"""
import collections
import re
import subprocess
import sys

dis, archives = sys.argv[1], sys.argv[2:]
FUNCS = set()
for a in archives:
    for l in subprocess.run(['riscv32-esp-elf-nm', '--defined-only', a], capture_output=True, text=True).stdout.splitlines():
        q = l.split()
        if len(q) == 3 and q[1] in 'Tt':
            FUNCS.add(q[2])
FN = re.compile(r'^[0-9a-f]+ <([^>]+)>:$')
INS = re.compile(r'^\s+([0-9a-f]+):\t(\S+)\t?([^#<]*)')
REL = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\t(\S+)')
body = collections.defaultdict(list)
cur = None
for l in open(dis):
    l = l.rstrip('\n')
    m = FN.match(l)
    if m:
        if not m[1].startswith('.L'):
            cur = m[1]
        continue
    if cur:
        body[cur].append(l)
posters = [f for f, ls in body.items() if any(re.search(r'R_RISCV_CALL(_PLT)?\tieee80211_ioctl$', x) for x in ls)]
rows, mats = [], collections.defaultdict(set)
for f in sorted(posters):
    hold, pend, last = {}, {}, None
    for l in body[f]:
        m = REL.match(l)
        if m:
            if m[2] in ('R_RISCV_HI20', 'R_RISCV_LO12_I') and m[3] in FUNCS:
                pend[m[2]] = m[3]
                if m[2] == 'R_RISCV_LO12_I':
                    mats[f].add(m[3])
                    if last:
                        hold[last] = m[3]
            continue
        m = INS.match(l)
        if not m:
            continue
        mn, ops = m[2], [o.strip() for o in m[3].split(',')] if m[3].strip() else []
        last = None
        if mn in ('mv', 'addi') and len(ops) >= 2:
            if ops[1] in hold and (mn == 'mv' or ops[-1] == '0'):
                hold[ops[0]] = hold[ops[1]]
            else:
                hold.pop(ops[0], None)
                last = ops[0]     # an `addi rd,rd,0`/`mv rd,rd` with a LO12_I relocation completes the address
            continue
        if mn == 'sw' and len(ops) == 2 and re.fullmatch(r'4\(\w+\)', ops[1]):
            rows.append((f, m[1], hold.get(ops[0], 'NONCONST sw %s,%s' % (ops[0], ops[1]))))
            continue
        if ops and mn not in ('sw', 'sh', 'sb') and not mn.startswith('b') and mn not in ('j', 'jr', 'ret'):
            hold.pop(ops[0], None)
print('# posters (call or tail call to ieee80211_ioctl): %d' % len(posters))
for f, a, h in rows:
    print('STORE4\t%s+0x%s\t%s' % (f, a, h))
for f in sorted(posters):
    print('MATERIALISED\t%s\t%s' % (f, ' '.join(sorted(mats[f])) or '-'))
hs = sorted({h for _, _, h in rows if not h.startswith('NONCONST')})
print('# handler census (constant stores to +4): %d: %s' % (len(hs), ' '.join(hs)))
print('# NONCONST stores to +4: %d (review)' % sum(1 for r in rows if r[2].startswith('NONCONST')))
