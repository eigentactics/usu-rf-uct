#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
"""Map pp_wdev_funcs table slots written by wdev_funcs_init (straight-line register tracking).
Tracks: a5=table after calloc; addi rX,rY,imm; lui/mv sym pairs; sw rs,off(rb)."""
import re,sys
lines=open(sys.argv[1]).read().splitlines()
reg={}; pend={}; out={}
for i,l in enumerate(lines):
    m=re.match(r'\s+([0-9a-f]+):\s+(\S+)\s*(.*)',l)
    r=re.search(r'R_RISCV_(HI20|LO12_I)\s+(\S+)',l)
    if r:
        # relocation applies to previous insn
        prev=lastins
        if r.group(1)=='HI20': reg[prev[1]]=('sym',r.group(2))
        else: reg[prev[1]]=('sym',r.group(2))
        continue
    if not m: continue
    op=m.group(2); args=m.group(3).split('#')[0].strip().split(',')
    lastins=(op,args[0] if args else None)
    if op=='mv' and len(args)==2 and args[0]!=args[1]: reg[args[0]]=reg.get(args[1])
    elif op=='addi' and len(args)==3:
        b=reg.get(args[1])
        reg[args[0]]=('tbl',b[1]+int(args[2])) if b and b[0]=='tbl' else None
    elif op=='sw':
        mm=re.match(r'(-?\d+)\((\w+)\)',args[1]); off=int(mm.group(1)); base=reg.get(mm.group(2)); src=reg.get(args[0])
        if base and base[0]=='tbl': out[base[1]+off]=src[1] if src and src[0]=='sym' else ('?',args[0])
    elif op in('jalr','auipc','li','lui','lw','lbu','sb','sh','andi','beqz','bnez','j') :
        if op in ('li','lw','lbu','andi','lui') and args: reg[args[0]]=None
    if m.group(1)=='6e': reg['a5']=('tbl',0)
for k in sorted(out): print(k,out[k])
