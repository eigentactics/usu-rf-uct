#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""review 56: every way ROM can reference given function ranges.
args: ROM.elf ROM.dis name...   For each name, range = [start, next symbol start). Reports:
 DIRECT: any instruction outside the range whose jal/j/branch target lies in the range (incl. stubs __call_<name>)
 CONST: lui/auipc constant tracking (addi, jalr, lw/sw offsets) producing a value in the range, anywhere
 WORD: any 32-bit word at 2-byte alignment in loaded sections, value in range (excluding nothing)
"""
import re, sys, struct, subprocess
from elftools.elf.elffile import ELFFile
elf_path, dis, names = sys.argv[1], sys.argv[2], sys.argv[3:]
elf = ELFFile(open(elf_path, 'rb'))
syms = []
for s in elf.get_section_by_name('.symtab').iter_symbols():
    if s['st_info']['type'] == 'STT_FUNC' or s['st_info']['type'] == 'STT_NOTYPE':
        if s['st_value'] >= 0x40000000: syms.append((s['st_value'], s.name))
starts = sorted(set(v for v, n in syms))
def rng(n):
    v = [a for a, m in syms if m == n]
    assert v, n
    a = v[0]; nx = min(x for x in starts if x > a)
    return a, nx
R = {}
for n in names:
    for nm in (n, '__call_' + n):
        try: R[nm] = rng(nm)
        except AssertionError: pass
print('ranges', {k: (hex(a), hex(b)) for k, (a, b) in R.items()})
def inr(v):
    return [k for k, (a, b) in R.items() if a <= v < b]
INS = re.compile(r'^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$')
const = {}; nd = nc = 0; prev_fn = None
for l in open(dis):
    if re.match(r'^[0-9a-f]{8} <', l): const = {}; continue
    m = INS.match(l)
    if not m: continue
    pc = int(m[1], 16); op = m[2]; a = m[3].split('#')[0].strip(); o = [x.strip() for x in re.sub(r'<[^>]*>', '', a).split(',')] if a else []
    here = inr(pc)
    if op in ('jal', 'j') or (op.startswith('b') and op not in ('bclr','bset','binv','bext')):
        t = re.search(r'([0-9a-f]{8})\s*<', a)
        if t:
            tv = int(t[1], 16); hit = inr(tv)
            if hit and not (set(hit) & set(here)): print('DIRECT', l.rstrip(), '->', hit); nd += 1
    if op == 'lui': const[o[0]] = (int(o[1], 0) << 12) & 0xffffffff; continue
    if op == 'auipc': const[o[0]] = (pc + (int(o[1], 0) << 12)) & 0xffffffff; continue
    vals = []
    if op == 'addi' and len(o) == 3 and o[1] in const: v = (const[o[1]] + int(o[2], 0)) & 0xffffffff; vals.append(v); const[o[0]] = v
    elif op == 'jalr' and o:
        mm = re.fullmatch(r'(-?\d+)\((\w+)\)', o[-1]) if '(' in o[-1] else None
        if mm and mm[2] in const: vals.append((const[mm[2]] + int(mm[1])) & 0xffffffff)
        elif len(o) == 1 and o[0] in const: vals.append(const[o[0]])
        const = {}
    elif op in ('jr',) and o and o[0] in const: vals.append(const[o[0]])
    elif op in ('lw','sw','lh','lhu','lb','lbu','sh','sb') and len(o) == 2:
        mm = re.fullmatch(r'(-?\d+)\((\w+)\)', o[1])
        if mm and mm[2] in const: vals.append((const[mm[2]] + int(mm[1])) & 0xffffffff)
        if op.startswith('l'): const.pop(o[0], None)
    elif op == 'mv' and len(o) == 2 and o[1] in const: const[o[0]] = const[o[1]]; vals.append(const[o[1]])
    else:
        if o and not op.startswith('s') and not op.startswith('b') and op not in ('j','ret'): const.pop(o[0], None)
        if op == 'jal': const = {}
    for v in vals:
        hit = inr(v)
        if hit and not (set(hit) & set(here)): print('CONST', l.rstrip(), '->', hex(v), hit); nc += 1
nw = 0
for sec in elf.iter_sections():
    if not (sec['sh_flags'] & 2) or sec['sh_type'] == 'SHT_NOBITS': continue
    d, base = sec.data(), sec['sh_addr']
    for off in range(0, len(d) - 3, 2):
        w = struct.unpack_from('<I', d, off)[0]
        if inr(w): print('WORD', sec.name, hex(base + off), hex(w), inr(w)); nw += 1
print('direct', nd, 'const', nc, 'words', nw)
