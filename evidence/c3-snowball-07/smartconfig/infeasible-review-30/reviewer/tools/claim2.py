# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 30; shipped unchanged otherwise.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import *
text = open(R + 'tdw.dis').read()
H = lambda es: [tuple(hex(x) if isinstance(x, int) else x for x in e) for e in es]
def check(text, band_values, label):
    ins, rel, lab = parse(text, 'TOUCH_Deal_with')
    print(label, 'entries into (0x1350,0x1362):', H(entries(ins, 0x1352, 0x1362)))
    hit = False
    for bv in band_values:
        for chan in range(256):
            def chm(m, bv=bv): m.st('a0', bv)
            m = Machine(ins, rel, {}, {'chm_get_band_from_chan': chm})
            m.st('s1', 0x3fc90000); m.sto(0x3fc90000 + 84, 1, chan)
            end = m.run(0x1350, {0x1362, 0x1372}, watch={0x135e})
            hit |= end == 0x1362
    print('  => 0x135e fallthrough reachable:', hit)
check(text, [1], 'REAL (premise A: band == 1)')
check(text, [0, 1, 2, 3], 'CONTROL-a premise dropped')
check(mutate(text, 0x135c, 'li\ta5,1'), [1], 'CONTROL-b mutated 0x135c li a5,1')
check(mutate(text, 0x1378, 'j\t135c <.Lx>'), [1], 'CONTROL-c entry finder: 0x1378 retargeted to 0x135c (skips call)')
