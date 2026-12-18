# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 23 (infeasible-review-23); shipped unchanged otherwise.
import sys
from elftools.elf.elffile import ELFFile
targets={int(x,16) for x in sys.argv[2].split(',')}
f=ELFFile(open(sys.argv[1],'rb'))
for s in f.iter_sections():
    if s['sh_type']!='SHT_PROGBITS': continue
    d=s.data(); b=s['sh_addr']
    for i in range(0,len(d)-3):
        v=int.from_bytes(d[i:i+4],'little')
        if v in targets: print(s.name, hex(b+i), hex(v), 'aligned' if (b+i)%4==0 else 'unaligned')
