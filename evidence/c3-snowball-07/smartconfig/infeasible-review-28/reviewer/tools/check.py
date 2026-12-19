#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Counter-invariant checker for pAKGuideGlob+8 (int16) in libsmartconfig.a.
Usage: check.py DIR   (DIR holds *.o members)
1. Writer scan: every store whose base register derives from a load of
   pAKGuideGlob (symbol, or .LANCHOR0 in sc_airkiss.o which is .bss.pAKGuideGlob)
   and overlaps bytes [8,10), plus variable-index stores through the glob.
2. Path check in KISS_Find_channel_trans: from the increment store, every path
   (except the blez-taken arm edge) must hit `sh zero,8(G)` or tail-call
   KISS_Find_channel_end before leaving the function.
Exit status 0 = expected writer set and no escaping path."""
import re, subprocess, sys, os
D = sys.argv[1]
OBJ = 'riscv32-esp-elf-objdump'
# (member, function, kind) triples that are expected and separately justified
EXPECTED = {('sc_airkiss.o','KISS_Find_channel_trans','writes glob+8'),
            ('sc_airkiss.o','KISS_Find_channel_trans','variable-index store through glob'),
            ('sc_airkiss.o','KISS_Find_channel_end','writes glob+8'),
            ('sc_airkiss.o','KISS_Find_channel_direct','variable-index store through glob'),
            ('sc_airkiss.o','KISS_Init_guide_glob','store to pAKGuideGlob pointer itself'),
            ('sc_airkiss.o','KISS_Free_guide_glob','store to pAKGuideGlob pointer itself')}
CLOB = {f'a{i}' for i in range(8)} | {f't{i}' for i in range(7)} | {'ra'}

def dis(path):
    out = subprocess.run([OBJ,'-dr','--no-show-raw-insn',path],capture_output=True,text=True,check=True).stdout
    funcs = {}; cur=None
    for line in out.splitlines():
        m = re.match(r'^([0-9a-f]+) <([^>]+)>:', line)
        if m and not m.group(2).startswith('.L'):
            cur = m.group(2); funcs[cur]=[]; continue
        if cur is None: continue
        m = re.match(r'^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$', line)
        if m and not m.group(2).startswith('R_RISCV'):
            funcs[cur].append([int(m.group(1),16), m.group(2), m.group(3).split('#')[0].strip(), []])
            continue
        m = re.match(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)', line)
        if m and funcs[cur]:
            funcs[cur][-1][3].append((m.group(2), m.group(3)))
    return funcs

def globsym(member, sym):
    s = sym.split('+')[0]
    return s == 'pAKGuideGlob' or (member == 'sc_airkiss.o' and s == '.LANCHOR0')

STORE = {'sb':1,'sh':2,'sw':4}
def scan(member, fname, ins):
    addr_regs=set(); glob={}  # reg -> offset (None = variable)
    hits=[]
    for a,op,args,rel in ins:
        ops=[x.strip() for x in args.split(',')] if args else []
        if any(globsym(member,s) for _,s in rel):
            if op=='lw':   # lw d,%lo(pAKGuideGlob)(r): d = glob pointer
                glob[ops[0]]=0; addr_regs.discard(ops[0]); continue
            if op in STORE: # store into the pointer variable itself
                hits.append((a,op,args,'store to pAKGuideGlob pointer itself')); continue
            # lui/mv/addi carrying the symbol: dest holds &pAKGuideGlob
            if ops: addr_regs.add(ops[0]); glob.pop(ops[0],None)
            continue
        if op in STORE and len(ops)==2:
            m=re.match(r'(-?\d+)\((\w+)\)',ops[1])
            if m and m.group(2) in glob:
                base=glob[m.group(2)]; imm=int(m.group(1))
                if base is None: hits.append((a,op,args,'variable-index store through glob'))
                else:
                    lo=base+imm; hi=lo+STORE[op]
                    if lo<10 and hi>8: hits.append((a,op,args,f'writes glob+{lo}'))
            if m and m.group(2) in addr_regs:
                hits.append((a,op,args,'store to pAKGuideGlob pointer itself'))
            continue
        if op in ('jal','jalr','call') :
            for r in CLOB: glob.pop(r,None); addr_regs.discard(r)
            continue
        if not ops: continue
        d=ops[0]
        if op=='lw' and len(ops)==2:
            m=re.match(r'(-?\d+)\((\w+)\)',ops[1])
            glob.pop(d,None); addr_regs.discard(d)
            if m and m.group(2) in addr_regs and int(m.group(1))==0: glob[d]=0
            continue
        if op=='mv' and len(ops)==2:
            src=ops[1]
            if src in glob: glob[d]=glob[src]
            else: glob.pop(d,None)
            if src in addr_regs: addr_regs.add(d)
            elif d!=src: addr_regs.discard(d)
            continue
        if op=='addi' and len(ops)==3 and ops[1] in glob:
            b=glob[ops[1]]; glob[d]=None if b is None else b+int(ops[2]); addr_regs.discard(d); continue
        if op=='add' and len(ops)==3 and (ops[1] in glob or ops[2] in glob):
            glob[d]=None; addr_regs.discard(d); continue
        if op in STORE or op.startswith('b') or op in ('j','jr','ret'): continue
        glob.pop(d,None); addr_regs.discard(d)
    return hits

def trans_paths(ins):
    idx={a:i for i,(a,*_) in enumerate(ins)}
    def succ(i):
        a,op,args,rel=ins[i]; ops=[x.strip() for x in args.split(',')]
        tgt=None
        m=re.search(r'([0-9a-f]+) <',args)
        nxt=[i+1] if i+1<len(ins) else []
        if op in ('ret',): return [],'ret'
        if op=='jr':
            tc=[s for t,s in rel if t=='R_RISCV_CALL']
            prev=ins[i-1][3]
            tc=[s for t,s in prev if t=='R_RISCV_CALL']
            return [], 'tail:'+(tc[0] if tc else '?')
        if op=='j':
            return [idx[int(args.split()[0],16)]], None
        if op.startswith('b'):
            t=int(re.findall(r'\b([0-9a-f]+) <',args)[0],16)
            return nxt+[idx[t]], None
        return nxt, None
    inc=[i for i,(a,op,args,_) in enumerate(ins) if op=='sh' and re.fullmatch(r'a5,8\(s0\)',args)]
    assert inc, 'increment store not found'
    start=inc[0]
    blez=[i for i in range(start,len(ins)) if ins[i][1]=='blez'][0]
    arm=idx[int(re.findall(r'\b([0-9a-f]+) <',ins[blez][2])[0],16)]
    bad=[]; seen=set(); stack=[(start+1,(ins[start][0],))]
    while stack:
        i,path=stack.pop()
        if i in seen: continue
        seen.add(i)
        a,op,args,rel=ins[i]
        if op=='sh' and re.fullmatch(r'zero,8\(\w+\)',args): continue  # reset (base checked by scan)
        s,term=succ(i)
        if i==blez: s=[x for x in s if x!=arm]
        if term:
            if term!='tail:KISS_Find_channel_end': bad.append((hex(a),term,path[-6:]))
            continue
        for x in s: stack.append((x,path+(ins[x][0],)))
    return bad, hex(ins[blez][0])

writers=set(); status=0
for mem in sorted(os.listdir(D)):
    if not mem.endswith('.o'): continue
    for f,ins in dis(os.path.join(D,mem)).items():
        h=scan(mem,f,ins)
        for a,op,args,why in h:
            print(f'WRITER {mem}:{f}+{a:#x}: {op} {args}  [{why}]')
            writers.add((mem,f,why.split(' glob+')[0]+(' glob+8' if 'glob+' in why else '') if why.startswith('writes') else why))
        if mem=='sc_airkiss.o' and f=='KISS_Find_channel_trans':
            bad,b=trans_paths(ins)
            print(f'PATHCHECK trans blez at {b}: {len(bad)} escaping path(s)')
            for x in bad: print('  ESCAPE', x); status=1
extra=writers-EXPECTED
if extra:
    print('UNEXPECTED WRITERS:', sorted(extra)); status=1
print('RESULT', 'PASS' if status==0 else 'FLAG')
sys.exit(status)
