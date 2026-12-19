# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 30; shipped unchanged otherwise.
import sys, os, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import *
text = open(R + 'tdw.dis').read()
H = lambda es: [tuple(hex(x) if isinstance(x, int) else x for x in e) for e in es]
SP, S1 = 0x3fcf0000, 0x3fc90000
def check(text, label, crc=None, a5s=range(0x10000)):
    ins, rel, lab = parse(text, 'TOUCH_Deal_with')
    print(label, 'entries into [0xd9c,0xe14):', H(entries(ins, 0xd9c, 0xe14)))
    # crc result havoc: return exactly the value compared at 0xe04 (s3), i.e. the passing choice
    def crc_pass(m): m.st('a0', m.g('s3'))
    stub = crc or crc_pass
    vals = set(); taken = 0; reach = 0
    rnd = random.Random(30)
    for a5 in a5s:
        for flag121 in (0, 1):
            m = Machine(ins, rel, {}, {'esp_crc8': stub})
            m.st('sp', SP); m.st('s1', S1); m.st('s2', rnd.randrange(0x10000))
            m.sto(S1 + 34, 2, rnd.randrange(0x10000)); m.sto(S1 + 36, 2, a5 & 0xffff)
            m.st('a5', a5); m.st('a4', rnd.randrange(0x1000))
            m.sto(S1 + 121, 1, flag121); m.sto(S1 + 40, 1, 255)
            m.sto(SP + 40, 2, 0)
            end = m.run(0xd9c, {0x168, 0xe14}, watch={0xe10})
            for pc, t in m.trace:
                reach += 1; taken += t
                vals.add(m.mem[SP + 41])
    print('  e10 reached %d times; taken %d; sp+41 range at e08: %s..%s' % (reach, taken, min(vals) if vals else None, max(vals) if vals else None))
    print('  => 0xe10 taken reachable:', taken > 0)
# entry 0xd9c: a5 is the value of lhu 36(s1) on the only path (0xd90 bne); we also feed arbitrary 32-bit a5
check(text, 'REAL (all 16-bit a5)')
check(text, 'REAL (random 32-bit a5)', a5s=[(h << 16) | lo for h in random.Random(1).sample(range(1, 0x10000), 40) for lo in range(200, 420)])
check(mutate(text, 0xdbc, None), 'CONTROL-a 0xdbc bound check dropped')
def crc_store(m):
    m.mem[m.g('a0') + 1] = 0xff; m.st('a0', m.g('s3'))
check(text, 'CONTROL-b esp_crc8 stub stores 0xff to p[1] (sp+41)', crc=crc_store)
check(mutate(text, 0xdb8, 'li\ta3,200'), 'CONTROL-c 0xdb8 bound constant 104 -> 200')
