# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 30; shipped unchanged otherwise.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import *
text = open(R + 'src.dis').read()
def check(text, domain, label):
    ins, rel, lab = parse(text, 'sc_recv_completed')
    print(label, 'entries into [0x3ac,0x3b2):', [tuple(hex(x) if isinstance(x,int) else x for x in e) for e in entries(ins, 0x3ac, 0x3b2)])
    res = set()
    for w in domain:
        NVS = 0x3fc80000
        m = Machine(ins, rel, {'g_wifi_nvs': 0x3fc00000}, {})
        m.sto(0x3fc00000, 4, NVS); m.sto(NVS + 1480, 4, w)
        m.st('s4', 0x1000)  # s4 holds lui 0x1 at 0x126 on all paths to 0x20a
        end = m.run(0x216, {0x22c, 0x262, 0x3b2}, watch={0x228, 0x3ae})
        res.add((w, tuple(m.trace), hex(end)))
    for r in sorted(res): print('  word=%d trace=%s end=%s' % r)
    ft = [r for r in res if r[2] == '0x3b2']
    print('  => 0x3ae fallthrough reachable:', bool(ft))
check(text, [0, 1], 'REAL (B prime: word in {0,1})')
check(text, [0, 1, 2, 3, 4, 0xffffffff], 'CONTROL-a premise dropped')
check(mutate(text, 0x3ac, 'li\ta4,0'), [0, 1], 'CONTROL-b mutated 0x3ac li a4,0')
