#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Re-check a fieldflow DERIVED/ESCAPE_RET row with the switch tables resolved.

fieldflow.py takes every local label as a successor of an indirect `jr`. This script uses only the
targets the function's own jump tables name (the relocations of `.rela.rodata.FUNC`). From the
instruction after START, with REG holding the tracked address, it follows the control-flow graph
(branches, jumps and the jump-table targets of `jr`) until REG is redefined. It then prints every
reached instruction that reads REG. A load or store that only uses REG as its base is a field access.
Any other read (arithmetic, `mv`, a0 at `ret`) is a use of the address itself.

    python3 -B jtcheck.py MEMBER.o FUNC START REG [--all-labels]
--all-labels takes every local label as a `jr` target, as fieldflow.py does (the control: it must
reproduce fieldflow's rows).
    e.g. jtcheck.py ieee80211_input.o ieee80211_parse_beacon 0xfe s0
Needs riscv32-esp-elf binutils on PATH."""
import re
import subprocess
import sys

ALL = '--all-labels' in sys.argv
obj, fn, start, reg = [x for x in sys.argv[1:] if x != '--all-labels'][:4]
start = int(start, 0)
dis = subprocess.run(['riscv32-esp-elf-objdump', '-d', '--no-show-raw-insn', '--disassemble=' + fn, obj],
                     capture_output=True, text=True, check=True).stdout
ins, order, labels = {}, [], {}
for l in dis.splitlines():
    m = re.match(r'^([0-9a-f]+) <(\.L\d+)>:', l)
    if m:
        labels[m[2]] = int(m[1], 16)
        continue
    m = re.match(r'^\s+([0-9a-f]+):\t(\S+)\t?([^#<]*)', l)
    if m:
        a = int(m[1], 16)
        ins[a] = (m[2], m[3].strip())
        order.append(a)
rel = subprocess.run(['riscv32-esp-elf-readelf', '-rW', obj], capture_output=True, text=True, check=True).stdout
jt, on = set(), False
for l in rel.splitlines():
    if l.startswith('Relocation section'):
        on = ("'.rela.rodata.%s'" % fn) in l
        continue
    m = re.search(r'(\.L\d+) \+ 0$', l) if on else None
    if m:
        jt.add(labels[m[1]])
if ALL:
    jt = set(labels.values())
nxt = {order[i]: order[i + 1] for i in range(len(order) - 1)}
LOADS = ('lw', 'lh', 'lhu', 'lb', 'lbu')
STORES = ('sw', 'sh', 'sb')


def succ(a):
    mn, op = ins[a]
    if mn == 'ret':
        return []
    if mn == 'j':
        return [int(op.split()[0], 16)]
    if mn == 'jr':
        return sorted(jt)
    if mn.startswith('b'):
        return [int(op.split(',')[-1].split()[0], 16), nxt.get(a)]
    return [nxt.get(a)]


def writes_reg(mn, ops):
    return bool(ops) and ops[0] == reg and mn not in STORES and not mn.startswith('b') and mn not in ('j', 'jr', 'ret')


seen, work, field, other = set(), [nxt[start]], [], []
while work:
    a = work.pop()
    if a is None or a in seen:
        continue
    seen.add(a)
    mn, op = ins[a]
    ops = [o.strip() for o in op.split(',')] if op else []
    srcs = ops if mn in STORES else ops[1:]
    if mn == 'ret' and reg == 'a0':
        other.append((a, mn, op))
    for o in srcs:
        if o == reg:
            other.append((a, mn, op))
        elif re.fullmatch(r'-?\d+\(%s\)' % reg, o):
            field.append((a, mn, op))
    if writes_reg(mn, ops):
        continue
    work.extend(succ(a))
print('%s %s: %d jump-table targets, %d instructions reached from %#x with %s live' % (obj, fn, len(jt), len(seen), start, reg))
print('field accesses through %s: %s' % (reg, ', '.join('%#x %s %s' % x for x in sorted(field))))
print('other reads of %s: %s' % (reg, ', '.join('%#x %s %s' % x for x in sorted(other)) or 'none'))
