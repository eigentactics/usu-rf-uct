#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 31; shipped unchanged otherwise.
"""Over-approximate the a0 return-value set of an RV32 function in a relocatable .o.

Reviewer tool (infeasible-review-31). Forward dataflow over the function's CFG:
each register holds a set of abstract values (int constants, 'call:NAME' tokens,
or TOP).  Branches take both arms (no path pruning), so the result is a superset
of the real return set.  Calls clobber caller-saved regs; a0 becomes 'call:NAME'.
Tail calls (auipc t1 / jr t1) contribute 'call:NAME'.  'j .' self-jumps are
terminal hangs.  call: tokens that reach a return are then resolved recursively
by disassembling the callee from the object that defines it.

usage: retset.py FUNC obj.o [obj.o ...]   (first object that defines FUNC is used)
"""
import re, subprocess, sys

TOP = 'TOP'
CALLER_SAVED = ['ra','t0','t1','t2','a0','a1','a2','a3','a4','a5','a6','a7','t3','t4','t5','t6']
CAP = 16

def disasm(obj, func):
    out = subprocess.run(['riscv32-esp-elf-objdump', '-dr', '--no-show-raw-insn',
                          f'--disassemble={func}', obj], capture_output=True, text=True).stdout
    insns, cur, started = [], None, False
    for line in out.splitlines():
        if re.match(rf'^[0-9a-f]+ <{re.escape(func)}>:$', line):
            started = True; continue
        if not started: continue
        if line.startswith('Disassembly of section'):
            if insns: break
            continue
        m = re.match(r'^\s+([0-9a-f]+):\t(\S+)\s*(.*)$', line)
        if m and not re.match(r'^R_RISCV', m.group(2)):
            addr = int(m.group(1), 16); mn = m.group(2); ops = m.group(3).split('#')[0].strip()
            cur = {'addr': addr, 'mn': mn, 'ops': ops, 'rel': []}
            insns.append(cur); continue
        m = re.match(r'^\s+([0-9a-f]+): (R_RISCV_\w+)\s+(\S+)', line)
        if m and cur is not None:
            if m.group(2) != 'R_RISCV_RELAX':
                cur['rel'].append((m.group(2), m.group(3)))
    return insns

def defining_obj(func, objs):
    for o in objs:
        out = subprocess.run(['riscv32-esp-elf-nm', o], capture_output=True, text=True).stdout
        for l in out.splitlines():
            p = l.split()
            if len(p) == 3 and p[2] == func and p[1] in 'TtWw':
                return o, p[1]
    return None, None

def imm(s):
    return int(s, 0)

def analyze(func, objs, depth=0, seen=None):
    seen = seen or set()
    obj, kind = defining_obj(func, objs)
    if obj is None:
        return {'unresolved': True}, [f'{func}: no definition in given objects']
    insns = disasm(obj, func)
    idx = {i['addr']: n for n, i in enumerate(insns)}
    notes = [f'{func}: defined in {obj} (nm type {kind}), {len(insns)} insns']
    def target(ins):
        t = ins['ops'].split(',')[-1].split()[0]
        return int(t, 16)
    start = {r: {TOP} for r in ['a0','a1','a2','a3','a4','a5','a6','a7','s0','s1','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t0','t1','t2','t3','t4','t5','t6','ra','sp']}
    states = {0: start}
    work = [0]
    rets, hangs, tails = set(), [], set()
    pending_auipc = None
    while work:
        n = work.pop()
        st = {k: set(v) for k, v in states[n].items()}
        ins = insns[n]; mn, ops = ins['mn'], [o.strip() for o in ins['ops'].split(',')] if ins['ops'] else []
        succ = [n + 1] if n + 1 < len(insns) else []
        def setv(r, v):
            if r != 'zero': st[r] = v
        def get(r):
            return {0} if r == 'zero' else st.get(r, {TOP})
        if mn == 'li':
            setv(ops[0], {imm(ops[1])})
        elif mn == 'mv':
            setv(ops[0], set(get(ops[1])))
        elif mn == 'addi':
            src = get(ops[1])
            setv(ops[0], {TOP} if TOP in src or any(isinstance(v,str) for v in src) or ins['rel'] else {((v + imm(ops[2])) & 0xffffffff) for v in src})
        elif mn == 'lui':
            setv(ops[0], {TOP} if ins['rel'] else {(imm(ops[1]) << 12) & 0xffffffff})
        elif mn == 'auipc':
            setv(ops[0], {TOP})
        elif mn == 'jalr' and ops == ['ra']:
            callee = next((s for t, s in insns[n-1]['rel'] if t == 'R_RISCV_CALL'), None) if n else None
            for r in CALLER_SAVED: st[r] = {TOP}
            st['a0'] = {f'call:{callee}'} if callee else {'call:?'}
        elif mn == 'jalr':  # indirect call through register
            for r in CALLER_SAVED: st[r] = {TOP}
            st['a0'] = {'call:indirect'}
        elif mn == 'jr' and ops == ['t1']:
            callee = next((s for t, s in insns[n-1]['rel'] if t == 'R_RISCV_CALL'), None)
            tails.add(callee or '?'); succ = []
        elif mn == 'ret':
            rets |= {v if not isinstance(v, int) else ((v & 0xffffffff) - (1 << 32) if v & 0x80000000 else v & 0xffffffff) for v in get("a0")}
            succ = []
        elif mn == 'jr' or mn == 'jal':
            rets.add('UNHANDLED:' + mn); succ = []
        elif mn == 'j':
            t = target(ins)
            for typ, sym in ins['rel']:
                pass
            if t == ins['addr']:
                hangs.append(hex(t)); succ = []
            else:
                succ = [idx[t]]
        elif mn.startswith('b'):
            succ = succ + [idx[target(ins)]]
        else:
            if ops and mn not in ('sw','sh','sb') and re.match(r'^[a-z]\w*$', ops[0]):
                setv(ops[0], {TOP})
        for s in succ:
            old = states.get(s)
            if old is None:
                states[s] = {k: set(v) for k, v in st.items()}; work.append(s); continue
            changed = False
            for k, v in st.items():
                if not v <= old[k]:
                    old[k] |= v
                    if len(old[k]) > CAP: old[k] = {TOP}
                    changed = True
            if changed: work.append(s)
    reach = len(states)
    notes.append(f'{func}: reached {reach}/{len(insns)} insns; hang self-jumps at {hangs}; ret a0 set {sorted(map(str, rets))}; tail calls {sorted(tails)}')
    final = set()
    pending = [v for v in rets if isinstance(v, str)] + [f'call:{t}' for t in tails]
    final |= {v for v in rets if isinstance(v, int)}
    for p in pending:
        if p.startswith('call:') and p[5:] not in ('?', 'indirect') and p[5:] not in seen and depth < 6:
            sub, subnotes = analyze(p[5:], objs, depth + 1, seen | {func})
            notes += subnotes
            if isinstance(sub, dict):
                final.add(f'UNRESOLVED({p})')
            else:
                final |= sub
        else:
            final.add(f'UNRESOLVED({p})')
    return final, notes

if __name__ == '__main__':
    res, notes = analyze(sys.argv[1], sys.argv[2:])
    for l in notes: print('  ' + l)
    if isinstance(res, dict): print('RESULT unresolved'); sys.exit(2)
    ints = sorted(v for v in res if isinstance(v, int)); syms = sorted(v for v in res if not isinstance(v, int))
    print(f'RETURN SET {sys.argv[1]}: ' + ', '.join([str(v) if v < 0 else hex(v) for v in ints] + syms))
