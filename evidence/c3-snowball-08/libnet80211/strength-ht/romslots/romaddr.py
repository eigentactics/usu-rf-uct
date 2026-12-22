#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Instruction-formed references to given addresses in a ROM disassembly (strength-ht2).

It ignores objdump's `# <symbol>` comments. It finds three ways code can reach a code address:
  - a direct jal/j/branch whose target operand is one of the addresses (DIRECT);
  - `auipc rd,imm` followed within 3 instructions by `addi`/`jalr`/`lw` on rd: the resolved target;
  - `lui rd,imm` whose upper 20 bits could be the %hi of a target (hi or hi+1 for the +0x800 rounding):
    listed as a candidate for a manual look, never silently dropped.

  python3 romaddr.py ROM.dis ADDR_HEX ...     prints DIRECT / HIT / LUI-CANDIDATE lines and counts"""
import re, sys
want = {int(x, 16) for x in sys.argv[2:]}
his = {(w >> 12) for w in want} | {((w + 0x800) >> 12) & 0xfffff for w in want}
L = [l for l in open(sys.argv[1]) if re.match(r'^[0-9a-f]{8}:', l)]
pairs = luis = direct = 0
for i, l in enumerate(L):
    m = re.match(r'^([0-9a-f]{8}):\s+\S+\s+(\S+)\s+([^#<]*)', l)
    if m and (m[2] in ('j', 'jal') or (m[2].startswith('b') and m[2] not in ('bclr', 'bset', 'binv', 'bext'))):
        tgt = m[3].split(',')[-1].strip()
        if re.fullmatch(r'[0-9a-f]+', tgt) and int(tgt, 16) in want:
            print('DIRECT', l.split('#')[0].strip()); direct += 1
    m = re.match(r'^([0-9a-f]{8}):\s+\S+\s+lui\s+(\w+),(0x[0-9a-f]+|\d+)', l)
    if m and int(m[3], 0) in his:
        print('LUI-CANDIDATE', l.strip()); luis += 1
    m = re.match(r'^([0-9a-f]{8}):\s+\S+\s+auipc\s+(\w+),(0x[0-9a-f]+|\d+)', l)
    if not m: continue
    pc, rd, imm = int(m[1], 16), m[2], int(m[3], 0)
    base = (pc + ((imm << 12) & 0xffffffff)) & 0xffffffff
    for l2 in L[i + 1:i + 4]:
        m3 = re.match(r'^[0-9a-f]{8}:\s+\S+\s+(?:jalr|lw)\s+\w+,(-?\d+)\((\w+)\)', l2)
        m2 = re.match(r'^[0-9a-f]{8}:\s+\S+\s+addi\s+\w+,(\w+),(-?\d+)', l2)
        if m3 and m3[2] == rd: t = (base + int(m3[1])) & 0xffffffff
        elif m2 and m2[1] == rd: t = (base + int(m2[2])) & 0xffffffff
        else: continue
        pairs += 1
        if t in want: print('HIT', l.strip(), '->', hex(t))
        break
print('direct jumps/calls/branches to the addresses:', direct, '; auipc pairs resolved:', pairs, '; lui candidates:', luis)
