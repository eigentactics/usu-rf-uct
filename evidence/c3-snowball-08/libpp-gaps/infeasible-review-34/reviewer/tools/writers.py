#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Anchor-aware writer scan.  usage: writers.py TARGET_SYM OFF WIDTHLO obj...
Finds, for every object, all symbols (named, .LANCHORn, section symbols) located in the
section that defines TARGET_SYM (or TARGET_SYM itself when undefined/extern), tracks
lui/addi/mv register provenance linearly per function, and reports:
  STORE  : sb/sh/sw whose byte range covers TARGET+OFF
  STORE? : store through target-derived base with unknown offset (indexed)
  ESCAPE : target-derived address passed in a0-a7 to a call, stored as a value, or combined via add
  OTHERSTORE: stores to other offsets of the target (for context, with -v)
"""
import re,subprocess,sys
tgt=sys.argv[1]; OFF=int(sys.argv[2],0); objs=sys.argv[3:]; verbose='-v' in objs; objs=[o for o in objs if o!='-v']
OD='riscv32-esp-elf-objdump'; RE='riscv32-esp-elf-readelf'
def anchors(obj):
    """map symname -> offset relative to tgt base"""
    out=subprocess.run([RE,'-sW',obj],capture_output=True,text=True).stdout
    secs=subprocess.run([RE,'-SW',obj],capture_output=True,text=True).stdout
    secname={}
    for l in secs.splitlines():
        m=re.match(r'\s*\[\s*(\d+)\]\s+(\S+)',l)
        if m: secname[m.group(1)]=m.group(2)
    syms=[]
    for l in out.splitlines():
        p=l.split()
        if len(p)>=8 and p[0].endswith(':') and p[0][:-1].isdigit():
            syms.append((p[7],int(p[1],16),p[6],p[3]))
        elif len(p)==7 and p[0].endswith(':') and p[3]=='SECTION':
            pass
    # section symbols have empty name in readelf -s; objdump names them by section
    tdef=[s for s in syms if s[0]==tgt and s[2]!='UND']
    res={tgt:0}
    if tdef:
        name,val,ndx,_=tdef[0]
        for s in syms:
            if s[2]==ndx and s[0]!=tgt: res[s[0]]=s[1]-val
        res[secname.get(ndx,'?')]=-val   # section symbol as objdump prints it
    return res
def parse_reloc_sym(s):
    m=re.match(r'(.+?)([+-]0x[0-9a-f]+)?$',s)
    return m.group(1),int(m.group(2),16) if m.group(2) else 0
for obj in objs:
    A=anchors(obj)
    dis=subprocess.run([OD,'-dr','--no-show-raw-insn',obj],capture_output=True,text=True).stdout.splitlines()
    rel={}; sec0='?'
    for l in dis:
        m0=re.match(r'Disassembly of section (\S+):',l)
        if m0: sec0=m0.group(1)
        m=re.match(r'\s+([0-9a-f]+): (R_RISCV_\w+)\s+(\S+)',l)
        if m:
            sym,add=parse_reloc_sym(m.group(3))
            if sym in A: rel.setdefault((sec0,int(m.group(1),16)),[]).append((m.group(2),A[sym]+add))
    if not rel: continue
    fn='?'; R={}; sec='?'
    for l in dis:
        m=re.match(r'Disassembly of section (\S+):',l)
        if m: sec=m.group(1); R={}; continue
        m=re.match(r'([0-9a-f]+) <([^.>][^>]*)>:',l)
        if m: fn=m.group(2); R={}; continue
        m=re.match(r'\s+([0-9a-f]+):\s+(\S+)\s*([^#]*)',l)
        if not m: continue
        a=int(m.group(1),16); op=m.group(2); args=[x.strip() for x in m.group(3).split(',')] if m.group(3).strip() else []
        rr=rel.get((sec,a),[])
        hi=[k for t,k in rr if t=='R_RISCV_HI20']; lo=[k for t,k in rr if t in('R_RISCV_LO12_I','R_RISCV_LO12_S')]
        loc=f'{obj}:{sec}:{fn}+{a:#x}'
        if op=='lui':
            if hi: R[args[0]]=('HI',hi[0])
            else: R.pop(args[0],None)
            continue
        if op in('sb','sh','sw'):
            w={'sb':1,'sh':2,'sw':4}[op]
            mm=re.match(r'(-?\d+)\((\w+)\)',args[1]); imm,b=int(mm.group(1)),mm.group(2)
            o=None
            if lo: o=lo[0]  # objdump shows the addend as the immediate; the reloc value is the full offset
            elif b in R and R[b][0]=='T': o=R[b][1]+imm
            elif b in R and R[b][0]=='U': print('STORE?',loc,op,m.group(3).strip())
            if o is not None:
                if o<=OFF<o+w: print('STORE',loc,op,m.group(3).strip(),f'offset={o} width={w}')
                elif verbose: print('OTHERSTORE',loc,op,f'offset={o}')
            if args[0] in R and R[args[0]][0] in('T','U'): print('ESCAPE(stored-as-value)',loc,op,m.group(3).strip())
            continue
        if op in('addi','mv') and lo and op!='lw':
            R[args[0]]=('T',lo[0]+(0 if op=='mv' else 0)); continue
        if op=='addi' and args[1] in R and R[args[1]][0] in('T','U'):
            R[args[0]]=(R[args[1]][0],R[args[1]][1]+int(args[2]) if R[args[1]][0]=='T' else 0); continue
        if op=='mv' and len(args)==2 and args[1] in R:
            R[args[0]]=R[args[1]]; continue
        if op in('add','sh1add','sh2add','sh3add','sub','or') and any(x in R and R[x][0] in('T','U') for x in args[1:]):
            R[args[0]]=('U',0); print('INDEXED',loc,op,m.group(3).strip()); continue
        if op in('jal','jalr') or (op=='auipc'):
            live=[r for r in ('a0','a1','a2','a3','a4','a5','a6','a7') if r in R and R[r][0] in('T','U')]
            if op!='auipc' and live: print('ESCAPE(call-arg?)',loc,op,live,{r:R[r] for r in live})
            if op!='auipc': R={k:v for k,v in R.items() if k.startswith('s')}
            else: R.pop(args[0],None)
            continue
        if op in('j','jr','ret','c.j'):
            if op in('jr',) and any(r in R and R[r][0] in('T','U') for r in ('a0','a1','a2','a3','a4','a5','a6','a7')):
                print('ESCAPE(tailcall-arg?)',loc,op,{r:R[r] for r in R if r.startswith('a')})
            continue
        if args and args[0] in R and not op.startswith('b'):
            R.pop(args[0],None)
