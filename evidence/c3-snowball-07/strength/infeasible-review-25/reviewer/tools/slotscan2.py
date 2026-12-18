#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 25 (infeasible-review-25); shipped unchanged otherwise.
"""ROM slot-reader scan v2: per function, linear (flow-insensitive) register tracking.
lui rd,0x3fce0 -> rd holds HI; lw rd,-1704(HI) or lw rd,0(addr) -> rd holds TABLE (pp_wdev_funcs=0x3fcdf958);
lw rd,OFF(TABLE) with OFF in the wanted set -> HIT. Registers are cleared on any other write.
Callee-saved holders survive calls; caller-saved (a*,t*,ra) are cleared at jal/jalr (conservative for
precision, so a COARSE pass also lists every unmatched `lw ..,OFF(reg)` in functions that load the table)."""
import re, sys, subprocess, collections
elf, offs = sys.argv[1], set(int(x) for x in sys.argv[2].split(','))
TABLE=0x3fcdf958
dis = subprocess.run(["riscv32-esp-elf-objdump","-d","--no-show-raw-insn",elf],capture_output=True,text=True).stdout
ins_re=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
fn=None; hi={}; table=set(); addr=set(); hits=[]; coarse=[]; tablefn=set(); pend=[]
callers_saved=lambda r: r.startswith('a') or r.startswith('t') or r=='ra'
for line in dis.splitlines():
    m=re.match(r'^([0-9a-f]+) <(.+)>:$',line)
    if m: fn=m[2]; hi={}; table=set(); addr=set(); continue
    m=ins_re.match(line)
    if not m or fn is None: continue
    pc,op,args=m.groups(); a=args.split('#')[0].strip(); ops=[x.strip() for x in a.split(',')] if a else []
    rd=ops[0] if ops else None
    if op=='lui':
        v=int(ops[1],16)<<12; hi[rd]=v; table.discard(rd); addr.discard(rd); continue
    if op=='addi' and len(ops)==3 and ops[1] in hi:
        v=(hi[ops[1]]+int(ops[2]))&0xffffffff
        for s in (hi,): pass
        table.discard(rd); hi.pop(rd,None)
        if v==TABLE: addr.add(rd)
        else: addr.discard(rd)
        continue
    if op in ('lw',):
        mm=re.match(r'(-?\d+)\((\w+)\)',ops[1]); off,base=int(mm[1]),mm[2]
        eff = (hi[base]+off)&0xffffffff if base in hi else None
        if base in table and off in offs: hits.append((fn,pc,off,line.strip()))
        elif off in offs: pend.append((fn,pc,off,line.strip()))
        hi.pop(rd,None); addr.discard(rd)
        if eff==TABLE or (base in addr and off==0): table.add(rd); tablefn.add(fn)
        else: table.discard(rd)
        continue
    if op=='mv' and len(ops)==2:
        for s in (table,addr):
            if ops[1] in s: s.add(rd)
            else: s.discard(rd)
        if ops[1] in hi: hi[rd]=hi[ops[1]]
        else: hi.pop(rd,None)
        continue
    if op in ('jal','jalr','call'):
        for s in (table,addr): 
            for r in list(s):
                if callers_saved(r): s.discard(r)
        for r in list(hi):
            if callers_saved(r): hi.pop(r)
        continue
    if rd and not op.startswith('b') and op not in ('sw','sb','sh','j','jr','ret','c.j','fence','ecall','ebreak','mret','wfi'):
        table.discard(rd); addr.discard(rd); hi.pop(rd,None)
for h in hits: print("HIT",*h,sep='\t')
for p in pend:
    if p[0] in tablefn: print("UNMATCHED",*p,sep='\t')
