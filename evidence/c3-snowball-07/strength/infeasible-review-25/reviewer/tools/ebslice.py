#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 25 (infeasible-review-25); shipped unchanged otherwise.
"""Backward slice of the first-argument register (eb) at each call to TARGETS in an object.
Linear within the function (no CFG): walks back from the call, following mv chains.
Classifies the source: ARG(aN at entry), CONST0, CALLRET(fn) (unchecked return), LOAD(off(base))
and reports whether a beqz/bnez/beq/bne on the slice register appears between the definition and
the call (CHECKED) or not (UNCHECKED). It also reports DEREF-FIRST if the slice register is used as a
load base before the call (the author's criterion)."""
import re, sys, subprocess
obj = sys.argv[1]
EBREG={'ppEnqueueTxDone':'a0','lmacTxDone':'a0','ppDiscardMPDU':'a0','lmacRecycleMPDU':'a1','lmacDiscardMSDU':'a1','lmacDiscardAgedMSDU':'a1'}
targets=set(sys.argv[2].split(','))
txt = subprocess.run(["riscv32-esp-elf-objdump","-dr","--no-show-raw-insn",obj],capture_output=True,text=True).stdout
funcs={}; cur=None
for line in txt.splitlines():
    m=re.match(r'^[0-9a-f]+ <(.+)>:$',line)
    if m and not m[1].startswith('.L'): cur=m[1]; funcs[cur]=[]; continue
    if cur is None: continue
    m=re.match(r'^\s+([0-9a-f]+):\s+(R_RISCV_\S+)\s+(\S+)',line)
    if m: funcs[cur].append(('R',int(m[1],16),m[2],m[3])); continue
    m=re.match(r'^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$',line)
    if m: funcs[cur].append(('I',int(m[1],16),m[2],m[3].split('#')[0].strip()))
for fn,items in funcs.items():
    ins=[x for x in items if x[0]=='I']
    for r in items:
        if r[0]!='R' or not r[2].startswith('R_RISCV_CALL'): continue
        if r[3] not in targets: continue
        # index of the auipc at reloc offset
        idx=[i for i,x in enumerate(ins) if x[1]==r[1]][0]
        reg=EBREG.get(r[3],'a0'); checked=False; deref=False; src=None; path=[]
        for j in range(idx-1,-1,-1):
            _,pc,op,a=ins[j]; ops=[s.strip() for s in a.split(',')] if a else []
            if op in('beqz','bnez') and ops[0]==reg: checked=True
            if op in('beq','bne') and reg in ops[:2] and 'zero' in ops[:2]: checked=True
            if op.startswith('l') and len(ops)>1 and re.search(r'\((%s)\)'%reg,ops[1]): deref=True
            if op in ('auipc',) : 
                # previous call: if slicing a caller-saved reg defined by its return
                if reg in('a0',) and j>0 and any(x[0]=='R' and x[1]==pc and x[2].startswith('R_RISCV_CALL') for x in items):
                    callee=[x[3] for x in items if x[0]=='R' and x[1]==pc and x[2].startswith('R_RISCV_CALL')][0]
                    src=f'CALLRET({callee})'; break
                continue
            if op in('beqz','bnez','beq','bne'): continue
            if op=='sw' and reg.startswith('SP') and ops[1]==reg[2:]: path.append(f'{pc:x}:spill<-{ops[0]}'); reg=ops[0]; continue
            if not ops or ops[0]!=reg or op in('sw','sb','sh'): continue
            if op=='mv': path.append(f'{pc:x}:{reg}<-{ops[1]}'); reg=ops[1]; continue
            if op=='li' and ops[1]=='0': src='CONST0'; break
            if op=='lw' and ops[1].endswith('(sp)'): path.append(f'{pc:x}:{reg}<-{ops[1]}'); reg='SP'+ops[1]; continue
            if op in('lw','lbu','lhu','lb','lh'): src=f'LOAD({ops[1]})'; path.append(f'{pc:x}'); break
            src=f'OTHER({op} {a})'; break
        if src is None: src=f'ARG({reg})'
        verdict='NONNULL-CHECKED' if checked else ('POSSIBLY-NULL' if src=='CONST0' or src.startswith('CALLRET') else ('RECURSE-TO-CALLERS' if src.startswith('ARG') else 'OPEN-INVARIANT'))
        print(f'{fn}+{r[1]:#x} -> {r[3]}: src={src} checked={checked} deref_first={deref} path={path} => {verdict}')
