#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM cross-check for a g_ic field (pt-apply, 2026-12-21; same method as PROOF-wcp-gic116 §3).

    python3 -B romgic.py ROM_LISTING LO HI

ROM_LISTING is `objdump -d --no-show-raw-insn` of a C3 ROM ELF. For every ROM function that loads
g_ic_ptr (`lui r,0x3fce0` then `lw x,-1952(r)`), print each store whose immediate is in [LO, HI] and
whose base is not sp, with how its base register was last set before it in program order
(`gicptr` if that is the g_ic_ptr load, else the defining mnemonic and its source offset).
No instruction text is printed. Intraprocedural only: a callee receiving g_ic is premise E's."""
import re, sys
lo, hi = int(sys.argv[2]), int(sys.argv[3])
FN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:')
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
body, cur = {}, None
for l in open(sys.argv[1]):
    m = FN.match(l)
    if m: cur = m[2]; body[cur] = []; continue
    m = INS.match(l)
    if m and cur: body[cur].append((m[1], m[2], m[3].split('#')[0].strip()))
n = 0
for f, ins in body.items():
    luis = {o.split(',')[0] for a, mn, o in ins if mn in ('lui', 'c.lui') and o.endswith(',0x3fce0')}
    gp = set()
    for a, mn, o in ins:
        m = re.fullmatch(r'(\w+),-1952\((\w+)\)', o)
        if mn == 'lw' and m and m[2] in luis: gp.add(m[1])
    if not gp: continue
    n += 1; out = []
    for i, (a, mn, o) in enumerate(ins):
        m = re.fullmatch(r'(\w+),(-?\d+)\((\w+)\)', o)
        if mn not in ('sw', 'sh', 'sb') or not m or m[3] == 'sp' or not lo <= int(m[2]) <= hi: continue
        b, how = m[3], 'entry'
        for a2, mn2, o2 in reversed(ins[:i]):
            if mn2.startswith(('s', 'b', 'j')) and mn2 not in ('sub', 'slli', 'srli', 'srai', 'sll', 'srl', 'sra', 'slt', 'sltu', 'slti', 'sltiu', 'seqz', 'snez'): continue
            if o2.split(',')[0] == b:
                mm = re.fullmatch(r'\w+,(-?\d+)\((\w+)\)', o2)
                how = ('gicptr' if mn2 == 'lw' and mm and mm[1] == '-1952' and mm[2] in luis
                       else '%s %s(%s)' % (mn2, mm[1], mm[2]) if mm else mn2)
                break
        out.append('%s+0x%x:%s off=%s base<-%s' % (f, int(a, 16) - int(ins[0][0], 16), mn, m[2], how))
    print('%-34s %s' % (f, '; '.join(out) or '-'))
print('# functions loading g_ic_ptr: %d' % n)
