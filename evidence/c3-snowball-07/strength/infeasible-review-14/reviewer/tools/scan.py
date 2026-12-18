# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 14 (infeasible-review-14); shipped unchanged otherwise.
import re,sys
# conservative-ish scanner: per function, linear const propagation; never kill facts at labels.
TGT=0x3fcdf958
fn=None; regs={}; stack={}
insn=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
hdr=re.compile(r'^([0-9a-f]+) <(.+)>:$')
out=[]
refs=set()
def val(r): return regs.get(r)
for line in open(sys.argv[1]):
    m=hdr.match(line.strip())
    if m:
        fn=m.group(2); regs={}; stack={}; continue
    m=insn.match(line)
    if not m: continue
    addr,op,args=m.groups(); args=args.split('#')[0].strip(); a=[x.strip() for x in args.split(',')] if args else []
    def kill(r): regs.pop(r,None)
    if op in('lui','c.lui'):
        regs[a[0]]=('C',(int(a[1],16)<<12)&0xffffffff); continue
    if op in('addi','c.addi') and len(a)==3:
        v=val(a[1]); 
        if v is None: kill(a[0]); continue
        imm=int(a[2],0)
        if v[0]=='C': regs[a[0]]=('C',(v[1]+imm)&0xffffffff)
        else: regs[a[0]]=(v[0],v[1]+imm)
        if regs[a[0]]==('C',TGT): refs.add(fn); out.append((fn,addr,'ADDR-OF pp_wdev_funcs',line.strip()))
        continue
    if op in('mv','c.mv'):
        v=val(a[1]); 
        if v is None: kill(a[0])
        else: regs[a[0]]=v
        continue
    mm=re.match(r'(-?\d+)\((\w+)\)',a[-1]) if a else None
    if op in('lw','c.lw','c.lwsp') and mm:
        off=int(mm.group(1)); base=mm.group(2)
        if base=='sp' and off in stack: regs[a[0]]=stack[off]; out.append((fn,addr,'RELOAD '+str(stack[off]),line.strip())); continue
        v=val(base)
        if v and v[0]=='C' and (v[1]+off)&0xffffffff==TGT:
            refs.add(fn); regs[a[0]]=('T',0); out.append((fn,addr,'LOAD table ptr',line.strip())); continue
        if v and v[0]=='T':
            o=v[1]+off
            out.append((fn,addr,'LOAD slot %d'%o,line.strip()))
            regs[a[0]]=('S',o); continue
        kill(a[0]); continue
    if op in('sw','c.sw','c.swsp') and mm:
        off=int(mm.group(1)); base=mm.group(2); v=val(a[0])
        if base=='sp':
            if v and v[0] in 'TS': stack[off]=v; out.append((fn,addr,'SPILL '+str(v),line.strip()))
            else: stack.pop(off,None)
        elif v and v[0] in 'TS':
            out.append((fn,addr,'STORE-ESCAPE '+str(v),line.strip()))
        continue
    if op in('jalr','c.jalr','jr','c.jr'):
        r=a[0] if a else None
        v=val(r) if r else None
        if v and v[0]=='S': out.append((fn,addr,'CALL slot %d'%v[1],line.strip()))
        # calls clobber caller-saved
        if op in ('jalr','c.jalr') :
            for r2 in list(regs):
                if r2 in ('ra','t0','t1','t2','a0','a1','a2','a3','a4','a5','a6','a7','t3','t4','t5','t6'): kill(r2)
        continue
    if op in ('jal','call'):
        for r2 in list(regs):
            if r2 in ('ra','t0','t1','t2','a0','a1','a2','a3','a4','a5','a6','a7','t3','t4','t5','t6'): kill(r2)
        continue
    # other writes: kill destination
    if a and re.match(r'^[a-z]+\d*$',a[0]) and not op.startswith('b') and op not in('j','c.j','sb','sh','c.sw','sw'):
        kill(a[0])
for o in out: print(*o,sep='\t')
print('FUNCS', len(refs), file=sys.stderr)
