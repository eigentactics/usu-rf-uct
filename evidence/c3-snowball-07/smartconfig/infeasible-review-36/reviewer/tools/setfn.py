# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
import re,sys
# find calls through g_osi_funcs_p slot 236 (_timer_setfn) and report the a1 function symbol set nearby
for p in sys.argv[1:]:
    fn=None; lines=[]
    def flush():
        a1=None
        for i,l in enumerate(lines):
            m=re.search(r'R_RISCV_(HI20|LO12_I)\s+(\S+)',l)
            if m and i>0 and re.search(r'\s(lui|mv|addi)\s+a1,',lines[i-1]): a1=m.group(2)
            if re.search(r'lw\s+(\w+),236\((\w+)\)',l):
                print(p.split('_')[-1], fn, 'setfn cb~', a1)
    for l in open(p):
        m=re.match(r'^[0-9a-f]+ <([^.>][^>]*)>:',l)
        if m:
            if fn: flush()
            fn=m.group(1); lines=[]; continue
        if 'RELAX' not in l: lines.append(l)
    if fn: flush()
