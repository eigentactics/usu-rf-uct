#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# census.py ARCHIVE_LIST_FILE TARGET...: every relocation in every member of the listed archives that
# names TARGET, or resolves (through any local/section/anchor symbol) into the defining member's .text.TARGET
import sys, subprocess, re, os, tempfile, collections
arlist=[l.split()[1] for l in open(sys.argv[1]) if l.strip()]
targets=sys.argv[2:]
idf=os.environ['IDF_PATH']
def sh(*a): return subprocess.run(a,capture_output=True,text=True).stdout
for ar in arlist:
    path=os.path.join(idf,ar); d=tempfile.mkdtemp(dir='.')
    members=sh('riscv32-esp-elf-ar','t',path).split()
    cnt=collections.Counter(members)
    seen=collections.Counter()
    for m in members:
        seen[m]+=1
        subprocess.run(['riscv32-esp-elf-ar','xN',str(seen[m]),path,m],cwd=d)
        o=os.path.join(d,m)
        secs={}
        for l in sh('riscv32-esp-elf-readelf','-SW',o).splitlines():
            mm=re.match(r'\s*\[\s*(\d+)\]\s+(\S+)',l)
            if mm: secs[mm.group(1)]=mm.group(2)
        syms={}
        for l in sh('riscv32-esp-elf-readelf','-sW',o).splitlines():
            f=l.split()
            if len(f)>=8 and f[0].endswith(":") and f[0][:-1].isdigit(): syms[f[0][:-1]]=(f[7] if len(f)>7 else '', f[6], int(f[1],16))
        for t in targets:
            tsec='.text.'+t
            defined = any(n==t and ndx!='UND' for n,ndx,_ in syms.values())
            cursec=None
            for l in sh('riscv32-esp-elf-readelf','-rW',o).splitlines():
                mm=re.match(r"Relocation section '(\S+)'",l)
                if mm: cursec=mm.group(1); continue
                f=l.split()
                if len(f)<5 or not re.match(r'^[0-9a-f]{8}$',f[0]): continue
                name=f[4]; addend=f[6] if len(f)>6 else '0'
                hit = name==t
                if defined and not hit:
                    # local symbol / section / anchor into tsec
                    for n,ndx,val in syms.values():
                        if n==name and ndx in secs and secs[ndx]==tsec: hit=True; break
                if hit and cursec!='.rela'+tsec:
                    print(ar.split('/')[-1], m, cursec, f[0], f[2], name, '+', addend)
        os.remove(o)
