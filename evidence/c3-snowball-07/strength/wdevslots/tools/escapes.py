#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""For every scan3 escape (table base live in an argument register at an indirect call or tail call),
resolve the call target register to its pp_wdev_funcs slot (slotbase.py's backward walk), map the slot
to the flash function wdev_funcs_init stores there, and compare the escaped register with that
function's parameter registers (prototype from oracle/rv32/catalog.py; 64-bit params take two).
Usage: escapes.py LISTING ROM_ELF SCAN3_TSV SLOTMAP CATALOG_DIR"""
import sys, re, importlib.util, collections
listing, elf, s3, slotmap, catdir = sys.argv[1:6]
sys.argv = ['slotbase', listing, elf, '0']
spec = importlib.util.spec_from_file_location('slotbase', __file__.replace('escapes.py', 'slotbase.py'))
sb = importlib.util.module_from_spec(spec); spec.loader.exec_module(sb)
slots = {int(l.split()[0]): l.split()[1] for l in open(slotmap)}
sys.path.insert(0, catdir); import catalog
T = catalog.TARGETS if hasattr(catalog, 'TARGETS') else {}
def params(fn):
    e = T.get(fn)
    if not e: return None
    p = [x.strip() for x in e[2].split(',') if x.strip() and x.strip() != 'void']
    n = sum(2 if ('64' in x or 'long long' in x) else 1 for x in p)
    return ['a%d' % i for i in range(n)]
rows = []
for l in open(s3):
    f = l.rstrip('\n').split('\t')
    if len(f) < 4 or 'ESCAPE' not in f[2]: continue
    fn, addr, kind, insn = f[0], int(f[1], 16), f[2], f[3]
    reg = kind.split()[1].split('=')[0]
    tgt = insn.split()[1]
    L = sb.funcs[fn]; i = [k for k, (a, *_r) in enumerate(L) if a == addr][0]
    cls = sb.classify(fn, i, tgt, sb.preds(fn))
    slotset = set()
    for c in cls:
        m = re.match(r'LOAD\[(\d+)\]\((.*)\)$', c)
        if m and 'pp_wdev_funcs' in m.group(2) or (m and m.group(2).startswith('ENTRY')):
            slotset.add(int(m.group(1)))
        else: slotset.add(c)
    for s in slotset:
        callee = slots.get(s) if isinstance(s, int) else None
        pr = params(callee) if callee else None
        verdict = ('HARMLESS (not a parameter)' if pr is not None and reg not in pr else
                   'PARAM' if pr is not None else 'UNRESOLVED')
        rows.append((fn, hex(addr), kind, insn, 'slot %s' % s if isinstance(s, int) else s, callee or '-', ','.join(pr) if pr else '-', verdict))
for r in rows: print('\t'.join(r))
c = collections.Counter(r[-1] for r in rows); print('#', dict(c), file=sys.stderr)
