#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Interpret the header-path instructions of sc_recv_completed straight from objdump text,
over all values of header bytes b0..b4 (b4 all 256 -> band 0..3; b0..b2 sampled exhaustively
for 7-bit parts that feed only a4/a2/a0 sums), and record which arms of each branch are taken.
usage: hdrsim.py DISFILE START END SITE [mutation 'addr:newtext' ...]"""
import re,sys,itertools,collections
dis,start,end,site=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16),int(sys.argv[4],16)
muts={int(m.split(':',1)[0],16):m.split(':',1)[1] for m in sys.argv[5:] if not m.startswith('exit=')}
exits={int(x,16) for m in sys.argv[5:] if m.startswith('exit=') for x in m[5:].split(',')}
ins={}
for l in open(dis):
    m=re.match(r'\s+([0-9a-f]+):\s+(\S+)\s*([^#]*)',l)
    if m and not m.group(2).startswith("R_RISCV"): ins[int(m.group(1),16)]=(m.group(2),[x.strip() for x in m.group(3).split(',') if x.strip()])
for a,t in muts.items():
    op,*rest=t.split(None,1); ins[a]=(op,[x.strip() for x in (rest[0] if rest else '').split(',') if x.strip()])
addrs=sorted(ins)
def nxt(a): return addrs[addrs.index(a)+1]
M=0xffffffff
def run(stack,regs0,entry):
    R=collections.defaultdict(int,regs0); mem={}
    pc=entry; trace=[]
    for _ in range(200):
        if not(start<=pc<=end) or pc in exits: return pc,trace
        op,a=ins[pc]; g=lambda r:R[r] if r!='zero' else 0
        def imm(x): return int(x,0)
        tgt=None
        if op=='lbu':
            off,base=re.match(r'(-?\d+)\((\w+)\)',a[1]).groups()
            R[a[0]]=stack[int(off)] if base=='sp' else mem.get(('h',base,int(off)),0)
        elif op=='lw': R[a[0]]=0x3fc80000 if a[1].endswith('(s0)') else 0
        elif op=='lui': R[a[0]]=(imm(a[1])<<12)&M
        elif op=='li': R[a[0]]=imm(a[1])&M
        elif op=='mv': R[a[0]]=g(a[1])
        elif op=='add': R[a[0]]=(g(a[1])+g(a[2]))&M
        elif op=='addi': R[a[0]]=(g(a[1])+imm(a[2]))&M
        elif op=='andi': R[a[0]]=g(a[1])&(imm(a[2])&M)
        elif op=='srli': R[a[0]]=g(a[1])>>imm(a[2])
        elif op=='srai':
            v=g(a[1]); v=v-(1<<32) if v>>31 else v; R[a[0]]=(v>>imm(a[2]))&M
        elif op=='zext.b': R[a[0]]=g(a[1])&0xff
        elif op in('sb',): pass
        elif op in('bne','beq','bgeu','bltu'):
            x,y=g(a[0]),g(a[1]); t=int(a[2].split()[0],16)
            c={'bne':x!=y,'beq':x==y,'bgeu':x>=y,'bltu':x<y}[op]
            trace.append((pc,c))
            if c: pc=t; continue
        elif op=='j': pc=int(a[0].split()[0],16); continue
        else: raise SystemExit('unsupported %s at %x'%(op,pc))
        pc=nxt(pc)
    return None,trace
seen=collections.defaultdict(set); bandseen=collections.defaultdict(set)
for b4 in range(256):
  for b0,b1,b2 in itertools.product((0,1,127,128,255),repeat=3):
    stack={i:0 for i in range(0,64)}; stack.update({40:b0,41:b1,42:b2,43:0x5a,44:b4})
    exitpc,tr=run(stack,{'s3':0,'s1':0},start)
    for pc,c in tr:
        seen[pc].add(c)
        if pc==site: bandseen[c].add((b4>>1)&3)
print('site %x arms seen: %s'%(site,sorted(seen[site])))
print('  taken   (branch) bands:',sorted(bandseen[True]))
print('  not-taken (fall) bands:',sorted(bandseen[False]))
print('  reachable:',bool(seen[site]))
