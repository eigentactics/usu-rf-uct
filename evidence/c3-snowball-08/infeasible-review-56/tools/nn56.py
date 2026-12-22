#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""review-52 independent must-non-NULL check. usage: nn52.py MEMBER.o FN CALLJALR_HEX REG [ENTRYREG,...]
Forward must-analysis; NN facts: non-NULL arm of beqz/bnez/beq/bne x,zero; mv from NN; addi rd,sp,imm.
Calls (jal/jalr with ra) kill ra,t*,a*. Any other write kills. Aborts on indirect jr (non-tail), unknown jump.
Also checks the body is whole: last insn end == section size."""
import re, subprocess, sys
OD='riscv32-esp-elf-objdump'
member, fn, site, reg = sys.argv[1], sys.argv[2], int(sys.argv[3],16), sys.argv[4]
entry = set(sys.argv[5].split(',')) if len(sys.argv)>5 and sys.argv[5] else set()
out = subprocess.run([OD,'-d','-r','--disassemble='+fn, member],capture_output=True,text=True,check=True).stdout
ins = {}; order=[]; last=None; inside=False
for l in out.splitlines():
    m = re.match(r'^([0-9a-f]+) <([^>]+)>:$', l)
    if m:
        if m.group(2)==fn: inside=True
        elif inside and not m.group(2).startswith('.L'): break
        continue
    if not inside: continue
    m = re.match(r'^\s+([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(\S+)\s*(.*)$', l)
    if m:
        a=int(m.group(1),16); ops=re.sub(r'<[^>]*>','',m.group(4).split('#')[0]).strip()
        ins[a]=dict(mn=m.group(3), ops=[o.strip() for o in ops.split(',')] if ops else [], size=len(m.group(2).replace(' ',''))//2, rel=[])
        order.append(a); last=a; continue
    m = re.match(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)', l)
    if m and last is not None: ins[last]['rel'].append((m.group(2),m.group(3)))
# whole-body check
h = subprocess.run([OD,'-h',member],capture_output=True,text=True).stdout
sec=subprocess.run(['riscv32-esp-elf-objdump','-t',member],capture_output=True,text=True).stdout
sm=[l.split() for l in sec.splitlines() if l.endswith(' '+fn) and ' F ' in l][0]
secname=sm[3]; fsize=int(sm[4],16)
m = re.search(r'\s'+re.escape(secname)+r'\s+([0-9a-f]+)', h)
size=int(m.group(1),16)
if fsize!=size: print('note: section',secname,'size',hex(size),'fn size',hex(fsize)); size=fsize; end=order[-1]+ins[order[-1]]['size']
end=order[-1]+ins[order[-1]]['size']
if end!=size: sys.exit('NOT WHOLE: end %x size %x'%(end,size))
CS={'ra','t0','t1','t2','t3','t4','t5','t6','a0','a1','a2','a3','a4','a5','a6','a7'}
NODEST={'sw','sh','sb','j','jr','ret','nop','fence','fence.i','ecall','ebreak','unimp','csrw','csrs','csrc','csrwi','csrsi','csrci','c.ebreak','wfi','mret'}
BR={'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','blez','bgez','bltz','bgtz','bgt','ble','bgtu','bleu'}
REGS=re.compile(r'^(zero|ra|sp|gp|tp|t[0-6]|s[0-9]|s1[01]|a[0-7])$')
succ={}; eff={}
for k,a in enumerate(order):
    i=ins[a]; mn=i['mn']; o=i['ops']; nxt=order[k+1] if k+1<len(order) else None
    if mn in BR:
        t=int(o[-1],16); succ[a]=[t,nxt] if t!=nxt else [nxt]
    elif mn=='j': succ[a]=[int(o[0],16)]
    elif mn=='ret': succ[a]=[]
    elif mn=='jr':
        p=ins[order[k-1]]
        if o[0] in ('t1','t0') and p['mn']=='auipc' and any(r[0].startswith('R_RISCV_CALL') for r in p['rel']): succ[a]=[]
        else: sys.exit('indirect jr at %x'%a)
    elif mn=='jal':
        if len(o)==1 or o[0]=='ra': succ[a]=[nxt]
        elif o[0]=='zero': succ[a]=[int(o[-1],16)]
        else: sys.exit('jal rd')
    elif mn=='jalr':
        rd = 'ra' if len(o)==1 or '(' in o[0] else o[0]
        if rd=='zero': succ[a]=[]
        else: succ[a]=[nxt]
    else: succ[a]=[nxt]
    for t in succ[a]:
        if t is not None and t not in ins: sys.exit('bad target %x'%t)
    succ[a]=[t for t in succ[a] if t is not None]
def xfer(a, S):
    i=ins[a]; mn=i['mn']; o=i['ops']; S=set(S)
    if (mn in ('jal','jalr')) and (len(o)==1 or o[0]=='ra' or '(' in o[0]): return {f for f in S if not set(f.split('='))&CS}
    if mn in NODEST or mn in BR: return S
    if not o or not REGS.match(o[0]): sys.exit('no dest parse %x %s'%(a,mn))
    d=o[0]; new=False
    if mn=='mv' and not i['rel']: new = o[1] in S or o[1]=='sp'
    if mn=='addi' and not i['rel'] and o[1]=='sp': new=True
    S={f for f in S if f!=d and not (('=' in f) and d in f.split('='))}
    if new: S.add(d)
    if mn=='mv' and not i['rel'] and o[1]!=d: S.add(d+'='+o[1])
    return S
def edge(a,t,S):
    i=ins[a]; mn=i['mn']; o=i['ops']; S=set(S)
    r=None
    if mn in ('beqz','bnez'): r=o[0]; nn_on_taken = mn=='bnez'
    elif mn in ('beq','bne') and 'zero' in o[:2]: r=o[0] if o[1]=='zero' else o[1]; nn_on_taken = mn=='bne'
    if r and len(succ[a])==2:
        taken = (t==int(o[-1],16))
        if taken==nn_on_taken:
            S.add(r)
            for f in list(S):
                if '=' in f and r in f.split('='): S.update(f.split('='))
        else: S.discard(r)
    return S
ALL=None
IN={a:ALL for a in order}; IN[order[0]]=frozenset(entry|{'sp'})
work=[order[0]]
while work:
    a=work.pop(); S=IN[a]
    O=xfer(a,S)
    for t in succ[a]:
        E=frozenset(edge(a,t,O))
        new = E if IN[t] is ALL else IN[t]&E
        if new!=IN[t]: IN[t]=new; work.append(t)
st=IN.get(site)
if site not in ins: sys.exit('no insn')
v='UNREACHED' if st is ALL else ('NN' if reg in st else 'NOT-NN')
print('%s %s+%x %s %s (%s)'%(member.split('/')[-1],fn,site,reg,v,ins[site]['mn']))
