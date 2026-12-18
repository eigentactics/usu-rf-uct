#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pp_wdev_funcs slot map from flash wdev_funcs_init (objdump -dr listing of that function on stdin):
tracks base registers (a5 = table, addi rX,a5,N) and symbol values (lui+mv/addi with LO12 reloc), and
prints 'offset symbol' for every store into the table."""
import sys, re
val, base, out, pend = {}, {}, {}, None
for l in sys.stdin:
    r = re.search(r'R_RISCV_LO12_I\s+(\S+)', l)
    if r:
        if pend: val[pend] = r.group(1)
        pend = None; continue
    m = re.match(r'\s+([0-9a-f]+):\s+(\S+)\s*(.*)', l)
    if not m or 'R_RISCV' in l: continue
    a, op, args = m.groups(); x = [t.strip() for t in args.split('#')[0].split(',')]; pend = None
    if op == 'mv' and x == ['a5', 'a0']: base = {'a5': 0}; continue
    if op == 'mv' and x[0] == x[1]: pend = x[0]; continue
    if op == 'addi' and len(x) == 3 and x[0] == x[1] and x[0] not in base: pend = x[0]; continue
    # addi on a table base is a base advance (e.g. `addi a5,a5,768`), not a %lo materialisation
    # (review 23): wdev_funcs_init never builds a symbol address in a base register.
    if op == 'addi' and len(x) == 3 and x[1] in base: base[x[0]] = base[x[1]] + int(x[2]); val.pop(x[0], None); continue
    if op == 'sw':
        mm = re.match(r'(-?\d+)\((\w+)\)', x[1])
        if mm and mm.group(2) in base: out[base[mm.group(2)] + int(mm.group(1))] = val.get(x[0], '?' + x[0])
        continue
    if x and x[0]:
        val.pop(x[0], None)
        if x[0] in base and op not in ('sw', 'sh', 'sb') and not op.startswith('b'): base.pop(x[0])
for k in sorted(out): print(k, out[k])
