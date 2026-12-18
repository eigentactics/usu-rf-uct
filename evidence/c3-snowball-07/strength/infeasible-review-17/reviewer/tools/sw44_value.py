#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 17 (infeasible-review-17); shipped unchanged otherwise.
"""For each non-sp store at offset 44 in an objdump -d listing, report the
stored register's most recent linear definition in the same function and a
nullness class. Usage: objdump -d ... | sw44_value.py LABEL"""
import re, sys
label = sys.argv[1] if len(sys.argv) > 1 else '-'
fn = None; defs = {}
ins = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s+(.*)$')
for line in sys.stdin:
    m = re.match(r'^[0-9a-f]+ <([^.>][^>]*)>:', line)
    if m: fn = m.group(1); defs = {}; continue
    m = ins.match(line.split('#')[0].rstrip())
    if not m: continue
    addr, op, args = m.groups(); a = [x.strip() for x in args.split(',')]
    if op in ('sw', 'sh', 'sb') and len(a) == 2:
        mm = re.match(r'(-?\d+)\((\w+)\)', a[1])
        if mm and mm.group(1) == '44' and mm.group(2) != 'sp':
            src = a[0]
            if src == 'zero': cls, d = 'ZERO', 'x0'
            else:
                d = defs.get(src, 'undefined-in-fn (arg/loaded/unknown)')
                if re.match(r'(li|mv)\s+\w+,(0|zero)$', d): cls = 'ZERO'
                elif re.match(r'addi\s+\w+,(s\d+|a\d+|t\d+),[1-9]\d*$', d): cls = 'BASE+POSITIVE (nonNULL iff base nonNULL & no wrap)'
                else: cls = 'NEEDS-REVIEW'
            print(f"{label}\t{fn}\t{addr}\t{op} {args.strip()}\tsrc_def={d}\t{cls}")
        continue
    if a and re.match(r'^[a-z]\w*$', a[0]) and op not in ('j','jr','ret','beqz','bnez','beq','bne','blt','bge','bltu','bgeu','bgez','bltz','blez','bgtz') and not op.startswith('s') or op in ('slli','srli','srai','sltu','sltiu','seqz','snez','sub','sext.b','sext.h','slt','slti'):
        if a: defs[a[0]] = f"{op} {','.join(a)}"
    if op in ('jal','jalr') : defs = {k:v for k,v in defs.items() if k.startswith('s')}
