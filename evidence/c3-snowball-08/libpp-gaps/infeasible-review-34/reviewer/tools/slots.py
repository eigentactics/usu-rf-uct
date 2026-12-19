# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
# linear walk of wdev_funcs_init disassembly; track regs that are BASE+k (BASE=alloc result in a5 at 0x6e)
lines=open(sys.argv[1]).read().splitlines()
regs={}; sym={} ; pending={}
out=[]
for ln in lines:
    r=re.match(r'\s+([0-9a-f]+): (R_RISCV_\w+)\s+(\S+)',ln)
    if r and r.group(2) in('R_RISCV_HI20','R_RISCV_LO12_I'): pending[int(r.group(1),16)]=r.group(3)
for ln in lines:
    m=re.match(r'\s+([0-9a-f]+):\s+(\S+)\s*(.*)',ln)
    r=re.match(r'\s+([0-9a-f]+): (R_RISCV_\w+)\s+(\S+)',ln)
    if r:
        a,t,s=r.groups()
        if t in('R_RISCV_HI20','R_RISCV_LO12_I'): pending[int(a,16)]=s
        continue
    if not m: continue
    addr=int(m.group(1),16); op=m.group(2); args=[x.strip() for x in m.group(3).split('#')[0].split(',')] if m.group(3) else []
    if addr==0x6e: regs['a5']=0; continue
    if addr<0x6e: continue
    if op in('beqz','bnez','beq','bne','j','bltu','bgeu','blt','bge','jal','jalr','ret','jr'): out.append(f'{addr:#x} CONTROL {op} {m.group(3)}')
    if op=='mv' and len(args)==2:
        d,s=args
        if s in regs and addr not in pending: regs[d]=regs[s]
        elif addr in pending: sym[d]=pending[addr]; regs.pop(d,None)
        else: regs.pop(d,None)
    elif op=='addi':
        d,s,k=args
        if s in regs: regs[d]=regs[s]+int(k)
        elif addr in pending: sym[d]=pending[addr]; regs.pop(d,None)
        else: regs.pop(d,None)
    elif op=='lui':
        regs.pop(args[0],None)
    elif op=='sw':
        v,mem=args; mm=re.match(r'(-?\d+)\((\w+)\)',mem); off,b=int(mm.group(1)),mm.group(2)
        if b in regs: out.append(f'{addr:#x} slot+{regs[b]+off} <- {sym.get(v,v)}')
    elif op in('li','lw','lbu','add','sub','and','andi','or'):
        regs.pop(args[0],None)
print('\n'.join(out))
