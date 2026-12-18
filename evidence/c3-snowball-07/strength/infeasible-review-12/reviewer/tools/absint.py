#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 12 (infeasible-review-12); shipped unchanged otherwise.
"""Tiny constant-set abstract interpreter over objdump -dr output for a single function.
Values: frozenset of ints, or None (= TOP). Tracks registers and the byte at sp+15 (and any sp+N byte slots).
Assumptions (stated in REVIEW.md): RV32 psABI (callee preserves s0-s11, sp); lbu from g_mesh_is_started -> {0} (Lemma M);
a stack slot whose address is materialised (addi rX,sp,N) is set to TOP at every later call."""
import re, sys
TOP = None
import os
NO_M = os.environ.get('NO_LEMMA_M') == '1'
INSN = re.compile(r'^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*?)\s*(#.*)?$')
RELOC = re.compile(r'^\s*([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)')
LABEL = re.compile(r'^([0-9a-f]+) <([^>]+)>:')
CALLER_SAVED = ['ra','a0','a1','a2','a3','a4','a5','a6','a7','t0','t1','t2','t3','t4','t5','t6']

def parse(path, fn):
    insns, relocs, labels, cur = {}, {}, {}, None
    for line in open(path):
        m = LABEL.match(line)
        if m:
            labels[m.group(2)] = int(m.group(1), 16)
            if m.group(2) == fn: cur = True
            elif cur and not m.group(2).startswith('.L'): cur = False
            continue
        if line.startswith('Disassembly of section'):
            if cur: cur = False
            continue
        if not cur: continue
        m = RELOC.match(line)
        if m:
            relocs.setdefault(int(m.group(1),16), []).append((m.group(2), m.group(3))); continue
        m = INSN.match(line)
        if m:
            a = int(m.group(1),16)
            ops = [o.strip() for o in m.group(4).split(',')] if m.group(4) else []
            insns[a] = (m.group(3), ops, len(m.group(2))//2)
    return insns, relocs, labels

def join(x, y):
    if x is TOP or y is TOP: return TOP
    return x | y

def jstate(s, t):
    keys = (set(s) | set(t)) - {'_call'}
    out = {k: join(s.get(k, TOP), t.get(k, TOP)) for k in keys}
    if s.get('_call') == t.get('_call') and '_call' in s: out['_call'] = s['_call']
    return out

def mem(off): return 'sp+%d' % off

def run(path, fn, summaries, observe=None):
    insns, relocs, labels = parse(path, fn)
    start = min(insns)
    def target(a):
        for kind, sym in relocs.get(a, []):
            if 'BRANCH' in kind or 'JUMP' in kind: return labels[sym]
        raise SystemExit('no branch reloc at %x' % a)
    def callee(a):
        for kind, sym in relocs.get(a, []):
            if kind == 'R_RISCV_CALL': return sym
        return None
    init = {r: TOP for r in CALLER_SAVED}
    init['zero'] = frozenset([0])
    states = {start: init}; work = [start]; rets = TOP_SENTINEL = []
    retset = frozenset(); ret_top = False; escaped = set(); visits = {}
    observed = {}
    while work:
        a = work.pop(); st = dict(states[a])
        visits[a] = visits.get(a, 0) + 1
        if visits[a] > 200: raise SystemExit('no convergence at %x' % a)
        if observe and a in observe:
            observed[a] = jstate(observed[a], st) if a in observed else st
        op, ops, size = insns[a]
        nxt = a + size
        succ = []
        def get(r):
            if r == 'zero': return frozenset([0])
            return st.get(r, TOP)
        def setr(r, v):
            if r != 'zero': st[r] = v
        def imm(x): return int(x, 0)
        if op in ('li',):
            setr(ops[0], frozenset([imm(ops[1])])); succ = [nxt]
        elif op == 'mv':
            setr(ops[0], get(ops[1])); succ = [nxt]
        elif op == 'addi' and ops[1] == 'sp' and ops[0] != 'sp':
            escaped.add(imm(ops[2])); setr(ops[0], TOP); succ = [nxt]
        elif op in ('addi','andi','ori','slli','srli','sltiu') and ops[0] != 'sp':
            v = get(ops[1]); k = imm(ops[2])
            f = {'addi':lambda x:(x+k)&0xffffffff,'andi':lambda x:x&(k&0xffffffff),'ori':lambda x:x|(k&0xffffffff),
                 'slli':lambda x:(x<<k)&0xffffffff,'srli':lambda x:x>>k,'sltiu':lambda x:int(x<(k&0xffffffff))}[op]
            setr(ops[0], TOP if v is TOP else frozenset(f(x) for x in v)); succ = [nxt]
        elif op in ('lbu','lb','lw','lh','lhu'):
            m = re.match(r'(-?\d+)\((\w+)\)', ops[1]); off, base = int(m.group(1)), m.group(2)
            syms = [s for k, s in relocs.get(a, []) if k.startswith('R_RISCV_LO12')]
            if base == 'sp' and op == 'lbu' and mem(off) in st: setr(ops[0], st[mem(off)])
            elif 'g_mesh_is_started' in syms and not NO_M: setr(ops[0], frozenset([0]))   # Lemma M
            else: setr(ops[0], TOP)
            succ = [nxt]
        elif op in ('sb','sw','sh'):
            m = re.match(r'(-?\d+)\((\w+)\)', ops[1]); off, base = int(m.group(1)), m.group(2)
            if base == 'sp':
                v = get(ops[0])
                if op == 'sb' and v is not TOP: v = frozenset(x & 0xff for x in v)
                st[mem(off)] = v if op == 'sb' else TOP
            succ = [nxt]
        elif op in ('beqz','bnez','bgez','bltz'):
            v = get(ops[0]); t = target(a)
            cond = {'beqz':lambda x:x==0,'bnez':lambda x:x!=0,'bgez':lambda x:x<0x80000000,'bltz':lambda x:x>=0x80000000}[op]
            if v is TOP:
                if op == 'beqz': succ = [(t, {ops[0]: frozenset([0])}), nxt]
                elif op == 'bnez': succ = [t, (nxt, {ops[0]: frozenset([0])})]
                else: succ = [t, nxt]
            else:
                tv = frozenset(x for x in v if cond(x)); fv = frozenset(x for x in v if not cond(x))
                if tv: succ.append((t, {ops[0]: tv}))
                if fv: succ.append((nxt, {ops[0]: fv}))
        elif op in ('beq','bne','bltu','bgeu','blt','bge'):
            x, y = get(ops[0]), get(ops[1]); t = target(a)
            cond = {'beq':lambda p,q:p==q,'bne':lambda p,q:p!=q,'bltu':lambda p,q:p<q,'bgeu':lambda p,q:p>=q,
                    'blt':lambda p,q:(p^0x80000000)<(q^0x80000000),'bge':lambda p,q:(p^0x80000000)>=(q^0x80000000)}[op]
            if x is TOP or y is TOP:
                succ = [t, nxt]
                if op in ('beq','bne'):
                    for r, other in ((ops[0], y), (ops[1], x)):
                        if other is not TOP and len(other) == 1 and r != 'zero':
                            eq = t if op == 'beq' else nxt
                            succ = [(e, {r: other}) if e == eq else e for e in succ]
            else:
                pairs = [(p,q) for p in x for q in y]
                if any(cond(p,q) for p,q in pairs): succ.append(t)
                if any(not cond(p,q) for p,q in pairs): succ.append(nxt)
        elif op == 'j':
            succ = [target(a)]
        elif op == 'auipc':
            succ = [nxt]   # paired with following jalr/jr; handled there via reloc at this addr
            st['_call'] = callee(a)
        elif op in ('jalr','jr'):
            c = st.pop('_call', None)
            if op == 'jr' and ops[0] == 'ra':   # 'ret' sometimes printed as jr ra
                pass
            res = summaries.get(c, TOP) if c else TOP
            for r in CALLER_SAVED: st[r] = TOP
            for off in escaped: st[mem(off)] = TOP
            st['a0'] = res
            if op == 'jr':   # tail call: callee result is our result
                retset = TOP if (res is TOP or retset is TOP) else retset | res; succ = []
            else: succ = [nxt]
        elif op == 'ret':
            v = get('a0'); retset = TOP if (v is TOP or retset is TOP) else retset | v; succ = []
        elif op in ('sw','addi') and ops[0] == 'sp' or op == 'addi':
            succ = [nxt]
        else:
            # any other ALU op: result TOP
            if ops and ops[0] not in ('sp',): setr(ops[0], TOP)
            succ = [nxt]
        for e in succ:
            if isinstance(e, tuple):
                s, ref = e; est = dict(st); est.update({k: v for k, v in ref.items() if k != 'zero'})
            else:
                s, est = e, st
            st_e = est
            if s not in insns: raise SystemExit('edge to %x outside %s' % (s, fn))
            if s in states:
                ns = jstate(states[s], st_e)
                if ns != states[s]: states[s] = ns; work.append(s)
            else:
                states[s] = st_e; work.append(s)
    return retset, states, insns, observed

def fmt(v): return 'TOP' if v is TOP else '{' + ','.join(map(str, sorted(v))) + '}'

if __name__ == '__main__':
    d = sys.argv[1]   # directory with *.dis
    pm = os.environ.get('PM_DIS', d + '/pm_tx_data_process.dis')
    mq = os.environ.get('MQ_DIS', d + '/ppMapTxQueue.dis')
    S = {}
    S['pm_tx_data_process'], *_ = run(pm, 'pm_tx_data_process', S)
    print('pm_tx_data_process returns', fmt(S['pm_tx_data_process']))
    S['pm_on_data_tx'], *_ = run(d + '/pm_on_data_tx.dis', 'pm_on_data_tx', S)
    print('pm_on_data_tx returns', fmt(S['pm_on_data_tx']))
    S['ppMapTxQueue'], *_ = run(mq, 'ppMapTxQueue', S)
    print('ppMapTxQueue returns', fmt(S['ppMapTxQueue']))
    r, states, insns, obs = run(d + '/ppTxPkt.dis', 'ppTxPkt', S, observe={0x16c, 0x1b0})
    reached = sorted(states)
    for a in (0x16c, 0x1ae, 0x1b0, 0x1b4):
        print('ppTxPkt 0x%x reached=%s' % (a, a in states), ('a0=%s s2=%s' % (fmt(states[a].get('a0')), fmt(states[a].get('s2')))) if a in states else '')
