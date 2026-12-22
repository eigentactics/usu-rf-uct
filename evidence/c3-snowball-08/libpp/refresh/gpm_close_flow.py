#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""globflow.py with resolved function-pointer sites and seeded entry arguments (gpm-close, 2026-12-22).

    python3 -B gpm_close_flow.py [--resolve SPEC]... [--seed SPEC]... GLOBFLOW_ARGS...

Runs ../../libnet80211/globals/globflow.py unchanged, after two edits to its model:

  --resolve ARCH:FUNC@0xSITE=TARGET
      The jalr/jr at FUNC+SITE in archive ARCH (basename, e.g. libpp.a) becomes a direct call (jalr)
      or a direct tail call (jr) of the global function TARGET, so the callee is analysed with the
      caller's a0-a7 and its stores into the target are reported as rows of the census, its own escapes
      as escape rows. Use it only for a site whose slot contents are settled by a writer census (the
      README says which). The site's own ESC_IND row disappears; the JSON lists the resolution.
  --seed ARCH:FUNC:REG=SYM+OFF
      FUNC's entry state gets the address SYM+OFF in REG (joined with what globflow already gives it),
      and FUNC is queued. Use it for a value that reaches FUNC through memory the model does not follow
      (the README gives the chain). Every row reached from there is reported like any other row.

It also reports ESC_ROMJR rows: a target-derived address in a0-a7 at a ROM `jr` that is not a return
(globflow.py follows those jumps inside the function and reports nothing; a tail call through a slot
hands the registers on). Everything else, including the JSON layout, is globflow.py's; the JSON gains "resolved" and "seeded".
order_sweep.py can drive this script in place of globflow.py (it passes the remaining arguments on).
Controls: see controls-gpm-close.txt."""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GF = os.path.join(HERE, '..', '..', 'libnet80211', 'globals', 'globflow.py')


def load():
    spec = importlib.util.spec_from_file_location('globflow', GF)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def split_args(argv):
    res, seeds, rest = [], [], []
    i = 0
    while i < len(argv):
        if argv[i] in ('--resolve', '--seed') and i + 1 < len(argv):
            (res if argv[i] == '--resolve' else seeds).append(argv[i + 1])
            i += 2
        else:
            rest.append(argv[i])
            i += 1
    return res, seeds, rest


def main():
    res, seeds, rest = split_args(sys.argv[1:])
    gf = load()
    done = {'resolved': [], 'seeded': []}
    init0, run0 = gf.World.__init__, gf.World.run

    def find(w, arch, name):
        fs = [f for f in w.fns if f.rom is None and os.path.basename(f.arch) == arch and f.name == name]
        if len(fs) != 1:
            sys.exit('resolve/seed: %d functions named %s in %s' % (len(fs), name, arch))
        return fs[0]

    def init(self, args):
        init0(self, args)
        for spec in res:
            left, target = spec.split('=')
            fa, site = left.split('@')
            arch, name = fa.split(':')
            f = find(self, arch, name)
            site = int(site, 16)
            idx = [i for i, x in enumerate(f.insns) if x[0] == site]
            if len(idx) != 1:
                sys.exit('resolve: no instruction at %s+%#x' % (name, site))
            o, op, a = f.insns[idx[0]]
            if op not in ('jalr', 'jr'):
                sys.exit('resolve: %s+%#x is %s, not jalr/jr' % (name, site, op))
            tg, ext = self.callees(f, target)
            if ext or not tg:
                sys.exit('resolve: target %s is not a function in the model' % target)
            tail = op == 'jr'
            f.insns[idx[0]] = (o, 'jal', 'zero,0' if tail else 'ra,0')
            f.rel[o] = list(f.rel.get(o, [])) + [('R_RISCV_JAL', target, 0)]
            done['resolved'].append([arch, name, hex(site), op + ' ' + a, target, 'tail' if tail else 'call'])

    def run(self, targets):
        for spec in seeds:
            left, val = spec.split('=')
            arch, name, reg = left.split(':')
            sym, _, off = val.partition('+')
            f = find(self, arch, name)
            r = gf.target_obj(self, sym)
            obj, base = r[0], r[1]
            at = gf.P(obj, base + int(off or '0', 0))
            e = self.entry[f.key]
            e[reg] = frozenset(e.get(reg, frozenset([gf.U]))) | frozenset([at])
            self.queue.add(f.key)
            done['seeded'].append([arch, name, reg, sym, int(off or '0', 0)])
        return run0(self, targets)

    step0 = gf.World.step

    def step(self, f, i, op, a, regs, stack, rels):
        # ROM `jr rX` that is not a return: globflow follows it as an intra-function jump to every
        # instruction (a switch or a tail call through a slot) and reports nothing. A target-derived
        # register there may be handed to the tail-called function, so it is reported as ESC_ROMJR
        # (an escape row like ESC_IND; classed by hand: switch or tail call, and the slot).
        if f.rom is not None and op in ('jr', 'c.jr') and a and a[0] != 'ra':
            for r in gf.AREGS:
                if r in regs and gf.ptrs(regs[r]):
                    self.note('ESC_ROMJR', f, f.insns[i][0], 'jr %s %s' % (a[0], r), gf.ptrs(regs[r]))
        return step0(self, f, i, op, a, regs, stack, rels)

    gf.World.__init__, gf.World.run, gf.World.step = init, run, step
    sys.argv = [GF] + rest
    gf.main()
    if '--json' in rest:
        p = rest[rest.index('--json') + 1]
        d = json.load(open(p))
        d.update(done)
        json.dump(d, open(p, 'w'), indent=1, default=str)
    print('resolved:', done['resolved'])
    print('seeded:', done['seeded'])


if __name__ == '__main__':
    main()
