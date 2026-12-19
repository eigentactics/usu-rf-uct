# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
import re,sys
offs=set(int(x) for x in sys.argv[2].split(','))
fn=None; regs=set(); hits=[]
for l in open(sys.argv[1]):
    m=re.match(r'^([0-9a-f]+) <(\S+)>:',l)
    if m: fn=m.group(2); regs=set(); continue
    m=re.match(r'\s*([0-9a-f]+):\s+(\S+)\s+([^#]*)(#.*)?',l)
    if not m: continue
    op,args,cm=m.group(2),m.group(3).strip(),m.group(4) or ''
    a=[x.strip() for x in args.split(',')]
    if op=='lw' and 'net80211_funcs' in cm: regs.add(a[0]); continue
    if op=='lw' and len(a)==2:
        mm=re.match(r'(-?\d+)\((\w+)\)',a[1])
        if mm and mm.group(2) in regs and int(mm.group(1)) in offs:
            hits.append((fn,m.group(1),int(mm.group(1))))
        if a[0] in regs: regs.discard(a[0])
    elif a and op not in('sw','sb','sh','beq','bne','bnez','beqz','blt','bge','bltu','bgeu','j','jr','jalr','ret') and a[0] in regs:
        regs.discard(a[0])
for h in hits: print(*h)
