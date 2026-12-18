#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 11 (infeasible-review-11); shipped unchanged otherwise.
"""Reverse reference graph over all extracted C3 archive members.
Builds: for each referenced symbol, list of (obj, containing function, reloc type, section).
Containing function = function symbol in the same section covering the reloc offset
(falls back to the section name). Usage: rcg.py build OUT.json ; rcg.py up SYM [depth]"""
import sys, os, re, json, glob, subprocess
ROOT = os.path.expanduser('~/scratch/infeasible-review-10/reviewer/ar')
DB = os.path.expanduser('~/scratch/infeasible-review-11/reviewer/rcg.json')
def build():
    refs = {}
    for obj in sorted(glob.glob(ROOT + '/*/*.o')):
        rel = os.path.relpath(obj, ROOT)
        secidx = {}
        out = subprocess.run(['riscv32-esp-elf-readelf', '-SW', obj], capture_output=True, text=True).stdout
        for m in re.finditer(r'^\s*\[\s*(\d+)\]\s+(\S+)\s', out, re.M):
            secidx[int(m.group(1))] = m.group(2)
        funcs = {}  # secname -> [(start,size,name)]
        out = subprocess.run(['riscv32-esp-elf-readelf', '-sW', obj], capture_output=True, text=True).stdout
        for ln in out.splitlines():
            f = ln.split()
            if len(f) >= 8 and f[3] == 'FUNC' and f[6].isdigit():
                funcs.setdefault(secidx.get(int(f[6])), []).append((int(f[1], 16), int(f[2]), f[7]))
        out = subprocess.run(['riscv32-esp-elf-readelf', '-rW', obj], capture_output=True, text=True).stdout
        cur = None
        for ln in out.splitlines():
            m = re.match(r"Relocation section '\.rela(\S+)'", ln)
            if m:
                cur = m.group(1); continue
            f = ln.split()
            if cur is None or len(f) < 5 or not re.match(r'^[0-9a-f]{8}$', f[0]):
                continue
            typ = f[2]
            if typ in ('R_RISCV_RELAX', 'R_RISCV_ALIGN', 'R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH', 'R_RISCV_RVC_JUMP') : continue
            sym = f[4]
            if sym.startswith('.L') and not sym.startswith('.LANCHOR'): continue
            off = int(f[0], 16)
            fn = None
            for s, z, n in funcs.get(cur, []):
                if s <= off < s + max(z, 1):
                    fn = n
            refs.setdefault(sym, []).append([rel, fn or cur, typ, cur])
    json.dump(refs, open(DB, 'w'))
def up(sym, depth, seen, ind=0, R=None):
    for rel, fn, typ, sec in sorted(set(tuple(x) for x in R.get(sym, []))):
        if typ in ('R_RISCV_LO12_I', 'R_RISCV_LO12_S', 'R_RISCV_PCREL_LO12_I'):
            continue
        print('  ' * ind + '<- %s [%s %s]' % (fn, typ, rel))
        if depth > 1 and fn not in seen:
            seen.add(fn)
            up(fn, depth - 1, seen, ind + 1, R)
if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build()
    else:
        R = json.load(open(DB))
        up(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1, set(), 0, R)
