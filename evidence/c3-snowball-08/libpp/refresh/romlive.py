#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reachability of C3 ROM function copies: who can enter a ROM body (gpm-close, 2026-12-22).

    python3 -I romlive.py ROM.elf ROM_LISTING LD_DIR FUNC ...

ROM_LISTING is `objdump -d` of ROM.elf (any flags; comments are not read). For each FUNC (a ROM
function name) it prints every way code can enter that body:
  ld          the name, or its jump-table stub, bound by a C3 ROM linker script (uncommented line);
              each script is marked default/non-default (eco7*.ld only for REV_MIN >= 101)
  call        a direct jal/j into the body's first instruction, or into a stub whose `j` goes there,
              from another ROM function (the caller is then checked the same way, transitively)
  code-addr   a lui/addi (or lui alone) in ROM code forming the body's or the stub's address
  data-word   an aligned 32-bit word in any ROM section (code or data) equal to that address
A body is ENTERABLE in the default image if a chain of `call` edges leads back to a function with an
`ld` binding in a default script, a `code-addr`, or a `data-word`; or a non-default `ld` binding is
reported separately. A body with no entry of any kind is DEAD: no flash code can name it (the name is
not bound), no ROM code calls it, and no ROM code or data holds its address.

Address forms checked: `lui rX,H` followed (anywhere in the same function, rX not rewritten in
between in straight-line order) by `addi rY,rX,L`; and `lui rX,H` alone when H<<12 is the address.
auipc is not used for code addresses in the C3 ROM listings (checked: the script counts auipc whose
pair forms a code address; the count is printed)."""
import collections
import os
import re
import struct
import sys

FN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:')
INS = re.compile(r'^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*([^#]*)')
LD = re.compile(r'^\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_][\w.]*)\s*=\s*(0x[0-9a-fA-F]+)')


def sections(path):
    b = open(path, 'rb').read()
    shoff, = struct.unpack_from('<I', b, 0x20)
    shentsize, shnum = struct.unpack_from('<HH', b, 0x2e)
    out = []
    for i in range(shnum):
        nm, typ, flags, addr, off, size = struct.unpack_from('<IIIIII', b, shoff + i * shentsize)
        if typ == 1 and size:           # PROGBITS
            out.append((addr, b[off:off + size]))
    return out


def parse(listing):
    fns, order = {}, []
    cur = None
    for line in open(listing):
        m = FN.match(line)
        if m:
            cur = m.group(2)
            fns[cur] = {'lo': int(m.group(1), 16), 'ins': []}
            order.append(cur)
            continue
        m = INS.match(line)
        if m and cur:
            fns[cur]['ins'].append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    return fns


def ldnames(d):
    out = collections.defaultdict(list)
    for p in sorted(os.listdir(d)):
        if not p.endswith('.ld'):
            continue
        default = 'eco7' not in p
        for line in open(os.path.join(d, p)):
            line = re.sub(r'/\*.*?\*/', '', line)
            if line.lstrip().startswith('//'):
                continue
            m = LD.match(line)
            if m:
                out[int(m.group(2), 16)].append((m.group(1), p, default))
    return out


def main():
    elf, listing, lddir = sys.argv[1:4]
    want = sys.argv[4:]
    fns = parse(listing)
    start = {v['lo']: k for k, v in fns.items()}
    # jump-table stubs: __call_X whose single instruction is `j BODY`
    stub_to = {}
    for k, v in fns.items():
        if k.startswith('__call_') and v['ins'] and v['ins'][0][1] in ('j', 'c.j'):
            stub_to[v['lo']] = int(v['ins'][0][2].split()[0], 16)
    body_of = lambda a: stub_to.get(a, a)
    ld = ldnames(lddir)
    calls = collections.defaultdict(set)      # body addr -> {(caller, site)}
    codeaddr = collections.defaultdict(set)
    nauipc = 0
    for k, v in fns.items():
        if k.startswith('__call_'):
            continue
        lui = {}
        for (a, op, args) in v['ins']:
            t = [x.strip() for x in args.split(',')] if args else []
            if op in ('jal', 'j', 'c.j', 'c.jal') and t:
                try:
                    tgt = int(t[-1].split()[0], 16)
                except ValueError:
                    tgt = None
                if tgt is not None and not (v['lo'] <= tgt <= v['ins'][-1][0]):
                    calls[body_of(tgt)].add((k, a))
            if op in ('lui', 'c.lui') and len(t) == 2:
                val = int(t[1], 16) << 12
                lui[t[0]] = val
                if val in start or val in stub_to:
                    codeaddr[body_of(val)].add((k, a))
                continue
            if op in ('addi', 'c.addi') and len(t) == 3 and t[1] in lui:
                val = (lui[t[1]] + int(t[2], 0)) & 0xffffffff
                if val in start or val in stub_to:
                    codeaddr[body_of(val)].add((k, a))
            if op == 'auipc':
                nauipc += 1
            if t and op not in ('sw', 'sh', 'sb', 'c.sw') and not op.startswith('b'):
                lui.pop(t[0], None)
    datawords = collections.defaultdict(set)
    targets = set(start) | set(stub_to)
    for base, data in sections(elf):
        for off in range(0, len(data) - 3, 4):
            w, = struct.unpack_from('<I', data, off)
            if w in targets:
                datawords[body_of(w)].add(base + off)
    stubs_of = collections.defaultdict(list)
    for s, b in stub_to.items():
        stubs_of[b].append(s)

    def entries(name):
        lo = fns[name]['lo']
        e = []
        for addr in [lo] + stubs_of[lo]:
            for (nm, p, d) in ld.get(addr, []):
                e.append(('ld', '%s=%#x %s (%s)' % (nm, addr, p, 'default' if d else 'non-default')))
        for (c, a) in sorted(calls[lo]):
            e.append(('call', '%s %#x' % (c, a)))
        for (c, a) in sorted(codeaddr[lo]):
            e.append(('code-addr', '%s %#x' % (c, a)))
        for a in sorted(datawords[lo]):
            e.append(('data-word', '%#x' % a))
        return e

    def verdict(name, seen):
        e = entries(name)
        if any(k in ('code-addr', 'data-word') for k, _ in e) or \
                any(k == 'ld' and '(default)' in x for k, x in e):
            return 'ENTERABLE'
        vs = []
        for k, x in e:
            if k == 'call':
                c = x.split()[0]
                if c not in seen:
                    vs.append(verdict(c, seen | {c}))
        if 'ENTERABLE' in vs:
            return 'ENTERABLE'
        if any(k == 'ld' for k, _ in e) or 'NON-DEFAULT' in vs:
            return 'NON-DEFAULT'
        return 'DEAD'

    print('# auipc instructions seen (not used as code-address forms): %d' % nauipc)
    for name in want:
        if name not in fns:
            print('%s\tabsent' % name)
            continue
        e = entries(name)
        print('%s\t%#x\t%s' % (name, fns[name]['lo'], verdict(name, {name})))
        for k, x in e:
            extra = ''
            if k == 'call':
                c = x.split()[0]
                extra = '\t(caller %s)' % verdict(c, {name, c})
            print('  %s\t%s%s' % (k, x, extra))


if __name__ == '__main__':
    main()
