# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# From the signal-6 verification (coordinator-run private verifier, 2026-12-20); copied unchanged below.
import re,sys
# flow-insensitive: regs defined by lw r,44(x) (or mv from such) in a function; flag stores at off 4 (sb/sh/sw) with such base
for f in sys.argv[1:]:
    fn=None; ins=[]
    def flush():
        t=set()
        for _ in range(3):
            for a,op,ar in ins:
                p=ar.split(',')
                if op=='lw' and len(p)==2 and re.match(r'44\(',p[1]): t.add(p[0])
                if op=='mv' and len(p)==2 and p[1] in t: t.add(p[0])
        for a,op,ar in ins:
            m=re.match(r'(\w+),4\((\w+)\)$',ar)
            if op in('sb','sh','sw') and m and m.group(2) in t and m.group(2)!='sp':
                print(f.split('/')[-1],fn,a,op,ar)
    for l in open(f):
        m=re.match(r'^([0-9a-f]{8}) <(.*)>:',l)
        if m and not m.group(2).startswith('.L') and '+0x' not in m.group(2):
            flush(); fn=m.group(2); ins=[]; continue
        m=re.match(r'^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*([^#\s]*)',l)
        if m: ins.append((m.group(1),m.group(2),m.group(3)))
    flush()
