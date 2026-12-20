#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""review-52 independent relocation census. For each TARGET: every relocation in every section of every
member of the given archives that resolves to TARGET's section (any offset) or names TARGET globally.
usage: census52.py TARGETS_CSV ARCHIVE...   (members extracted to tmp)"""
import os, re, subprocess, sys, tempfile
RE='riscv32-esp-elf-readelf'
targets=sys.argv[1].split(','); ars=sys.argv[2:]
def run(*a): return subprocess.run(a,capture_output=True,text=True,check=True).stdout
for ar in ars:
    d=tempfile.mkdtemp(prefix='c52-'); subprocess.run(['ar','x',ar],cwd=d,check=True)
    # ar x overwrites same-named members; list to detect dups
    names=run('ar','t',ar).split()
    if len(names)!=len(set(names)): print('DUPMEMBERS',ar)
    for mem in sorted(os.listdir(d)):
        p=os.path.join(d,mem)
        secs={}
        for l in run(RE,'-SW',p).splitlines():
            m=re.match(r'\s*\[\s*(\d+)\]\s+(\S+)',l)
            if m: secs[int(m.group(1))]=m.group(2)
        syms=[]
        for l in run(RE,'-sW',p).splitlines():
            q=l.split()
            if len(q)>=7 and q[0].endswith(':') and q[0][:-1].isdigit():
                ndx=q[6]; nm=q[7] if len(q)>=8 else ''
                sec=secs.get(int(ndx)) if ndx.isdigit() else ndx
                if q[3]=='SECTION' and not nm: nm=sec
                syms.append((nm,int(q[1],16),sec,q[4],q[3]))
        # readelf -r prints symbol name; map name->list of (sec,val)
        byname={}
        for nm,v,sec,bind,typ in syms: byname.setdefault(nm,[]).append((sec,v,bind))
        rs=None
        for l in run(RE,'-rW',p).splitlines():
            m=re.match(r"Relocation section '\.rela(\S+)'",l)
            if m: rs=m.group(1); continue
            f=l.split()
            if len(f)<5 or not re.fullmatch(r'[0-9a-f]{8}',f[0]): continue
            sym=f[4]; add=int(f[6],16) if len(f)>6 and f[5]=='+' else (-int(f[6],16) if len(f)>6 and f[5]=='-' else 0)
            for t in targets:
                hit=None
                if sym==t: hit='name'
                else:
                    for sec,v,bind in byname.get(sym,[]):
                        if sec=='.text.'+t: hit='sec+%#x'%(v+add)
                if hit:
                    print('%s\t%s\t%s\t%s+%#x\t%s\t%s\t%s'%(t,os.path.basename(ar),mem,rs,int(f[0],16),f[2],sym,hit))
