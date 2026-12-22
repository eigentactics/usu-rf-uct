#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Class-L sites: libmesh conditional branches comparing a load of g_log_level with a constant, in bodies an app
cannot call directly. With g_log_level == 3 after esp_wifi_init (review 70), exactly one outcome is feasible.
Bodies an ungated public wrapper reaches before init (w5x_global_overrides.json "pre_init_bodies", the checked
frontier of review 74) are excluded. Each site records whether the lw's base register was traced, in the same
block, to an upper-address load carrying R_RISCV_HI20 g_log_level ("hi_pairing": "checked") or the usual HI20/LO12 pairing is assumed
("assumed": the lui sits in an earlier block).
usage: classl.py LIBMESH.a CALLER_ARGS.json EDGES_DIR REPORT.json OUT.json [W5X_GLOBAL_OVERRIDES.json]"""
import json, re, subprocess, sys, glob, os
lib, ca_path, edges, report, out = sys.argv[1:6]
B = sorted(glob.glob(os.path.expanduser('~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin')))[-1]
ca = json.load(open(ca_path))
pre_init = set(json.load(open(sys.argv[6])).get("pre_init_bodies", {})) if len(sys.argv) > 6 else set()
rep = {x['key']: x for x in json.load(open(report))['results']}
dis = subprocess.run([f'{B}/riscv32-esp-elf-objdump', '-dr', '--no-show-raw-insn', lib], capture_output=True, text=True).stdout
raw = subprocess.run([f'{B}/riscv32-esp-elf-objdump', '-d', lib], capture_output=True, text=True).stdout
# instruction lengths from the raw listing
length = {}
fn = None
for l in raw.splitlines():
    m = re.match(r'^[0-9a-f]+ <([^>]+)>:', l)
    if m:
        if not m.group(1).startswith('.L'): fn = m.group(1)
        continue
    m = re.match(r'\s+([0-9a-f]+):\s+([0-9a-f]+)\s', l)
    if m and fn: length[(fn, int(m.group(1), 16))] = len(m.group(2)) // 2
funcs, labels = {}, {}
fn = None
for l in dis.splitlines():
    m = re.match(r'^([0-9a-f]+) <([^>]+)>:', l)
    if m:
        if m.group(2).startswith('.L') and fn is not None:
            labels[fn].add(int(m.group(1), 16))   # a local label inside fn: a block start
        else:
            fn = m.group(2); funcs[fn] = []; labels[fn] = set()
        continue
    if fn is None: continue
    m = re.match(r'\s+([0-9a-f]+):\s+R_RISCV_(\w+)\s+(\S+)', l)
    if m and funcs[fn]:
        funcs[fn][-1]['rel'].append((m.group(2), m.group(3))); continue
    m = re.match(r'\s+([0-9a-f]+):\s+(\S+)\s*([^#<]*)', l)
    if m:
        funcs[fn].append(dict(off=int(m.group(1), 16), op=m.group(2), a=[x.strip() for x in m.group(3).split(',') if x.strip()], rel=[]))
BR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz'}
def cmp(op, x, y):
    s = lambda v: v - (1 << 32) if v >= 1 << 31 else v
    return {'beq': x == y, 'bne': x != y, 'blt': s(x) < s(y), 'bge': s(x) >= s(y), 'bltu': x < y, 'bgeu': x >= y}[op]
rows, skipped = [], []
for key, x in rep.items():
    if x['outcome'] != 'accepted' or key not in funcs: continue
    c = ca.get(key)
    if c is None or 'public' in (c.get('unconstrained') or ()) or key in pre_init: continue
    ins = funcs[key]
    # block boundaries: branch/jump targets (relocation targets resolved by label offsets) are approximated by
    # every offset some branch or jump names, plus every instruction after a branch/jump/call
    targets = set(labels[key])
    for i in ins:
        if i['op'] in BR | {'j', 'jal'} and i['a']:
            t = i['a'][-1].split()[0]
            if re.match(r'^[0-9a-f]+$', t): targets.add(int(t, 16))
    ow = set(x['branches']['one_way_sites'])
    ce = {c2['case']: c2 for c2 in json.load(open(f'{edges}/{key}.json'))['cases']}
    for n, i in enumerate(ins):
        if i['op'] not in BR: continue
        regs = i['a'][:-1]
        if i['op'] in ('beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz'):
            op = {'beqz': 'beq', 'bnez': 'bne', 'blez': 'bge', 'bgez': 'bge', 'bltz': 'blt', 'bgtz': 'blt'}[i['op']]
            regs = {'blez': ['zero', regs[0]], 'bgtz': ['zero', regs[0]]}.get(i['op'], [regs[0], 'zero'])
        else:
            op = i['op']
        vals = {}
        ok = True
        for r in set(regs):
            if r == 'zero': vals[r] = ('const', 0); continue
            d = None
            for j in range(n - 1, -1, -1):
                p = ins[j]
                if p['op'] in BR | {'j', 'jal', 'jalr', 'jr', 'ret', 'call'} or any(t in ('CALL', 'CALL_PLT') for t, _ in p['rel']):
                    break
                if p['a'] and p['a'][0] == r:
                    d = p; break
                if ins[j]['off'] in targets:  # a label: other predecessors may reach the site
                    break
            if d is None: ok = False; break
            if d['op'] == 'li':
                vals[r] = ('const', int(d['a'][1], 0) & 0xffffffff)
            elif d['op'] == 'lw' and any(t == 'LO12_I' and s == 'g_log_level' for t, s in d['rel']):
                # the base register's %hi: a lui with R_RISCV_HI20 g_log_level earlier in the same block
                base = re.search(r'\((\w+)\)', d['a'][1]).group(1)
                pairing = 'assumed'
                for q in range(ins.index(d) - 1, -1, -1):
                    pq = ins[q]
                    if pq['a'] and pq['a'][0] == base:
                        if pq['op'] == 'lui' and any(t == 'HI20' and s2 == 'g_log_level' for t, s2 in pq['rel']):
                            pairing = 'checked'
                        break
                    if ins[q + 1]['off'] in targets or pq['op'] in BR | {'j', 'jal', 'jalr', 'jr', 'ret', 'call'}:
                        break
                vals[r] = ('log', pairing)
            else:
                ok = False; break
            # no label between the definition and the site
            if any(q['off'] in targets for q in ins[ins.index(d) + 1:n + 1]): ok = False; break
        if not ok or sorted(v[0] for v in vals.values()).count('log') != 1 or len(set(regs)) != 2 and regs[0] != regs[1]:
            continue
        a, b = (3 if vals[regs[0]][0] == 'log' else vals[regs[0]][1]), (3 if vals[regs[1]][0] == 'log' else vals[regs[1]][1])
        taken = cmp(op, a, b)
        site = f"0x{i['off']:x}"
        tgt = f"0x{int(i['a'][-1].split()[0], 16):x}"
        fall = f"0x{i['off'] + length[(key, i['off'])]:x}"
        feasible, infeasible = (tgt, fall) if taken else (fall, tgt)
        reached = set()
        for c2 in ce.values():
            if not c2['beyond_domain']: reached |= set(c2['edges'].get(site, ()))
        pairing = next(v[1] for v in vals.values() if v[0] == 'log')
        rows.append(dict(key=key, site=site, feasible=feasible, infeasible=infeasible, hi_pairing=pairing, one_way=site in ow,
                         reached=sorted(reached), consistent=reached <= {feasible}))
json.dump(rows, open(out, 'w'), indent=1)
import collections
print(len(rows), collections.Counter((r['one_way'], r['consistent']) for r in rows))
