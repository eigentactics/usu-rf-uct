# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""FTM caller graph (libpp desk 4b). usage: ftm_graph.py REFSCAN_JSON OUT_JSON, run in a directory
holding the pinned libpp/libnet80211/libmesh members extracted into pp/, net/ and mesh/
(riscv32-esp-elf-ar x). REFSCAN_JSON is ../refscan.py output for the FTM set; each referencing
relocation is attributed to the function (or data object) whose section and range hold it."""
import json,subprocess,re,collections,sys
ref=json.load(open(sys.argv[1]))
dirs={'libpp.a':'pp','libnet80211.a':'net','libmesh.a':'mesh'}
cache={}
def syms(member_path):
    if member_path in cache: return cache[member_path]
    out=subprocess.run(['riscv32-esp-elf-readelf','-sSW',member_path],capture_output=True,text=True).stdout
    secs={}
    for l in out.splitlines():
        m=re.match(r'\s*\[\s*(\d+)\]\s+(\S+)',l)
        if m: secs[m.group(1)]=m.group(2)
    fs=[]
    for l in out.splitlines():
        f=l.split()
        if len(f)>=8 and f[0].rstrip(':').isdigit() and f[3] in('FUNC','OBJECT'):
            fs.append((secs.get(f[6]),int(f[1],16),int(f[2]),f[7]))
    cache[member_path]=fs; return fs
def owner(arch,mem,sec,off):
    d=dirs.get(arch)
    if not d: return f'{arch}:{mem}:{sec}'
    sec=sec.replace('.rela','',1)
    for s,v,sz,n in syms(f'{d}/{mem}'):
        if s==sec and v<=off<v+max(sz,1): return n
    return f'{mem}:{sec}'
G={}
for k,v in ref.items():
    G[k]=sorted(set(owner(r['archive'],r['member'],r['in'],int(r['offset'],16)) for r in v['references']))
json.dump(G,open(sys.argv[2],'w'),indent=0)
for k in sorted(G): print(k,'<-',G[k])
