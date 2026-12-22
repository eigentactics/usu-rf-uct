#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Explore every path of retail set_rx_gain_cal_iq from 0x116 (outer-loop init) to ret,
interpreting the disassembly. All memory/MMIO loads, call results and arguments are unknown
(None) and any branch on an unknown forks both ways. Callees preserve s0-s11/sp (psABI);
they clobber a0-a7, t0-t6, ra. Reports whether pc 0x242 (bge 120,att fall-through) is reachable,
and the max value of s11 observed at 0x23e."""
import re, sys, subprocess
obj=sys.argv[1]
txt=subprocess.run(['riscv32-esp-elf-objdump','-d','--disassemble=set_rx_gain_cal_iq',obj],capture_output=True,text=True).stdout
ins={}
on=False
for ln in txt.splitlines():
    if '<set_rx_gain_cal_iq>:' in ln: on=True; continue
    if on and ln.startswith('Disassembly'): break
    m=re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$',ln)
    if on and m:
        ops=[o.strip() for o in m.group(4).split('#')[0].split(',')] if m.group(4).strip() else []
        ins[int(m.group(1),16)]=(m.group(3),ops,len(m.group(2))//2)
order=sorted(ins)
nxt={a:(order[i+1] if i+1<len(order) else None) for i,a in enumerate(order)}
def sx(v,b): 
    v&=(1<<b)-1
    return v-(1<<b) if v>>(b-1) else v
CLOB=[f'a{i}' for i in range(8)]+[f't{i}' for i in range(7)]+['ra']
def tgt(o): return int(o.split()[0],16)
seen=set(); stack=[(0x116,(('s1',None),))]
reach242=False; maxatt=None; atts=set(); paths=0
def run(pc,R):
    global reach242,maxatt,paths
    while True:
        key=(pc,tuple(sorted(R.items())))
        if key in seen: return
        seen.add(key)
        if pc==0x242: reach242=True
        if pc==0x23e and R.get('s11') is not None: atts.add(R['s11'])
        mn,ops,sz=ins[pc]; g=lambda r: 0 if r=='zero' else R.get(r)
        n=nxt[pc]
        def setr(r,v): 
            if r!='zero': R[r]=None if v is None else sx(v,32)
        if mn=='li': setr(ops[0],int(ops[1],0))
        elif mn=='mv': setr(ops[0],g(ops[1]))
        elif mn=='addi':
            v=g(ops[1]); setr(ops[0],None if v is None else v+int(ops[2],0))
        elif mn in('slli','srai','srli','andi','zext.b','ori','xori'):
            v=g(ops[1])
            if v is None: setr(ops[0],None)
            else:
                v&=0xffffffff
                if mn=='slli': v=v<<int(ops[2],0)
                elif mn=='srai': v=sx(v,32)>>int(ops[2],0)
                elif mn=='srli': v=v>>int(ops[2],0)
                elif mn=='andi': v=v&(int(ops[2],0)&0xffffffff)
                elif mn=='zext.b': v=v&0xff
                setr(ops[0],v)
        elif mn=='lui': setr(ops[0],int(ops[1],0)<<12)
        elif mn in('add','or','and','sub'):
            a,b=g(ops[1]),g(ops[2])
            setr(ops[0],None if a is None or b is None else {'add':a+b,'or':a|b,'and':a&b,'sub':a-b}[mn])
        elif mn in('lw','lbu','lhu','lb','lh'): setr(ops[0],None)
        elif mn in('sw','sh','sb'): pass
        elif mn in('jalr','jal','auipc'):
            if mn=='auipc': setr(ops[0],None)
            else:
                for r in CLOB: R[r]=None
        elif mn=='ret': paths+=1; return
        elif mn=='j': n=tgt(ops[0])
        elif mn in('beqz','bnez','blez','bgez','bltz','bgtz','beq','bne','blt','bge','bltu','bgeu'):
            if mn in('beqz','bnez','blez','bgez','bltz','bgtz'):
                a=g(ops[0]); b=0; t=tgt(ops[1])
            else:
                a=g(ops[0]); b=g(ops[1]); t=tgt(ops[2])
            if a is None or b is None: c=None
            else:
                c={'beqz':a==0,'bnez':a!=0,'blez':a<=0,'bgez':a>=0,'bltz':a<0,'bgtz':a>0,'beq':a==b,'bne':a!=b,
                   'blt':a<b,'bge':a>=b,'bltu':(a&0xffffffff)<(b&0xffffffff),'bgeu':(a&0xffffffff)>=(b&0xffffffff)}[mn]
            if c is None:
                run(t,dict(R)); 
            elif c: n=t
        else:
            raise SystemExit(f'unhandled {pc:x} {mn} {ops}')
        if n is None: return
        pc=n
sys.setrecursionlimit(100000)
run(int(sys.argv[2],0) if len(sys.argv)>2 else 0x116,{'sp':0x3fc80000})
print(f'obj={obj} reach_0x242={reach242} att_values_at_0x23e={sorted(atts)} max={max(atts)} states={len(seen)} ret_paths={paths}')
