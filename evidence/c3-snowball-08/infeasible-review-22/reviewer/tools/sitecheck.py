#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reviewer-22 call-site argument checker (backward linear scan, fail-closed).
usage: sitecheck.py OBJ...
For every R_RISCV_CALL to esp_mesh_push_to_nwk_queue / mesh_set_io_process / mesh_set_router,
scan backwards in the same function for the a0 definition and then for the store that
defines word 0 of the pointed buffer (push: message type; set_io_process: subtype) and,
for set_io_process subtype 9, word 1 (the router pointer). For mesh_set_router, report
the a0 provenance. A label (join point) or any call crossed before the defining store is
reached, or a non-constant source, yields UNRESOLVED (must be checked by hand).
Flags: TYPE39 (push storing 39), SUBTYPE>12, NULL-ROUTER."""
import re, subprocess, sys
TGT = ('esp_mesh_push_to_nwk_queue', 'mesh_set_io_process', 'mesh_set_router')
def dis(obj):
    out = subprocess.run(['riscv32-esp-elf-objdump', '-dr', '--no-show-raw-insn', obj],
                         capture_output=True, text=True).stdout
    funcs = {}; cur = None
    for l in out.splitlines():
        m = re.match(r'^[0-9a-f]+ <([^>]+)>:$', l)
        if m and not m.group(1).startswith('.L'):
            cur = m.group(1); funcs[cur] = []; continue
        if cur is None: continue
        if m: funcs[cur].append(('LABEL', m.group(1))); continue
        m = re.match(r'^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$', l)
        if m and not m.group(2).startswith('R_RISCV'):
            funcs[cur].append(('I', int(m.group(1), 16), m.group(2), m.group(3).split('#')[0].strip())); continue
        m = re.match(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)', l)
        if m: funcs[cur].append(('R', int(m.group(1), 16), m.group(2), m.group(3)))
    return funcs
def back_const(ins, i, reg):
    """value of reg just before ins[i]: ('C',n) | ('SP',k) | ('REG',r) | None"""
    j = i - 1
    while j >= 0:
        e = ins[j]
        if e[0] == 'LABEL': return None
        if e[0] == 'I':
            op, a = e[2], [x.strip() for x in e[3].split(',')]
            if a and a[0] == reg:
                if op == 'li': return ('C', int(a[1], 0))
                if op == 'addi' and a[1] == 'sp': return ('SP', int(a[2]))
                if op == 'mv': return ('REG', a[1])
                return None
            if op in ('jalr', 'jal') : return None
        j -= 1
    return None
def store_to(ins, i, off, width=4):
    j = i - 1
    while j >= 0:
        e = ins[j]
        if e[0] == 'LABEL': return ('UNRESOLVED', 'label %s' % e[1])
        if e[0] == 'I':
            op, a = e[2], e[3]
            if op in ('jalr', 'jal'): return ('UNRESOLVED', 'call at %x' % e[1])
            m = re.match(r'(\w+),(-?\d+)\(sp\)', a.replace(' ', ''))
            if op in ('sw', 'sh', 'sb') and m:
                w = {'sw': 4, 'sh': 2, 'sb': 1}[op]; k = int(m.group(2))
                if k < off + width and k + w > off:
                    if op != 'sw' or k != off: return ('UNRESOLVED', 'partial store at %x' % e[1])
                    src = m.group(1)
                    if src == 'zero': return ('C', 0)
                    v = back_const(ins, j, src)
                    return v if v else ('UNRESOLVED', 'non-const %s at %x' % (src, e[1]))
        j -= 1
    return ('UNRESOLVED', 'no store')
for obj in sys.argv[1:]:
    for fn, ins in dis(obj).items():
        for i, e in enumerate(ins):
            if e[0] != 'R' or e[2] not in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT') or e[3] not in TGT: continue
            # call instruction index: the auipc at e[1]
            k = max(x for x in range(i) if ins[x][0] == 'I' and ins[x][1] == e[1])
            a0 = back_const(ins, k, 'a0'); flag = ''
            if e[3] == 'mesh_set_router':
                if a0 and a0[0] == 'C' and a0[1] == 0: flag = 'NULL-ROUTER'
                print('%s %s+%x -> %s a0=%s %s' % (obj.split('/')[-1], fn, e[1], e[3], a0, flag)); continue
            if not a0 or a0[0] != 'SP':
                print('%s %s+%x -> %s a0=%s UNRESOLVED' % (obj.split('/')[-1], fn, e[1], e[3], a0)); continue
            w0 = store_to(ins, k, a0[1])
            if e[3] == 'esp_mesh_push_to_nwk_queue':
                if w0[0] == 'C' and w0[1] == 39: flag = 'TYPE39'
                if flag:
                    st = store_to(ins, k, a0[1] + 4); flag += ' subtype=%s' % (st,)
                    if st[0] == 'C' and not (0 <= st[1] <= 12): flag += ' SUBTYPE>12'
                print('%s %s+%x -> push type=%s %s' % (obj.split('/')[-1], fn, e[1], w0, flag))
            else:
                if w0[0] == 'C' and not (0 <= w0[1] <= 12): flag = 'SUBTYPE>12'
                if w0[0] == 'C' and w0[1] == 9:
                    p = store_to(ins, k, a0[1] + 4)
                    flag += ' ptr=%s' % (p,)
                    if p[0] == 'C' and p[1] == 0: flag += ' NULL-ROUTER'
                print('%s %s+%x -> set_io subtype=%s %s' % (obj.split('/')[-1], fn, e[1], w0, flag))
