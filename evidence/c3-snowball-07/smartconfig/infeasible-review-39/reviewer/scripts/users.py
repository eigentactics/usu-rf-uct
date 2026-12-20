#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Anchor-aware user scan for a data symbol + task-root classification + flow-insensitive
store taint. Independent of the bundled tools.
usage: users.py SYMBOL ARCHIVE [ARCHIVE...]"""
import subprocess, sys, re, os, tempfile, collections
OD='riscv32-esp-elf-objdump'; RE='riscv32-esp-elf-readelf'
sym=sys.argv[1]; archives=sys.argv[2:]
def run(*c): return subprocess.run(c,capture_output=True,text=True,check=True).stdout
members=[]
tmp=tempfile.mkdtemp()
for a in archives:
    d=os.path.join(tmp,os.path.basename(a)); os.makedirs(d)
    names=run('riscv32-esp-elf-ar','t',a).split()
    subprocess.run(['riscv32-esp-elf-ar','x',os.path.abspath(a)],cwd=d,check=True)
    for n in names: members.append((os.path.basename(a),n,os.path.join(d,n)))
# 1. definition and aliases
aliases={}  # path -> set of alias names
for arc,n,p in members:
    out=run(RE,'-sW',p)
    rows=[l.split() for l in out.splitlines() if re.match(r'\s+\d+:',l)]
    for r in rows:
        if len(r)>=8 and r[7]==sym and r[6] not in ('UND',):
            sec=r[6]; val=int(r[1],16); size=int(r[2])
            al=set()
            for q in rows:
                if len(q)>=8 and q[6]==sec and q[4]=='LOCAL':
                    al.add((q[7],int(q[1],16)))
            aliases[p]=(al,val,size)
            print(f'def {arc}:{n} sec#{sec} val={val} size={size} aliases={sorted(a for a,_ in al)}')
# 2. reloc refs, per function, with disassembly for taint
users=collections.defaultdict(list); calls=collections.defaultdict(set); addrof=collections.defaultdict(set)
funcs_dis={}
for arc,n,p in members:
    try: dis=run(OD,'-dr','--no-show-raw-insn',p)
    except subprocess.CalledProcessError: continue
    al=aliases.get(p)
    cur=None; body=[]
    def flush():
        if cur: funcs_dis[(n,cur)]=body[:]
    for line in dis.splitlines():
        m=re.match(r'^[0-9a-f]+ <([^>]+)>:',line)
        if m and not m.group(1).startswith('.L'):
            flush(); cur=m.group(1); body=[]; continue
        if cur is None: continue
        body.append(line)
        m=re.search(r'R_RISCV_(\w+)\s+([^\s+]+)(?:\+0x([0-9a-f]+))?',line)
        if not m: continue
        typ,tgt,add=m.group(1),m.group(2),int(m.group(3) or '0',16)
        hit=False
        if tgt==sym: hit=True
        elif al:
            for an,av in al[0]:
                if tgt==an and al[1]<=av+add<al[1]+al[2]: hit=True
        if hit: users[(arc,n,cur)].append((typ,tgt,add))
        if typ in('CALL','CALL_PLT','JAL'): calls[cur].add(tgt)
        elif typ in('HI20','PCREL_HI20'): addrof[cur].add(tgt)
    flush()
rev=collections.defaultdict(set)
for a,bs in calls.items():
    for b in bs: rev[b].add(('call',a))
for a,bs in addrof.items():
    for b in bs: rev[b].add(('addr',a))
IPC={'esp_wifi_ipc_internal'}
def classify(fn,seen=frozenset()):
    """return set of root labels"""
    if fn=='sc_PackCallback': return {'ppTask(rx-cb premise)'}
    if fn in seen: return set()
    seen=seen|{fn}
    res=set()
    for k,c in rev.get(fn,()):
        if k=='addr':
            # address taken: if taker passes it to esp_wifi_ipc_internal -> ppTask
            if IPC & calls.get(c,set()): res.add('ppTask(ipc via %s)'%c)
            elif fn=='sc_PackCallback': res.add('ppTask')
            else: res |= {'addr-taken by '+c+' -> '+r for r in classify(c,seen)} or {'addr-taken by '+c}
        else:
            res |= classify(c,seen)
    if not rev.get(fn):
        res.add('NO-CALLER(global entry: app/public or dead)')
    return res
def taint(lines,al_names):
    """flow-insensitive: registers holding &sym or values derived from *(&sym)"""
    addr=set(); ptr=set(); stores=[]
    for _ in range(4):
        for i,l in enumerate(lines):
            m=re.match(r'\s+([0-9a-f]+):\s+(\S+)\s+(.*)$',l)
            if not m: continue
            off,op,args=m.groups(); a=[x.strip() for x in args.split('#')[0].split(',')]
            nxt=lines[i+1] if i+1<len(lines) else ''
            rel=re.search(r'R_RISCV_(HI20|LO12_I|LO12_S)\s+([^\s+]+)',nxt)
            if rel and (rel.group(2) in al_names):
                if op in('lui','mv','addi'): addr.add(a[0])
                elif op=='lw': ptr.add(a[0])
                elif op.startswith('s'): stores.append((off,'DIRECT-to-symbol',l.strip()))
                continue
            if op in('lw','lbu','lhu','lh','lb') and len(a)==2:
                base=re.search(r'\((\w+)\)',a[1])
                if base and base.group(1) in addr and op=='lw': ptr.add(a[0])
            elif op in('mv',) and a[1] in (addr|ptr):
                (addr if a[1] in addr else ptr).add(a[0])
            elif op in('add','addi','sub','sh1add','sh2add') and any(x in ptr for x in a[1:]):
                ptr.add(a[0])
            elif op in('sb','sh','sw') and len(a)==2:
                base=re.search(r'\((\w+)\)',a[1])
                if base and base.group(1) in addr: stores.append((off,'store-to-symbol',l.strip()))
                if base and base.group(1) in ptr: stores.append((off,'store-through-table',l.strip()))
            elif op=='jalr' or op=='auipc': pass
    return sorted(set(stores))
for (arc,n,f),refs in sorted(users.items()):
    al_names={sym}|({a for a,_ in aliases.get([p for a_,n_,p in members if n_==n and a_==arc][0],(set(),0,0))[0]})
    st=taint(funcs_dis.get((n,f),[]),al_names)
    print(f'USER {arc}:{n}:{f} refs={len(refs)} via={sorted(set(t for _,t,_ in refs))}')
    print('   roots:',sorted(classify(f)))
    print('   stores(taint, over-approx):',len(st), [s[1]+'@'+s[0] for s in st][:12])
