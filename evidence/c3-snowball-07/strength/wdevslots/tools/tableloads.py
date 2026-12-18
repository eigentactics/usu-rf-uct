#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Every lw with displacement -1704 in a ROM listing whose base resolves (slotbase backward walk, all
paths) to 0x3fce0000, i.e. every load of pp_wdev_funcs (0x3fcdf958). Prints func, addr, dest, classes."""
import sys, importlib.util
spec = importlib.util.spec_from_file_location('slotbase', __file__.replace('tableloads.py', 'slotbase.py'))
sys.argv = ['slotbase', sys.argv[1], sys.argv[2], '0']; sb = importlib.util.module_from_spec(spec); spec.loader.exec_module(sb)
for fn, L in sb.funcs.items():
    P = None
    for i, (a, op, x, _) in enumerate(L):
        if op in ('lw', 'c.lw') and len(x) == 2 and x[1].startswith('-1704('):
            b = x[1][6:-1]; P = P or sb.preds(fn); cls = sb.classify(fn, i, b, P)
            print(fn, hex(a), x[0], '|'.join(sorted(cls)), 'TABLE' if 'K:3fce0000' in cls else ('PARTIAL' if any(c == 'K:3fce0000' for c in cls) else 'NOT'), sep='\t')
