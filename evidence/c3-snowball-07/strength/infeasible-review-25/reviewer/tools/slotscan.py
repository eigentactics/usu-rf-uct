#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 25 (infeasible-review-25); shipped unchanged otherwise.
"""Over-approximate scan of ROM disassembly for loads from pp_wdev_funcs slots.
A register 'holds the table' after `lw rd,..  # 3fcdf958 <pp_wdev_funcs>` (objdump annotates the
absolute address) and also after `lw rd,0(rs)` where rs holds &pp_wdev_funcs (lui+addi to 3fcdf958).
Holding is cleared when the register is otherwise written. Control flow ignored (flow-insensitive per
linear order) -> may miss reg reuse across branches; a coarse second pass lists every lw OFF(...) in
functions that mention pp_wdev_funcs at all."""
import re, sys, subprocess, collections
elf, offs = sys.argv[1], set(int(x) for x in sys.argv[2].split(','))
dis = subprocess.run(["riscv32-esp-elf-objdump","-d","--no-show-raw-insn",elf],capture_output=True,text=True).stdout
fn=None; held=set(); addr_held=set(); hits=collections.defaultdict(list); coarse=collections.defaultdict(list); mentions=set()
ins_re=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
for line in dis.splitlines():
    m=re.match(r'^([0-9a-f]+) <(.+)>:$',line)
    if m: fn=m[2]; held=set(); addr_held=set(); continue
    m=ins_re.match(line)
    if not m or fn is None: continue
    addr,op,args=m.groups()
    a=args.split('#')[0].strip(); ops=[x.strip() for x in a.split(',')] if a else []
    if 'pp_wdev_funcs' in args: mentions.add(fn)
    rd=ops[0] if ops else None
    if op in ('lw','c.lw'):
        mm=re.match(r'(-?\d+)\((\w+)\)',ops[1])
        off,base=int(mm[1]),mm[2]
        if base in held and off in offs: hits[fn].append((addr,off,line.strip()))
        if '<pp_wdev_funcs>' in args and 'lw' in op: held.add(rd); addr_held.discard(rd); continue
        if base in addr_held and off==0: held.add(rd); continue
        if off in offs: coarse[fn].append((addr,line.strip()))
    elif op in ('addi','mv') and '<pp_wdev_funcs>' in args:
        addr_held.add(rd); held.discard(rd); continue
    elif op=='mv' and len(ops)==2 and ops[1] in held:
        held.add(rd); continue
    if rd and op not in ('sw','sb','sh','beqz','bnez','beq','bne','blt','bge','bltu','bgeu','j','jr','ret','jal' ) and not op.startswith('b'):
        held.discard(rd); addr_held.discard(rd)
    if op in ('jal','jalr') : pass
for fn in sorted(hits):
    for h in hits[fn]: print("HIT",fn,*h,sep='\t')
for fn in sorted(coarse):
    if fn in mentions and fn not in hits:
        for c in coarse[fn]: print("COARSE",fn,*c,sep='\t')
