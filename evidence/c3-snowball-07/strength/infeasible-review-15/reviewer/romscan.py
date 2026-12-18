# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
import re,sys
# within each ROM function, track regs that hold the value loaded from [0x3fcdf958] (pp_wdev_funcs ptr)
# and the address 0x3fcdf958 itself; flag lw rd, OFF(base) with base==TBL.
SLOT=int(sys.argv[2],16)
fn=None; regs={}
for l in open(sys.argv[1]):
    m=re.match(r'^([0-9a-f]+) <([^>]+)>:',l)
    if m: fn=m.group(2); regs={}; continue
    m=re.match(r'\s*([0-9a-f]+):\s+(\S+)\s*([^#<]*)',l)
    if not m: continue
    a,op,ops=m.group(1),m.group(2),[x.strip() for x in m.group(3).split(',') if x.strip()]
    def setr(r,v):
        if v is None: regs.pop(r,None)
        else: regs[r]=v
    if op=='lui':
        setr(ops[0],('C',int(ops[1],0)<<12))
    elif op in ('addi','mv'):
        src=ops[1]; imm=int(ops[2],0) if op=='addi' else 0
        v=regs.get(src)
        setr(ops[0],('C',(v[1]+imm)&0xffffffff) if v and v[0]=='C' else (v if v and imm==0 else None))
    elif op in ('lw','lbu','lhu','lb','lh'):
        mm=re.match(r'(-?\d+)\((\w+)\)',ops[1]); off=int(mm.group(1)); b=mm.group(2)
        v=regs.get(b)
        if v and v[0]=='C' and ((v[1]+off)&0xffffffff)==SLOT and op=='lw':
            setr(ops[0],('T',0))
        elif v and v[0]=='T':
            print(fn,a,op,','.join(ops)); setr(ops[0],None)
        else: setr(ops[0],None)
    elif op in ('jal','jalr','call'):
        for r in ['ra','a0','a1','a2','a3','a4','a5','a6','a7','t0','t1','t2','t3','t4','t5','t6']: regs.pop(r,None)
    elif ops and re.match(r'^[a-z]\w*$',ops[0]) and not op.startswith('b') and not op.startswith('s') and op not in ('j','jr','ret'):
        setr(ops[0],None)
