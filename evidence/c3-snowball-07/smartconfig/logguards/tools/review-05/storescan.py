#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 05 (infeasible-review-05); shipped unchanged otherwise.
"""Store scan: relocation-level + reaching-definitions store-through for symbol SYM over archives.
Usage: RD_SYM=sym storescan.py OUTDIR ARCHIVE...
"""
import os, re, sys, subprocess, collections, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rd
SYM = rd.SYM
STORES = {'sw', 'sh', 'sb', 'fsw'}
ARITH = {'mv', 'addi', 'add', 'sub', 'or', 'xor', 'and', 'andi', 'ori', 'xori', 'slli', 'srli', 'srai', 'sh1add', 'sh2add', 'sh3add'}

def tainted(ins, IN, a, reg, seen):
    if reg in ('zero',): return False
    for d in IN[a].get(reg, ()):
        if d[0] != 'DEF': continue
        if (d[1], reg) in seen: continue
        seen.add((d[1], reg))
        i = ins[d[1]]; ops = i['opsl']
        if i['mn'] == 'lw' and any(r == ('R_RISCV_LO12_I', SYM) for r in i['rel']):
            m = re.fullmatch(r'(-?\d+)\((\w+)\)', ops[1])
            if int(m.group(1)) == 0: return True
        if i['mn'] in ARITH:
            for o in ops[1:]:
                if re.fullmatch(r'[a-z][a-z0-9]*', o) and o != 'zero' and tainted(ins, IN, d[1], o, seen): return True
    return False

def main():
    out, archives = sys.argv[1], sys.argv[2:]
    relrep = open(os.path.join(out, 'relocs-%s.txt' % SYM), 'w')
    hits = open(os.path.join(out, 'stores-%s.txt' % SYM), 'w')
    tot = collections.Counter()
    for ar in archives:
        tmp = tempfile.mkdtemp(dir=out)
        subprocess.run(['ar', 'x', os.path.abspath(ar)], cwd=tmp, check=True)
        for mem in sorted(os.listdir(tmp)):
            p = os.path.join(tmp, mem)
            r = subprocess.run(['riscv32-esp-elf-readelf', '-rW', p], capture_output=True, text=True).stdout
            sec = None; secs = set()
            for l in r.splitlines():
                m = re.match(r"Relocation section '\.rela(\S+)'", l)
                if m: sec = m.group(1); continue
                f = l.split()
                if len(f) >= 5 and re.fullmatch(r'[0-9a-f]{8}', f[0]) and (f[4] == SYM or f[4].startswith(SYM + '+') ):
                    relrep.write('%s\t%s\t%s\t%s\t%s\t%s\n' % (os.path.basename(ar), mem, sec, f[0], f[2], ' '.join(f[4:])))
                    tot[(os.path.basename(ar), f[2])] += 1
                    secs.add(sec)
            for sec in sorted(secs):
                if not sec.startswith('.text') and not sec.startswith('.iram') and not sec.startswith('.wifi') and not sec.startswith('.literal'):
                    hits.write('NONTEXT-REF\t%s\t%s\t%s\n' % (ar, mem, sec)); continue
                # function symbols in this section
                syms = subprocess.run(['riscv32-esp-elf-objdump', '-dr', '-j', sec, p], capture_output=True, text=True).stdout
                names = re.findall(r'^[0-9a-f]+ <([^.>][^>]*)>:$', syms, re.M)
                for n in names:
                    try:
                        ins, IN, end, ind, labels = rd.analyse(p, n)
                    except Exception as e:
                        hits.write('ANALYSIS-FAIL\t%s\t%s\t%s\t%s\n' % (os.path.basename(ar), mem, n, e)); continue
                    for a, i in ins.items():
                        if a not in IN: continue
                        if any(r[0] == 'R_RISCV_LO12_S' and r[1].startswith(SYM) for r in i['rel']):
                            hits.write('DIRECT-STORE\t%s\t%s\t%s\t%s\n' % (os.path.basename(ar), mem, n, i['text']))
                        if any(r[0] == 'R_RISCV_LO12_I' and r[1].startswith(SYM) for r in i['rel']) and i['mn'] != 'lw':
                            hits.write('NON-LW-LO12I\t%s\t%s\t%s\t%s\n' % (os.path.basename(ar), mem, n, i['text']))
                        if i['mn'] in STORES:
                            ops = i['opsl']
                            m = re.fullmatch(r'(-?\d+)\((\w+)\)', ops[1])
                            if m and tainted(ins, IN, a, m.group(2), set()):
                                hits.write('STORE-THROUGH\t%s\t%s\t%s\t%s\n' % (os.path.basename(ar), mem, n, i['text']))
                            if tainted(ins, IN, a, ops[0], set()):
                                hits.write('VALUE-ESCAPE\t%s\t%s\t%s\t%s\n' % (os.path.basename(ar), mem, n, i['text']))
                        tot['insns'] += 1
        shutil.rmtree(tmp)
    for k, v in sorted(tot.items(), key=str): relrep.write('# %s %d\n' % (k, v))
    print(SYM, dict(tot))

if __name__ == '__main__':
    main()
