#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
"""Reverse call/reference graph over all extracted archives (text + data relocs).
usage: cg.py FUNC [depth]"""
import sys,subprocess,re,glob,collections,pickle,os
DB='cg.pickle'
if not os.path.exists(DB):
    edges=collections.defaultdict(set)   # target -> set((kind, srcfunc, obj))
    for o in sorted(glob.glob('ar/*/*.o')):
        lib=o.split('/')[1]
        out=subprocess.run(['riscv32-esp-elf-objdump','-dr','--no-show-raw-insn',o],capture_output=True,text=True).stdout
        fn=None
        for ln in out.splitlines():
            m=re.match(r'^[0-9a-f]{8} <([^>]+)>:',ln)
            if m and not m.group(1).startswith('.L'): fn=m.group(1); continue
            if ln.startswith('Disassembly of section'): fn=ln.split()[-1].rstrip(':')
            m=re.match(r'^\s*[0-9a-f]+: (R_RISCV_\w+)\s+(\S+?)(?:\+0x[0-9a-f]+)?$',ln)
            if m:
                k=m.group(1); t=m.group(2)
                kind='call' if k in ('R_RISCV_CALL','R_RISCV_CALL_PLT','R_RISCV_JAL') else 'ref'
                if k in ('R_RISCV_RELAX','R_RISCV_BRANCH','R_RISCV_RVC_BRANCH','R_RISCV_RVC_JUMP'): continue
                edges[t].add((kind,fn,lib+'/'+os.path.basename(o)))
        # data relocations
        rd=subprocess.run(['riscv32-esp-elf-readelf','-rW',o],capture_output=True,text=True).stdout
        sec=None
        for ln in rd.splitlines():
            m=re.match(r"Relocation section '\.rela(\S+)'",ln)
            if m: sec=m.group(1); continue
            if sec and not sec.startswith('.text') and not sec.startswith('.iram') and not sec.startswith('.wifi') and 'iram' not in sec:
                f=ln.split()
                if len(f)>=5 and f[2].startswith('R_RISCV_32'):
                    edges[f[4]].add(('data',sec,lib+'/'+os.path.basename(o)))
    pickle.dump(dict(edges),open(DB,'wb'))
edges=pickle.load(open(DB,'rb'))
def show(t,depth,seen,ind=0):
    for e in sorted(edges.get(t,())):
        print('  '*ind+f'{e[0]:4} {e[1]}  [{e[2]}]')
        if e[0]!='data' and e[1] not in seen and depth>0:
            seen.add(e[1]); show(e[1],depth-1,seen,ind+1)
show(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 0,set([sys.argv[1]]))
