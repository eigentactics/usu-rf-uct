#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""C3 snowball 07: every store to word 0 of a TX descriptor (the struct an esf_buf points to at +44).

Input: `objdump -dr --no-show-raw-insn` listings (flash archives and/or ROM ELFs). Per function, a
linear scan with register tags (reset at labels that are branch targets would be stricter; this scan
keeps tags across fall-through and resets them at calls for caller-saved registers):
  DESC      register loaded by `lw r,44(x)` (or copied from one with mv/addi 0)
  W0(d)     register loaded by `lw r,0(d)` where d is DESC: the current word 0
  value     for registers derived from W0 by or/ori/and/andi with known constants, the tool keeps
            (or_mask, and_mask) so `new = (old & and_mask) | or_mask`
Every `sw v,0(d)` with d DESC is reported as one of
  RMW   or=0x.. and=0x..   read-modify-write of word 0 with known masks
  CONST value              a constant (whole word replaced)
  OTHER                    anything else (a copied or computed word): needs a manual look
and `sb/sh v,k(d)` with 0 <= k < 4 as BYTE stores into word 0.
Usage: word0_writers.py LISTING... > out.tsv
"""
import re
import sys

M32 = 0xffffffff
CALLER = {'ra'} | {'t%d' % i for i in range(7)} | {'a%d' % i for i in range(8)}


def scan(path):
    out = []
    fn = None
    st = {}  # reg -> ('DESC',) | ('VAL', or_mask, and_mask) | ('CONST', v)
    tag = path.rsplit('/', 1)[-1].rsplit('.', 1)[0]
    for ln in open(path, errors='replace'):
        m = re.match(r'^([0-9a-f]{8}) <([^>]+)>:', ln)
        if m:
            if not m.group(2).startswith('.L'):
                fn, st = m.group(2), {}
            continue
        m = re.match(r'^\s*([0-9a-f]+):\t(\S+)\t?([^#\n<]*)', ln)
        if not m or fn is None:
            continue
        a, mn = m.group(1), m.group(2)
        ops = [o.strip() for o in m.group(3).split(',')] if m.group(3).strip() else []

        def imm(x):
            try:
                return int(x, 0) & M32
            except ValueError:
                return None
        if mn in ('lw', 'lbu', 'lhu', 'lb', 'lh') and len(ops) == 2:
            mm = re.match(r'(-?\d+)\((\w+)\)', ops[1])
            if mn == 'lw' and mm and mm.group(1) == '44' and mm.group(2) != 'sp':
                st[ops[0]] = ('DESC',)
            elif mn == 'lw' and mm and mm.group(1) == '0' and st.get(mm.group(2), ('',))[0] == 'DESC':
                st[ops[0]] = ('VAL', 0, M32)
            else:
                st.pop(ops[0], None)
            continue
        if mn in ('sw', 'sh', 'sb') and len(ops) == 2:
            mm = re.match(r'(-?\d+)\((\w+)\)', ops[1])
            if mm and st.get(mm.group(2), ('',))[0] == 'DESC':
                k = int(mm.group(1))
                v = st.get(ops[0])
                if mn == 'sw' and k == 0:
                    if ops[0] == 'zero':
                        out.append((tag, fn, a, 'CONST', '0x0'))
                    elif v and v[0] == 'VAL':
                        out.append((tag, fn, a, 'RMW', 'or=0x%08x and=0x%08x' % (v[1], v[2])))
                    elif v and v[0] == 'CONST':
                        out.append((tag, fn, a, 'CONST', '0x%08x' % v[1]))
                    else:
                        out.append((tag, fn, a, 'OTHER', '%s %s' % (mn, ','.join(ops))))
                elif 0 <= k < 4:
                    out.append((tag, fn, a, 'BYTE', '%s %s' % (mn, ','.join(ops))))
            continue
        if mn in ('lui', 'li') and len(ops) == 2:
            x = imm(ops[1])
            if x is not None:
                st[ops[0]] = ('CONST', (x << 12) & M32 if mn == 'lui' else x)
            else:
                st.pop(ops[0], None)
            continue
        if mn == 'mv' and len(ops) == 2:
            if ops[1] in st:
                st[ops[0]] = st[ops[1]]
            else:
                st.pop(ops[0], None)
            continue
        if mn in ('addi', 'ori', 'andi', 'xori') and len(ops) == 3:
            s, x = st.get(ops[1]), imm(ops[2])
            if s and x is not None:
                if s[0] == 'CONST':
                    v = {'addi': s[1] + x, 'ori': s[1] | x, 'andi': s[1] & x, 'xori': s[1] ^ x}[mn] & M32
                    st[ops[0]] = ('CONST', v)
                    continue
                if s[0] == 'VAL' and mn == 'ori':
                    st[ops[0]] = ('VAL', s[1] | x, s[2])
                    continue
                if s[0] == 'VAL' and mn == 'andi':
                    st[ops[0]] = ('VAL', s[1] & x, s[2] & x)
                    continue
                if s[0] == 'DESC' and mn == 'addi' and x == 0:
                    st[ops[0]] = s
                    continue
            st.pop(ops[0], None)
            continue
        if mn in ('or', 'and') and len(ops) == 3:
            a1, a2 = st.get(ops[1]), st.get(ops[2])
            val, c = (a1, a2) if a1 and a1[0] == 'VAL' else (a2, a1)
            if val and val[0] == 'VAL' and c and c[0] == 'CONST':
                if mn == 'or':
                    st[ops[0]] = ('VAL', val[1] | c[1], val[2])
                else:
                    st[ops[0]] = ('VAL', val[1] & c[1], val[2] & c[1])
                continue
            st.pop(ops[0], None)
            continue
        if mn in ('jal', 'jalr', 'call', 'tail') or (mn == 'jr' and ops and ops[0] != 'ra'):
            for r in list(st):
                if r in CALLER:
                    st.pop(r)
            continue
        if ops and re.fullmatch(r'[a-z][a-z0-9]*', ops[0]) and not mn.startswith('b') and mn not in ('j', 'jr', 'ret'):
            st.pop(ops[0], None)
    return out


if __name__ == '__main__':
    print('# source\tfunction\taddr\tkind\tdetail')
    for p in sys.argv[1:]:
        for row in scan(p):
            print('\t'.join(row))
