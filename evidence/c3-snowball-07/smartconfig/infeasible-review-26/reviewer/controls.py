#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 26 (infeasible-review-26); shipped unchanged otherwise.
"""Mutation controls for scan.py. Applies each mutation to a copy of every real site and
re-runs the analysis of that body. Usage: controls.py scan.tsv sc_*.dis"""
import sys, csv, copy
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan

rows = list(csv.DictReader(open(sys.argv[1]), delimiter='\t'))
funcs = {}
for p in sys.argv[2:]:
    m = p.split('/')[-1].replace('.dis', '.o')
    for f in scan.parse(p, m): funcs[(m, f['name'])] = f

NEW = [0x100000]
def mk(mn, ops, rel=None):
    NEW[0] += 2
    return {'pc': NEW[0], 'mn': mn, 'ops': ops, 'rel': rel or []}

def verdict(f, pc, mut):
    ins, states, _ = scan.analyse(f, mut)
    for r in scan.classify(f, ins, states):
        if r[0] == pc: return r[3]
    return 'REJECT(no-interesting-tag)'

def at(ins, pc):
    return next(n for n, i in enumerate(ins) if i['pc'] == pc)

SITE_PC = 0x200000
def insert_before(pc, new):
    """Insert new code so that every edge into the site (fallthrough AND branch targets) passes
    through it: the first inserted instruction takes over the site's pc and the site moves to
    SITE_PC. Callers must look the site up at SITE_PC."""
    def m(ins):
        ins = copy.deepcopy(ins); n = at(ins, pc)
        nw = copy.deepcopy(new)
        site = ins[n]
        origpc = site['pc']
        site['pc'] = SITE_PC
        for i in nw:
            if i['ops'] and i['ops'][-1] == 'SITE': i['ops'][-1] = '%x' % SITE_PC
        nw[0]['pc'] = origpc
        return ins[:n] + nw + ins[n:]
    return m

def edit(pc, fn):
    def m(ins):
        ins = copy.deepcopy(ins); fn(ins[at(ins, pc)]); return ins
    return m

def slot_load_pc(f, b_pc, reg):
    ins = f['ins']; n = at(ins, b_pc)
    for k in range(n - 1, -1, -1):
        i = ins[k]
        if i['mn'] == 'lw' and i['ops'][0] == reg and i['ops'][1].startswith('332('): return i['pc']
    return None

def g_load_pcs(r): return [int(x, 16) for x in r['gload'].split(',')]

results = {}
def rec(name, ok, detail):
    t = results.setdefault(name, [0, 0, []])
    t[0] += 1
    if ok: t[1] += 1
    else: t[2].append(detail)

for r in rows:
    if r['class'] not in ('A', 'B'): continue
    f = funcs[(r['member'], r['body'])]
    pc = int(r['pc'], 16); reg = r['ops'].split(',')[0]; cls = r['class']
    det = (r['body'], r['pc'], reg)
    # baseline unchanged
    rec('baseline (no mutation) still %s' % cls, verdict(f, pc, None) == cls, det)
    # M1: G load relocation symbol changed to a different global
    def chsym(i):
        i['rel'] = [('R_RISCV_LO12_I', 'SC_TAG') if x[0] == 'R_RISCV_LO12_I' else x for x in i['rel']]
    v = None
    muts = [edit(g, chsym) for g in g_load_pcs(r)]
    def comp(ms):
        def m(ins):
            for x in ms: ins = x(ins)
            return ins
        return m
    rec('M1 value from a different global (LO12_I -> SC_TAG)', verdict(f, pc, comp(muts)) not in ('A', 'B'), det)
    # M2: G load displacement 0 -> 4 (relocated, so wrong addend/field)
    def disp(i): i['ops'][1] = i['ops'][1].replace('0(', '4(', 1)
    rec('M2 G load displacement 0->4', verdict(f, pc, comp([edit(g, disp) for g in g_load_pcs(r)])) not in ('A', 'B'), det)
    # M3: call clobber between load and test
    v = verdict(f, SITE_PC, insert_before(pc, [mk('jalr', ['t0'])]))
    if reg in scan.CALLER:
        rec('M3 call inserted before test (caller-saved reg) rejects', v not in ('A', 'B'), det)
    else:
        rec('M3s call inserted before test (callee-saved reg) still accepted (psABI)', v == cls, det)
    # M4: spilled and overwritten
    spill = [mk('sw', [reg, '1000(sp)']), mk('li', [reg, '7']), mk('sb', [reg, '1001(sp)']), mk('lw', [reg, '1000(sp)'])]
    rec('M4 spill, partial overwrite of slot, reload rejects', verdict(f, SITE_PC, insert_before(pc, spill)) not in ('A', 'B'), det)
    spill_ok = [mk('sw', [reg, '1000(sp)']), mk('li', [reg, '7']), mk('lw', [reg, '1000(sp)'])]
    rec('M4+ spill, clobber reg, reload (slot intact) still accepted', verdict(f, SITE_PC, insert_before(pc, spill_ok)) == cls, det)
    spill_call = [mk('sw', [reg, '1000(sp)']), mk('addi', ['a0', 'sp', '1000']), mk('jalr', ['t0']), mk('lw', [reg, '1000(sp)'])]
    rec('M4c spill, stack address escapes to a call, reload rejects', verdict(f, SITE_PC, insert_before(pc, spill_call)) not in ('A', 'B'), det)
    # M5: a path that skips over a redefinition (merge)
    br = mk('bnez', ['t6', 'SITE']); li = mk('li', [reg, '5'])
    rec('M5 merge with a path giving a different value rejects', verdict(f, SITE_PC, insert_before(pc, [br, li])) not in ('A', 'B'), det)
    if cls == 'B':
        sp_ = slot_load_pc(f, pc, reg)
        def off(i): i['ops'][1] = i['ops'][1].replace('332(', '336(', 1)
        v = verdict(f, pc, edit(sp_, off))
        rec('M6 B: slot offset 332 -> 336 rejects (becomes other-slot)', v not in ('A', 'B'), det + (v,))
        def base(i): i['ops'][1] = '332(gp)'
        rec('M7 B: slot load from a different base reg rejects', verdict(f, pc, edit(sp_, base)) not in ('A', 'B'), det)
    if cls == 'A':
        # HI20 symbol on every lui g_osi_funcs_p in the body changed
        def m(ins):
            ins = copy.deepcopy(ins)
            for i in ins:
                i['rel'] = [('R_RISCV_HI20', 'g_mesh_ie') if x == ('R_RISCV_HI20', 'g_osi_funcs_p') else x for x in i['rel']]
            return ins
        rec('M8 A: HI20 symbol changed to another global rejects', verdict(f, pc, m) not in ('A', 'B'), det)

for k, (n, ok, bad) in results.items():
    print('%-70s %d/%d%s' % (k, ok, n, ('  FAIL ' + str(bad[:5])) if bad else ''))
