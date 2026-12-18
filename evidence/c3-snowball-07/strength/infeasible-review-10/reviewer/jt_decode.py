#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 10 (infeasible-review-10); shipped unchanged otherwise.
"""Decode esf_buf_alloc's switch table (.rela.rodata entries 0..9 = types 1..10) from a
readelf -rW listing, and map each label to its route by reading esf_buf_alloc's code:
.L48 = tail call esf_buf_alloc_dynamic, .L45 = static pool, .L49/.L47 = menuconfig test then
.L62 -> bnez .L48 else fall into .L45.  Usage: jt_decode.py RELOC_LISTING"""
import sys, re
ROUTE = {'.L48': {'dynamic'}, '.L45': {'static'}, '.L49': {'dynamic', 'static'}, '.L47': {'dynamic', 'static'}}
ents = []
on = False
for ln in open(sys.argv[1]):
    if ln.startswith("Relocation section '.rela.rodata'"):
        on = True; continue
    if on and ln.startswith('Relocation section'):
        break
    m = re.match(r'^([0-9a-f]{8})\s+\S+\s+R_RISCV_32\s+\S+\s+(\.L\d+)', ln)
    if on and m:
        ents.append((int(m.group(1), 16), m.group(2)))
dyn = set()
for off, lab in ents:
    if off >= 40:
        continue  # second table belongs to esf_buf_free_static
    t = off // 4 + 1
    r = ROUTE.get(lab, {'UNKNOWN'})
    print('type %2d -> %-5s %s' % (t, lab, sorted(r)))
    if 'dynamic' in r or 'UNKNOWN' in r:
        dyn.add(t)
print('types reaching esf_buf_alloc_dynamic from esf_buf_alloc:', sorted(dyn))
