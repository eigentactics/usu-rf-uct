# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
import re,sys
# linear per-function scan: tag regs = *(SLOT) + k; report stores/loads through tag; flag stores hitting [LO,HI)
SLOT=int(sys.argv[2],16); LO=int(sys.argv[3]); HI=int(sys.argv[4])
fn=None; regs={}; stack={}
for l in open(sys.argv[1]):
    m=re.match(r'^([0-9a-f]+) <([^>]+)>:',l)
    if m: fn=m.group(2); regs={}; stack={}; continue
    m=re.match(r'\s*([0-9a-f]+):\s+(\S+)\s*([^#<]*)',l)
    if not m: continue
    a,op,ops=m.group(1),m.group(2),[x.strip() for x in m.group(3).split(',') if x.strip()]
    def setr(r,v):
        if v is None: regs.pop(r,None)
        else: regs[r]=v
    if op=='lui': setr(ops[0],('C',int(ops[1],0)<<12))
    elif op in ('addi','mv'):
        v=regs.get(ops[1]); imm=int(ops[2],0) if op=='addi' else 0
        if v and v[0]=='C': setr(ops[0],('C',(v[1]+imm)&0xffffffff))
        elif v and v[0]=='T': setr(ops[0],('T',v[1]+imm))
        else: setr(ops[0],None)
    elif op in ('add','sub','sh1add','sh2add','sh3add'):
        vs=[regs.get(x) for x in ops[1:3]]
        if any(v and v[0]=='T' for v in vs): print('DERIVED',fn,a,op,','.join(ops)); setr(ops[0],('T',None))
        else: setr(ops[0],None)
    elif op in ('lw','lbu','lhu','lb','lh'):
        mm=re.match(r'(-?\d+)\((\w+)\)',ops[1]); off=int(mm.group(1)); b=mm.group(2); v=regs.get(b)
        if b=='sp': setr(ops[0],stack.get(off))
        elif v and v[0]=='C' and ((v[1]+off)&0xffffffff)==SLOT and op=='lw': setr(ops[0],('T',0)); print('LOADSLOT',fn,a)
        else: setr(ops[0],None)
    elif op in ('sw','sh','sb'):
        mm=re.match(r'(-?\d+)\((\w+)\)',ops[1]); off=int(mm.group(1)); b=mm.group(2); v=regs.get(b)
        w={'sw':4,'sh':2,'sb':1}[op]
        if b=='sp': stack[off]=regs.get(ops[0])
        elif v and v[0]=='T':
            o=None if v[1] is None else v[1]+off
            tag='HIT' if (o is None or (o<HI and o+w>LO)) else 'store'
            print('STORE_'+tag,fn,a,op,','.join(ops),'off=',o)
        if regs.get(ops[0]) and regs[ops[0]][0]=='T' and b!='sp': print('ESCAPE_MEM',fn,a)
    elif op in ('jal','jalr','call'):
        for r in ['a0','a1','a2','a3','a4','a5','a6','a7']:
            if regs.get(r) and regs[r][0]=='T' and op!='jal' or (op=='jal' and regs.get(r) and regs[r][0]=='T'): print('ESCAPE_ARG',fn,a,r,regs[r]); break
        for r in ['ra','a0','a1','a2','a3','a4','a5','a6','a7','t0','t1','t2','t3','t4','t5','t6']: regs.pop(r,None)
    elif op.startswith('amo'): print('ATOMIC',fn,a)
    elif ops and re.match(r'^[a-z]\w*$',ops[0]) and not op.startswith('b') and op not in ('j','jr','ret','sw','sh','sb'):
        setr(ops[0],None)
