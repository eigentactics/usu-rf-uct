#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Check xtemu.decode against objdump -d listings: every instruction line must decode to the same
mnemonic and operands, each operand of the kind xtemu.FORMAT names (address, FP or boolean
register, boolean group, immediate, target).  Usage: check_decode.py LISTING...   (prints a per-file summary)"""
import collections, re, sys
import xtemu

LINE = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)(?:\s+(.*))?$")
for path in sys.argv[1:]:
    ok = 0; bad = collections.Counter(); unmodelled = collections.Counter(); shown = 0
    for line in open(path):
        m = LINE.match(line)
        if not m or m.group(3) == ".byte":
            continue
        pc, raw, name, rest = int(m.group(1), 16), m.group(2), m.group(3), (m.group(4) or "").strip()
        value = int(raw, 16)
        b = value.to_bytes(len(raw) // 2, "little") + b"\0"
        got = xtemu.decode(b[0], b[1], b[2], pc)
        if got is None or got[0] != len(raw) // 2:
            unmodelled[name] += 1
            continue
        size, gname, gops = got
        fmt = xtemu.FORMAT.get(gname, "r")
        texts = [x.strip() for x in rest.split(",")] if rest else []
        try:      # an operand of the wrong kind (f3 for an address register, say) is a mismatch, not a crash
            want = [xtemu.operand_value(kind, text.split()[0]) for kind, text in zip(fmt, texts)]
        except ValueError:
            want = None
        if gname == name and want is not None and len(texts) == len(fmt) == len(gops) and all((a - b) & 0xFFFFFFFF == 0 for a, b in zip(want, gops)):
            ok += 1
        else:
            bad[name] += 1
            if shown < 8:
                shown += 1
                print("  MISMATCH", line.rstrip(), "->", gname, gops)
    print(f"{path.split('/')[-1]}: {ok} match, {sum(bad.values())} mismatch {dict(bad)}, "
          f"{sum(unmodelled.values())} unmodelled {dict(unmodelled.most_common(40))}")
