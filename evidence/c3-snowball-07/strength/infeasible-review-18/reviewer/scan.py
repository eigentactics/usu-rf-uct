# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 18 (infeasible-review-18); shipped unchanged otherwise.
import sys,struct,subprocess
from elftools.elf.elffile import ELFFile
E=sys.argv[1]; targets={int(a,16):n for a,n in (x.split('=') for x in sys.argv[2:])}
f=ELFFile(open(E,'rb'))
for s in f.iter_sections():
    if s['sh_type']!='SHT_PROGBITS' or not (s['sh_flags']&2): continue
    d=s.data(); base=s['sh_addr']
    for i in range(0,len(d)-3,2):
        v=struct.unpack_from('<I',d,i)[0]
        if v in targets: print(s.name,hex(base+i),targets[v])
