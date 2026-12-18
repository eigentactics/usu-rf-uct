#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 23 (infeasible-review-23); shipped unchanged otherwise.
"""Map table offsets -> stored symbol in wdev_funcs_init (objdump -dr, RELAX lines removed).
Table pointer: a5 after 'mv a5,a0' at 0x6e. Tracks addi-derived table pointers and %lo symbol loads.
Linear walk; prints any branch/label so a human can check paths."""
import re,sys
from collections import defaultdict
reg={}; out=defaultdict(set); last=None; started=False; notes=[]
for l in open(sys.argv[1]):
    l=l.rstrip('\n')
    r=re.match(r'\s+([0-9a-f]+): (R_RISCV_\w+)\t(\S+)',l)
    if r:
        if r.group(2)=='R_RISCV_LO12_I' and last: reg[last]=('SYM',r.group(3))
        if r.group(2)=='R_RISCV_HI20' and last: reg[last]=('HI',r.group(3))
        continue
    if re.match(r'^[0-9a-f]+ <',l): notes.append('LABEL '+l); continue
    m=re.match(r'\s+([0-9a-f]+):\t(\S+)\t?([^#]*)',l)
    if not m: continue
    a=int(m.group(1),16); mn=m.group(2); ops=[o.strip() for o in m.group(3).split(',')] if m.group(3).strip() else []
    last=None
    if a==0x6e: reg['a5']=('T',0); started=True; continue
    if not started: continue
    if mn in('mv','addi'):
        k=int(ops[2],0) if mn=='addi' else 0
        v=reg.get(ops[1])
        reg[ops[0]]=('T',v[1]+k) if v and v[0]=='T' else (v if (mn=='mv' and v) else None)
        last=ops[0]
    elif mn=='lui': reg[ops[0]]=None; last=ops[0]
    elif mn=='sw':
        mm=re.match(r'(-?\d+)\((\w+)\)',ops[1]); b=reg.get(mm.group(2))
        if b and b[0]=='T': out[b[1]+int(mm.group(1))].add(str(reg.get(ops[0])))
        else: notes.append('NONTABLE STORE %x %s base=%s'%(a,ops,b))
    elif mn in('ret','jalr','jal','j') or mn.startswith('b'): notes.append('CTRL %x %s %s'%(a,mn,ops)); 
    else:
        if ops: reg[ops[0]]=None
    if mn=='ret': break
for k in sorted(out): print(k,sorted(out[k]))
print('\n'.join(notes),file=sys.stderr)
