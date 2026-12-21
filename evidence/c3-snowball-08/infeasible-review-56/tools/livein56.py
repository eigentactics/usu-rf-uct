#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""review 56: is REG live-in at FN entry? DFS over the body's CFG; a call (jal/jalr ra) counts as reading a0-a7
(conservative); a tail (jr / auipc+jr) counts as reading a0-a7 too. usage: livein56.py OBJ FN REG"""
import re, subprocess, sys
o, fn, reg = sys.argv[1:4]
out = subprocess.run(['riscv32-esp-elf-objdump','-d','-r','--disassemble='+fn,o],capture_output=True,text=True).stdout
ins={}; order=[]; inside=False
for l in out.splitlines():
    m=re.match(r'^([0-9a-f]+) <([^>]+)>:$',l)
    if m:
        if m.group(2)==fn: inside=True
        elif inside and not m.group(2).startswith('.L'): break
        continue
    m=re.match(r'^\s+([0-9a-f]+):\t[0-9a-f ]+?\s*\t(\S+)\s*(.*)$',l)
    if inside and m:
        a=int(m.group(1),16); ops=re.sub(r'<[^>]*>','',m.group(3).split('#')[0]).strip()
        ins[a]=(m.group(2),[x.strip() for x in ops.split(',')] if ops else []); order.append(a)
ARGS={'a0','a1','a2','a3','a4','a5','a6','a7'}
def regs_in(x): return set(re.findall(r'\b(?:zero|ra|sp|gp|tp|t[0-6]|s1[01]|s[0-9]|a[0-7])\b', x))
seen=set(); stack=[order[0]]; live=[]
while stack:
    a=stack.pop()
    if a in seen or a not in ins: continue
    seen.add(a); mn,o2=ins[a]; k=order.index(a); nxt=order[k+1] if k+1<len(order) else None
    srcs=set(); dst=None
    if mn in ('sw','sh','sb') or mn.startswith('b') and mn not in ('bclr','bset','binv','bext'):
        for x in o2[:-1] if mn.startswith('b') else o2: srcs|=regs_in(x)
    elif mn in ('jalr','jal'):
        srcs|=ARGS|regs_in(','.join(o2))
    elif mn in ('jr','ret'):
        srcs|=ARGS|regs_in(','.join(o2))
    elif mn=='j': pass
    else:
        dst=o2[0] if o2 else None
        for x in o2[1:]: srcs|=regs_in(x)
    if reg in srcs: live.append('%x %s %s'%(a,mn,','.join(o2))); continue
    if dst==reg: continue
    if mn in ('ret','jr'): continue
    succ=[]
    if mn=='j': succ=[int(o2[0],16)]
    elif mn.startswith('b') and mn not in ('bclr','bset','binv','bext'): succ=[int(o2[-1],16), nxt]
    else: succ=[nxt]
    stack+= [s for s in succ if s is not None]
print(fn, reg, 'LIVE-IN' if live else 'dead-at-entry', live[:3])
