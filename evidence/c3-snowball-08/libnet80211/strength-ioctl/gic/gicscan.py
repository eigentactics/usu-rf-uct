# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Anchor- and addend-aware writer census over a whole-archive objdump -dr listing.

usage: python3 -B gicscan.py reachdef.py LISTING_DIR LO HI
Tracks g_ic-derived addresses (symbol g_ic+addend; .LANCHOR5 / .bss.g_ic inside ieee80211.o; loads of g_ic_ptr)
through each function CFG (reachdef.py parser) and reports stores and bulk writes covering [LO, HI],
pointer escapes (as call arguments or stored to memory), indexed (computed) accesses, and functions whose
jump tables drop the state (INDIRECT-JUMP). Escapes, computed accesses and dropped states are not followed."""
import re,sys,glob,importlib.util
spec=importlib.util.spec_from_file_location('rd',sys.argv[1]); rd=importlib.util.module_from_spec(spec); spec.loader.exec_module(rd)
LO,HI=int(sys.argv[3],0),int(sys.argv[4],0)   # byte range of interest
BULK={'memset','memcpy','memmove','bzero'}
CALLER=rd.ABI_CALLER_SAVED
def chunks(path):
    member=None; cur=None; lines=[]
    for line in open(path):
        m=re.match(r'^(\S+\.o):\s+file format',line)
        if m: member=m.group(1)
        m=re.match(r'^[0-9a-f]+ <([^>]+)>:',line)
        if m and not m.group(1).startswith('.L'):
            if cur: yield member,cur,lines
            cur=m.group(1); lines=[]; continue
        if cur and line.startswith('Disassembly of section'):
            yield member,cur,lines; cur=None; lines=[]; continue
        if cur: lines.append(line)
    if cur: yield member,cur,lines
def symoff(sym,member):
    m=re.match(r'^([^+\-]+)([+\-]0x[0-9a-f]+)?$',sym)
    name=m.group(1); add=int(m.group(2),16) if m.group(2) else 0
    if name=='g_ic' or (member=='ieee80211.o' and name in ('.LANCHOR5','.bss.g_ic')): return ('addr',add)
    if name=='g_ic_ptr': return ('ptr',add)
    return None
out=[]
def analyse(arch,member,fn,lines):
    insns=[];rel={}
    for raw in lines:
        m=rd.LINE.match(raw.rstrip())
        if m: insns.append((int(m.group(1),16),m.group(2),m.group(3).split('#')[0].strip(),raw.strip())); continue
        r=re.match(r'^\s+([0-9a-f]+): R_RISCV_(\w+)\s+(\S+)',raw)
        if r: rel.setdefault(int(r.group(1),16),[]).append((r.group(2),r.group(3)))
    if not any(symoff(s,member) for v in rel.values() for k,s in v): return
    index={o:i for i,(o,*_) in enumerate(insns)}
    succ={}
    for i in range(len(insns)):
        try: succ[insns[i][0]]=[s for s in rd.successors(i,insns) if s in index]
        except SystemExit: succ[insns[i][0]]=[]; out.append((arch,member,fn,hex(insns[i][0]),'INDIRECT-JUMP (state dropped)'))
    callsym={}
    for o,op,a,t in insns:
        if rd.is_call(op,a):
            for k in (o-4,o):
                for kind,s in rel.get(k,[]):
                    if kind=='CALL': callsym[o]=s
    # dataflow: state = dict reg->frozenset(offsets); join = union; iterate
    from collections import deque
    IN={insns[0][0]:{}}; work=deque([insns[0][0]])
    # data relocs (R_RISCV_32) are handled outside; here only code
    seen=0
    while work:
        o=work.popleft(); st=dict(IN[o]); i=index[o]; _,op,args,t=insns[i]
        a=[x.strip() for x in args.split(',')] if args else []
        # relocation-driven address formation
        for kind,s in rel.get(o,[]):
            so=symoff(s,member)
            if not so: continue
            if kind=='LO12_S':
                if so[0]=='addr':
                    w={'sb':1,'sh':2,'sw':4}.get(op,4)
                    if so[1]<=HI and so[1]+w-1>=LO: out.append((arch,member,fn,hex(o),'STORE %s g_ic+%d'%(op,so[1])))
                    if op in ('sw',) and a and a[0] in st: pass
            if kind=='LO12_I':
                if so[0]=='addr' and op in ('addi','mv'):
                    st[a[0]]=frozenset({so[1]}); break
                if so[0]=='addr' and op.startswith('l'):
                    st.pop(a[0],None); break
                if so[0]=='ptr' and op=='lw':
                    st[a[0]]=frozenset({0}); break
        else:
            dest=a[0] if a else None
            if op in ('sb','sh','sw'):
                mm=re.match(r'(-?\d+)\((\w+)\)',a[1])
                if mm and mm.group(2) in st:
                    w={'sb':1,'sh':2,'sw':4}[op]
                    for k in st[mm.group(2)]:
                        e=k+int(mm.group(1))
                        if e<=HI and e+w-1>=LO: out.append((arch,member,fn,hex(o),'STORE %s g_ic+%d'%(op,e)))
                if a[0] in st: out.append((arch,member,fn,hex(o),'ESCAPE stored g_ic+%s to memory'%sorted(st[a[0]])))
            elif rd.is_call(op,args):
                cs=callsym.get(o,'indirect')
                for r in ('a0','a1','a2','a3','a4','a5','a6','a7'):
                    if r in st:
                        if cs in BULK and r=='a0': out.append((arch,member,fn,hex(o),'BULK %s dst g_ic+%s'%(cs,sorted(st[r]))))
                        elif cs in BULK and r=='a1': pass
                        else: out.append((arch,member,fn,hex(o),'ESCAPE arg %s=g_ic+%s to %s'%(r,sorted(st[r]),cs)))
                for r in CALLER: st.pop(r,None)
            elif op=='mv' and len(a)==2:
                if a[1] in st: st[a[0]]=st[a[1]]
                else: st.pop(a[0],None)
            elif op=='addi' and len(a)==3:
                if a[1] in st: st[a[0]]=frozenset(x+int(a[2]) for x in st[a[1]])
                else: st.pop(a[0],None)
            elif op in ('add','sub','sh1add','sh2add','or') and len(a)==3 and (a[1] in st or a[2] in st):
                out.append((arch,member,fn,hex(o),'COMPUTED g_ic+? (%s)'%t.split('\t')[-1])); st.pop(a[0],None)
            elif dest and op not in rd.NO_DEST and not op.startswith('b'):
                st.pop(dest,None)
        for s in succ.get(o,[]):
            old=IN.get(s)
            new=dict(st) if old is None else {k:old.get(k,frozenset())|st.get(k,frozenset()) for k in set(old)|set(st) if k in old and k in st}
            # must-be-g_ic only if in both (intersection of keys), offsets union
            if old is None or new!=old:
                IN[s]=new; work.append(s)
                seen+=1
                if seen>200000: out.append((arch,member,fn,'-','ITERATION LIMIT')); return
for p in sorted(glob.glob(sys.argv[2]+'/*.s')):
    for member,fn,lines in chunks(p):
        try: analyse(p.split('/')[-1],member,fn,lines)
        except Exception as e: out.append((p,member,fn,'-','ERR %r'%e))
for r in out: print(*r)
