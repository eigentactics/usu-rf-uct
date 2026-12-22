#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM `jr`: local jump table or indirect tail call (romjr, 2026-12-22).

A ROM `jr rX` that is not `jr ra` is either a switch through a local jump table or a tail call through
a register (typically a slot of an OS-adapter or wdev table). globflow.py and ptapply/romflow.py used
to treat every such `jr` as an intra-function jump and report nothing, so a target-derived value in
a0-a7 at a slot tail call was never an escape row (gpm-close, libpp/refresh/ADDENDUM-gpm-escapes.md
item 4b).

classify(insns, lo, hi, read_word) -> ('ret', None) | ('table', [targets]) | ('tail', None)
  insns      [(addr, mnemonic, operands)] of one ROM function, in address order (objdump -d text,
             comments stripped)
  lo, hi     the function's first and last instruction address
  read_word  addr -> 32-bit little-endian word of the ROM image, or None outside it

A `jr` is a local jump table only on positive evidence, found by walking back in address order:
  jr R  <-  lw R,K(B)  <-  add B,X,Y (or c.add)  <-  X or Y a constant C (lui/addi/mv chain)
and the word at C+K lies inside [lo, hi]. The targets are the consecutive words from C+K that lie
inside [lo, hi] (at most 512): a local table holds only case labels of its function, so the first word
outside ends it. Everything else (a `jr` through a loaded slot, `jr K(R)`, a chain the walk cannot
read) is a tail call: the caller reports the registers like an indirect call. That fails closed: a
switch the walk misses becomes a reported escape, never a hidden one.

ROMJR_MUTANT=1 in the environment classifies every non-return `jr` as a table (the old behaviour),
for the controls."""
import os
import re
import struct

MEM = re.compile(r'^(-?(?:0x)?[0-9a-f]+)\((\w+)\)$')
NOWRITE = ('sw', 'sh', 'sb', 'c.sw', 'c.swsp', 'j', 'jr', 'c.j', 'c.jr', 'ret', 'fence', 'ecall',
           'ebreak', 'mret', 'wfi', 'nop', 'c.nop', 'unimp')


def ops(s):
    return [x.strip() for x in s.split(',')] if s else []


def writes(op, p):
    if not p or op in NOWRITE or op.startswith('b') or op.startswith('c.b'):
        return None
    if op in ('jal', 'jalr', 'c.jal', 'c.jalr'):
        return None
    return p[0]


def last_write(insns, i, reg):
    for j in range(i - 1, -1, -1):
        op, p = insns[j][1], ops(insns[j][2])
        if op in ('jal', 'jalr', 'c.jal', 'c.jalr') and reg in ('ra', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5',
                                                                 'a6', 'a7', 't0', 't1', 't2', 't3', 't4', 't5', 't6'):
            return None, None        # clobbered by a call: no constant
        if writes(op, p) == reg:
            return j, (op, p)
    return None, None


def const(insns, i, reg, depth=0):
    if depth > 6:
        return None
    j, w = last_write(insns, i, reg)
    if w is None:
        return None
    op, p = w
    try:
        if op in ('lui', 'c.lui') and len(p) == 2:
            return (int(p[1], 0) << 12) & 0xffffffff
        if op in ('addi', 'c.addi') and len(p) == 3:
            b = const(insns, j, p[1], depth + 1)
            return None if b is None else (b + int(p[2], 0)) & 0xffffffff
        if op in ('mv', 'c.mv') and len(p) == 2:
            return const(insns, j, p[1], depth + 1)
        if op in ('li', 'c.li') and len(p) == 2:
            return int(p[1], 0) & 0xffffffff
    except ValueError:
        return None
    return None


def classify(insns, lo, hi, read_word):
    """insns[-1] must be the jr itself (pass insns[:i+1])."""
    op, p = insns[-1][1], ops(insns[-1][2])
    if op not in ('jr', 'c.jr') or not p:
        return ('other', None)
    if p[0] == 'ra':
        return ('ret', None)
    if os.environ.get('ROMJR_MUTANT') == '1':
        return ('table', None)
    if MEM.match(p[0]):
        return ('tail', None)
    i = len(insns) - 1
    j, w = last_write(insns, i, p[0])
    if w is None or w[0] not in ('lw', 'c.lw') or len(w[1]) != 2:
        return ('tail', None)
    m = MEM.match(w[1][1])
    if not m:
        return ('tail', None)
    k, base = int(m.group(1), 0), m.group(2)
    j2, w2 = last_write(insns, j, base)
    if w2 is None or w2[0] not in ('add', 'c.add') or len(w2[1]) not in (2, 3):
        return ('tail', None)
    srcs = w2[1][1:] if len(w2[1]) == 3 else [w2[1][0], w2[1][1]]
    for r in srcs:
        c = const(insns, j2, r)
        if c is None:
            continue
        a = (c + k) & 0xffffffff
        tg = []
        while len(tg) < 512:
            v = read_word(a + 4 * len(tg))
            if v is None or not (lo <= v <= hi):
                break
            tg.append(v)
        if tg:
            return ('table', tg)
    return ('tail', None)


class RomImage:
    """read_word over the PROGBITS sections of a ROM ELF."""

    def __init__(self, path):
        b = open(path, 'rb').read()
        shoff, = struct.unpack_from('<I', b, 0x20)
        shentsize, shnum = struct.unpack_from('<HH', b, 0x2e)
        self.secs = []
        for n in range(shnum):
            _, typ, _, addr, off, size = struct.unpack_from('<IIIIII', b, shoff + n * shentsize)
            if typ == 1 and size and addr:
                self.secs.append((addr, b[off:off + size]))

    def read_word(self, a):
        for base, d in self.secs:
            if base <= a and a + 4 <= base + len(d):
                return struct.unpack_from('<I', d, a - base)[0]
        return None


if __name__ == '__main__':
    # python3 -I romjr.py ROM.elf LISTING [FUNC...]: print every non-return jr with its class
    import sys
    img = RomImage(sys.argv[1])
    fn = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:')
    ins_re = re.compile(r'^([0-9a-f]{8}):\s+(?:[0-9a-f]{4,8}\s+)?(\S+)\s*([^#]*)')
    body, cur = {}, None
    for line in open(sys.argv[2]):
        m = fn.match(line)
        if m:
            cur = m.group(2)
            body[cur] = []
            continue
        m = ins_re.match(line)
        if m and cur:
            body[cur].append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    want = set(sys.argv[3:])
    n = {'table': 0, 'tail': 0}
    for f, ins in body.items():
        if not ins or (want and f not in want):
            continue
        for i, (a, op, o) in enumerate(ins):
            if op in ('jr', 'c.jr') and ops(o) and ops(o)[0] != 'ra':
                c, tg = classify(ins[:i + 1], ins[0][0], ins[-1][0], img.read_word)
                n[c] = n.get(c, 0) + 1
                if want:
                    print('%s\t%x\t%s\t%s' % (f, a, c, '' if tg is None else '%d targets' % len(tg)))
    print('# non-return jr: table %d, tail %d' % (n['table'], n['tail']))
