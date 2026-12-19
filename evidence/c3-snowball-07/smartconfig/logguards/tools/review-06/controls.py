# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 06 (infeasible-review-06); shipped unchanged otherwise.
import sys, json, re, copy, collections
sys.path.insert(0, sys.argv[1])
import bslice
m = dict(l.split() for l in open('fn2obj.txt'))
sites = json.load(open('../blind/sites-neutral.json'))

def rebuild(f, ins):
    g = bslice.Func.__new__(bslice.Func)
    g.obj, g.name, g.ins = f.obj, f.name, ins
    g.by_pc = {i.pc: i for i in ins}
    g._symtab(); g._cfg()
    return g

def defpcs(why):
    lw = [int(x, 16) for x in re.findall(r'(0x[0-9a-f]+) lw ', why)]
    lui = [int(x, 16) for x in re.findall(r'(0x[0-9a-f]+) lui ', why)]
    return lw, lui

res = collections.Counter(); fails = []
for s in sites:
    n = s['body']; site = int(s['site'], 16)
    f = bslice.get_func(m[n], n)
    v, r, arm, why = bslice.check_site(f, site)
    assert v == 'APPROVE'
    lw, lui = defpcs(why)
    muts = {}
    def mut(name, fn):
        ins = copy.deepcopy(f.ins); byp = {i.pc: i for i in ins}
        extra = fn(ins, byp)
        g = rebuild(f, ins)
        if extra: extra(g)
        muts[name] = bslice.check_site(g, site)[0]
    def m1(ins, b):
        i = b[lw[0]]; i.relocs = [(t, sy, 4 if t == 'R_RISCV_LO12_I' else a) for t, sy, a in i.relocs]
    def m2(ins, b):
        i = b[lw[0]]; i.relocs = [(t, 'g_log_level' if t == 'R_RISCV_LO12_I' else sy, a) for t, sy, a in i.relocs]
    def m3(ins, b):
        i = b[lui[0]]; i.relocs = [(t, 'g_mesh_ie' if t == 'R_RISCV_HI20' else sy, a) for t, sy, a in i.relocs]
    def m4(ins, b):
        i = b[lw[0]]; i.ops[1] = re.sub(r'^0\(', '332(', i.ops[1])
    def m5(ins, b):  # merge: an extra predecessor of the site from an instruction defining R otherwise
        def add(g):
            cands = [k for k, i in enumerate(g.ins) if i.pc not in lw and g.defs(k) and r in g.defs(k) and g.ins[k].pc != site]
            src = g.ins[cands[0]].pc if cands else None
            if src is None:
                g.preds[site].append(g.ins[0].pc)  # entry: R live-in
            else:
                g.preds[site].append(src)
        return add
    def m6(ins, b):  # call between load and test: turn the insn right before site into a call (if not the lw itself)
        k = [j for j, i in enumerate(ins) if i.pc == site][0] - 1
        if ins[k].pc in lw:
            # move: make the lw's base come from a call instead -> lui replaced by jalr
            i = b[lui[0]]; i.mn = 'jalr'; i.ops = ['ra']; i.relocs = []
        else:
            ins[k].mn = 'jalr'; ins[k].ops = ['ra']; ins[k].relocs = []
    def m7(ins, b):  # base register taken from a different register
        i = b[lw[0]]; base = re.search(r'\((\w+)\)', i.ops[1]).group(1)
        i.ops[1] = '0(%s)' % ('a0' if base != 'a0' else 'a1')
    def m8(ins, b):  # lui with relocation addend 4
        i = b[lui[0]]; i.relocs = [(t, sy, 4 if t == 'R_RISCV_HI20' else a) for t, sy, a in i.relocs]
    for nm, fn in [('lo12_addend4', m1), ('lo12_other_global', m2), ('hi20_other_global', m3),
                   ('slot_332', m4), ('merge_pred', m5), ('call_clobber', m6), ('base_reg_swap', m7), ('hi20_addend4', m8)]:
        mut(nm, fn)
    for k, v in muts.items():
        res[(k, v)] += 1
        if v != 'REJECT': fails.append((n, s['site'], k))
for k in sorted(res): print(k, res[k])
print('mutations NOT rejected:', fails[:30], len(fails))
