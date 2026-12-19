#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reaching-constant value sets over one function's CFG (objdump -dr --disassemble=F).
usage: constset.py obj FUNC [store-pattern-regex]
Reports, at every `ret`, the value set of a0; at every store matching the pattern, the value set of the stored reg.
Values: ints, or symbolic tokens ('CALL:<callee>', 'LOAD', 'ARG:aN', 'OP')."""
import re,subprocess,sys
obj,fn=sys.argv[1],sys.argv[2]; pat=re.compile(sys.argv[3]) if len(sys.argv)>3 else None
d=subprocess.run(['riscv32-esp-elf-objdump','-dr','--no-show-raw-insn','--disassemble='+fn,obj],capture_output=True,text=True).stdout
d=d[d.index('<%s>:'%fn):]; d=d.split('\nDisassembly of section')[0]
ins=[];calls={}
for l in d.splitlines():
    m=re.match(r'\s+([0-9a-f]+):\s+(\S+)\s*([^#]*)',l)
    r=re.match(r'\s+([0-9a-f]+): R_RISCV_(CALL|CALL_PLT)\s+(\S+)',l)
    if r: calls[int(r.group(1),16)]=r.group(3); continue
    if m and not re.match(r'\s+[0-9a-f]+: R_',l):
        ins.append((int(m.group(1),16),m.group(2),[x.strip() for x in m.group(3).split(',')] if m.group(3).strip() else []))
idx={a:i for i,(a,_,_) in enumerate(ins)}
TOP=None
def tgt(arg):
    return int(arg.split()[0],16)
BR={'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','bltz','bgez','blez','bgtz'}
def succ(i):
    a,op,args=ins[i]
    if op=='j': return [idx[tgt(args[0])]]
    if op in('ret','jr'): return []
    if op in BR: return [idx[tgt(args[-1])]]+([i+1] if i+1<len(ins) else [])
    return [i+1] if i+1<len(ins) else []
ARGS=['a0','a1','a2','a3','a4','a5','a6','a7']
init={r:frozenset(['ARG:'+r]) for r in ARGS}
for r in ['s0','s1','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11']: init[r]=frozenset(['CALLER:'+r])
init['zero']=frozenset([0])
state={0:init}; work=[0]
def val(S,r): return S.get(r,frozenset(['UNK']))
def setr(S,r,v):
    S=dict(S); 
    if r!='zero': S[r]=frozenset(v) if len(v)<16 else frozenset(['MANY'])
    return S
report={}
while work:
    i=work.pop(); S=state[i]; a,op,args=ins[i]
    N=S
    if op=='li': N=setr(S,args[0],{int(args[1],0)})
    elif op=='mv': N=setr(S,args[0],val(S,args[1]))
    elif op=='addi':
        v=val(S,args[1]); k=int(args[2]); N=setr(S,args[0],{x+k if isinstance(x,int) else 'OP' for x in v})
    elif op=='zext.b':
        v=val(S,args[1]); N=setr(S,args[0],{x&255 if isinstance(x,int) else 'OP' for x in v})
    elif op in('jal','jalr') or (op=='auipc' and False):
        callee=calls.get(a-4,calls.get(a,'?'))
        N=dict(S)
        for r in ARGS+['t0','t1','t2','t3','t4','t5','t6','ra']: N.pop(r,None)
        N=setr(N,'a0',{'CALL:'+callee}); 
    elif op in('sb','sh','sw'):
        if pat and pat.search(f'{op}\t{",".join(args)}'): report.setdefault(('store',a,op,','.join(args)),set()).update(val(S,args[0]))
    elif op=='ret': report.setdefault(('ret',a),set()).update(val(S,'a0'))
    elif op in BR or op in('j','jr','auipc'): pass
    elif args: N=setr(S,args[0],{'LOAD' if op.startswith('l') else 'OP'})
    outs=[]
    for j in succ(i):
        NN=N
        taken = op in BR and j==idx.get(tgt(args[-1])) and not (j==i+1 and False)
        if op in('beqz','bnez'):
            if (op=='beqz')==taken: NN=setr(N,args[0],{0})
        elif op in('beq','bne') and len(args)==3:
            other=val(N,args[1]); 
            if (op=='beq')==taken and len(other)==1 and isinstance(next(iter(other)),int): NN=setr(N,args[0],set(other))
            other0=val(N,args[0])
            if (op=='beq')==taken and len(other0)==1 and isinstance(next(iter(other0)),int): NN=setr(NN,args[1],set(other0))
        outs.append((j,NN))
    for j,N in outs:
        old=state.get(j)
        if old is None: state[j]=N; work.append(j)
        else:
            M={r:old.get(r,frozenset())|N.get(r,frozenset()) for r in set(old)|set(N)}
            if M!=old: state[j]=M; work.append(j)
for k in sorted(report,key=str): print(k, sorted(map(str,report[k])))
