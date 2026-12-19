#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 05 (infeasible-review-05); shipped unchanged otherwise.
"""Independent reaching-definitions classifier for g_osi_funcs_p NULL tests (reviewer, review-05).
Usage: rd.py MEMBERS_DIR SITES_JSON OUT_TSV [--all]
"""
import json, os, re, subprocess, sys, collections

OBJDUMP = 'riscv32-esp-elf-objdump'
SYM = os.environ.get('RD_SYM', 'g_osi_funcs_p')
CALLER_SAVED = ['ra','t0','t1','t2','t3','t4','t5','t6','a0','a1','a2','a3','a4','a5','a6','a7']
NODEST = {'sw','sh','sb','fsw','beq','bne','blt','bge','bltu','bgeu','beqz','bnez','blez','bgez','bltz','bgtz',
          'bgt','ble','bgtu','bleu','j','jr','ret','nop','fence','fence.i','ecall','ebreak','csrw','csrs','csrc',
          'csrwi','csrsi','csrci','unimp','mret','wfi'}
CBR = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','blez','bgez','bltz','bgtz','bgt','ble','bgtu','bleu'}
INS = re.compile(r'^\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(\S+)\s*(.*)$')
REL = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)')
LAB = re.compile(r'^([0-9a-f]+) <(.+)>:$')

def disasm(member, name):
    out = subprocess.run([OBJDUMP, '-dr', '--disassemble=' + name, member], capture_output=True, text=True, check=True).stdout
    ins = collections.OrderedDict(); labels = {}; cur = None; started = False
    for line in out.splitlines():
        m = LAB.match(line)
        if m:
            labels[m.group(2)] = int(m.group(1), 16); started = True; continue
        if line.startswith('Disassembly of section'):
            if started: break
            continue
        m = INS.match(line)
        if m and started:
            a = int(m.group(1), 16)
            ops = m.group(4).split('#')[0].strip()
            size = len(m.group(2).replace(' ', '')) // 2
            ins[a] = dict(addr=a, mn=m.group(3), ops=ops, size=size, rel=[], text=line.strip())
            ins[a]['prev'] = ins[cur] if cur is not None else None
            cur = a; continue
        m = REL.match(line)
        if m and cur is not None:
            ins[cur]['rel'].append((m.group(2), m.group(3)))
    return ins, labels

def oplist(ops):
    # split top-level operands; strip "<label>" annotations
    ops = re.sub(r'\s*<[^>]*>', '', ops)
    return [o.strip() for o in ops.split(',')] if ops else []

def semantics(i, ins):
    mn = i['mn']; ops = oplist(i['ops'])
    i['call'] = False; i['dest'] = None; i['exit'] = False; i['succ_kind'] = 'fall'; i['indirect'] = False
    if mn in ('jalr',):
        if len(ops) == 1: rd = 'ra'
        else: rd = ops[0]
        if rd == 'ra': i['call'] = True
        elif rd == 'zero': i['exit'] = True
        else: i['dest'] = rd
    elif mn == 'jal':
        rd = 'ra' if len(ops) == 1 else ops[0]
        if rd == 'ra': i['call'] = True
        elif rd == 'zero': i['succ_kind'] = 'jump'; i['target'] = int(ops[-1], 16)
        else: raise Exception('jal rd %s' % i['text'])
    elif mn == 'ret':
        i['exit'] = True
    elif mn == 'jr':
        # tail call: auipc t1 + jr t1 with R_RISCV_CALL(_PLT) on the auipc
        p = i.get('prev')
        if ops[0] == 't1' and p and p['mn'] == 'auipc' and any(r[0].startswith('R_RISCV_CALL') for r in p['rel']):
            i['exit'] = True; i['tail'] = True
        else:
            i['indirect'] = True
    elif mn == 'j':
        i['succ_kind'] = 'jump'; i['target'] = int(ops[0], 16)
    elif mn in CBR:
        i['succ_kind'] = 'cbr'; i['target'] = int(ops[-1], 16)
    elif mn in NODEST or mn.startswith('fs') :
        pass
    else:
        if ops and re.fullmatch(r'[a-z][a-z0-9]*', ops[0]): i['dest'] = ops[0]
    i['opsl'] = ops


_JT = {}
def jumptable_labels(member):
    """Map text-section name -> set of .L label addresses referenced by R_RISCV_32 in any section."""
    if member in _JT: return _JT[member]
    syms = {}
    out = subprocess.run(['riscv32-esp-elf-readelf', '-sW', member], capture_output=True, text=True).stdout
    shn = {}
    hdr = subprocess.run(['riscv32-esp-elf-readelf', '-SW', member], capture_output=True, text=True).stdout
    for l in hdr.splitlines():
        m = re.match(r'\s*\[\s*(\d+)\]\s+(\S+)', l)
        if m: shn[m.group(1)] = m.group(2)
    for l in out.splitlines():
        p = l.split()
        if len(p) >= 8 and p[0].endswith(':') and p[7].startswith('.L'):
            syms[p[7]] = (shn.get(p[6]), int(p[1], 16))
    res = collections.defaultdict(set)
    rel = subprocess.run(['riscv32-esp-elf-readelf', '-rW', member], capture_output=True, text=True).stdout
    for l in rel.splitlines():
        p = l.split()
        if len(p) >= 5 and p[2] == 'R_RISCV_32':
            s = p[4]
            if s in syms and syms[s][0]:
                res[syms[s][0]].add(syms[s][1])
            elif s.startswith('.text'):
                res['UNRESOLVED-SECTION-REF'].add(s)
    _JT[member] = res
    return res

def analyse(member, name):
    ins, labels = disasm(member, name)
    addrs = list(ins)
    for k, a in enumerate(addrs):
        semantics(ins[a], ins)
    end = addrs[-1] + ins[addrs[-1]]['size']
    jt = jumptable_labels(member).get('.text.' + name, set())
    has_indirect = any(ins[a]['indirect'] for a in addrs)
    succ = {}
    for k, a in enumerate(addrs):
        i = ins[a]; nxt = addrs[k+1] if k+1 < len(addrs) else None
        if i['exit']: s = []
        elif i['indirect']: s = sorted(jt)   # jump table targets (sound superset); indirect tail call otherwise
        elif i['succ_kind'] == 'jump': s = [i['target']]
        elif i['succ_kind'] == 'cbr': s = [i['target']] + ([nxt] if nxt is not None else [])
        else: s = [nxt] if nxt is not None else []
        for t in s:
            if t not in ins: raise Exception('%s: bad succ %x from %x' % (name, t, a))
        succ[a] = s
    for a in addrs:
        i = ins[a]
        for (rt, rs) in i['rel']:
            if rt in ('R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP') and rs in labels:
                if 'target' in i and labels[rs] != i['target']:
                    raise Exception('%s: reloc target mismatch at %x' % (name, a))
    preds = collections.defaultdict(list)
    for a in addrs:
        for t in succ[a]: preds[t].append(a)
    def gen(i):
        if i['call']: return {r: ('CALL', i['addr']) for r in CALL_SAVED_ALL}
        if i['dest'] and i['dest'] != 'zero': return {i['dest']: ('DEF', i['addr'])}
        return {}
    G = {a: gen(ins[a]) for a in addrs}
    ENTRY = {r: frozenset([('ENTRY', 0)]) for r in ALLREGS}
    OUT = {}; IN = {}
    work = collections.deque(addrs); inq = set(addrs)
    while work:
        a = work.popleft(); inq.discard(a)
        st = {}
        srcs = [OUT[p] for p in preds[a] if p in OUT]
        if a == addrs[0]: srcs.append(ENTRY)
        for s in srcs:
            for r, d in s.items():
                if r in st: st[r] = st[r] | d
                else: st[r] = d
        IN[a] = st
        o = dict(st); o.update({r: frozenset([d]) for r, d in G[a].items()})
        if OUT.get(a) != o:
            OUT[a] = o
            for t in succ[a]:
                if t not in inq: work.append(t); inq.add(t)
    reach = set(IN)
    return ins, IN, end, (has_indirect, len(jt)), labels

ALLREGS = ['ra','sp','gp','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3','a4','a5','a6','a7',
           's2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t3','t4','t5','t6']
CALL_SAVED_ALL = CALLER_SAVED + (['s0','s1','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11'] if os.environ.get('RD_NO_PSABI') else [])

def classify_val(ins, IN, a, reg, depth=0):
    """Return set of value classes for reg at instruction a (before it executes)."""
    if reg == 'zero': return {'ZERO'}
    out = set()
    for d in IN[a].get(reg, frozenset([('ENTRY', 0)])):
        kind, da = d
        if kind == 'ENTRY': out.add('ENTRY'); continue
        if kind == 'CALL': out.add('CALL@%x' % da); continue
        out |= classify_def(ins, IN, da, depth)
    return out

def classify_def(ins, IN, da, depth):
    i = ins[da]; ops = i['opsl']
    if depth > 40: return {'DEEP'}
    if i['mn'] == 'mv':
        return classify_val(ins, IN, da, ops[1], depth+1)
    if i['mn'] == 'lw':
        m = re.fullmatch(r'(-?\d+)\((\w+)\)', ops[1])
        off, base = int(m.group(1)), m.group(2)
        lo = [r for r in i['rel'] if r[0] == 'R_RISCV_LO12_I']
        if off == 0 and lo == [('R_RISCV_LO12_I', SYM)]:
            bcls = classify_val(ins, IN, da, base, depth+1)
            return {'A'} if bcls == {'HI'} else {'A?base=' + '|'.join(sorted(bcls))}
        if lo:
            return {'LW@%x:%s' % (da, lo[0][1])}
        if off == 332:
            bcls = classify_val(ins, IN, da, base, depth+1)
            return {'B'} if bcls == {'A'} else {'B?base=' + '|'.join(sorted(bcls))}
        return {'LW@%x:%d' % (da, off)}
    if i['mn'] == 'lui':
        hi = [r for r in i['rel'] if r[0] == 'R_RISCV_HI20']
        if hi == [('R_RISCV_HI20', SYM)]: return {'HI'}
        return {'LUI@%x:%s' % (da, hi[0][1] if hi else 'const')}
    return {'%s@%x' % (i['mn'], da)}

def site_reg(i):
    mn, ops = i['mn'], i['opsl']
    if mn in ('beqz', 'bnez'): return ops[0], ('taken' if mn == 'beqz' else 'fallthrough')
    if mn in ('beq', 'bne') and 'zero' in ops[:2]:
        r = ops[0] if ops[1] == 'zero' else ops[1]
        return r, ('taken' if mn == 'beq' else 'fallthrough')
    return None, None

def main():
    mdir, sites_json, out_tsv = sys.argv[1:4]
    funcs = {}
    for f in sorted(os.listdir(mdir)):
        if not f.endswith('.o'): continue
        nm = subprocess.run(['riscv32-esp-elf-nm', os.path.join(mdir, f)], capture_output=True, text=True).stdout
        for l in nm.splitlines():
            p = l.split()
            if len(p) == 3 and p[1] in 'tT':
                assert p[2] not in funcs, p[2]
                funcs[p[2]] = os.path.join(mdir, f)
    sites = json.load(open(sites_json))
    by = collections.defaultdict(list)
    for s in sites: by[s['body']].append(s)
    rows = []
    cache = {}
    bodies = sorted(by) if '--all' not in sys.argv else sorted(funcs)
    for b in bodies:
        ins, IN, end, ind, labels = analyse(funcs[b], b)
        # whole-body check: last instruction end equals section size
        hdr = subprocess.run([OBJDUMP, '-h', '-j', '.text.' + b, funcs[b]], capture_output=True, text=True).stdout
        m = re.search(r'\.text\.' + re.escape(b) + r'\s+([0-9a-f]+)', hdr)
        secsize = int(m.group(1), 16) if m else None
        targets = by.get(b, [])
        if '--all' in sys.argv:
            targets = [dict(body=b, site=hex(a), test='') for a, i in ins.items() if site_reg(i)[0]]
        for s in targets:
            a = int(s['site'], 16)
            i = ins.get(a)
            if i is None: rows.append((b, s['site'], 'NOINS', '', '', '', '')); continue
            reg, nullarm = site_reg(i)
            if reg is None: rows.append((b, s['site'], 'NOTZEROTEST', i['text'], '', '', '')); continue
            cls = classify_val(ins, IN, a, reg)
            c = 'A' if cls == {'A'} else 'B' if cls == {'B'} else 'OTHER'
            # check test string matches
            tmatch = (s['test'] == '' or s['test'].split(':', 1)[1].strip().startswith(i['mn'] + ' ' + i['ops'].split('#')[0].strip()[:0]) and i['mn'] in s['test'])
            rows.append((b, s['site'], c, '|'.join(sorted(cls)), reg, nullarm,
                         'secsize=%s end=%s ind=%s' % (hex(secsize) if secsize is not None else None, hex(end), ind),
                         i['mn'] + ' ' + i['ops'].split('#')[0].strip()))
    with open(out_tsv, 'w') as f:
        f.write('body\tsite\tclass\tdefs\treg\tnull_arm\tbodycheck\tinsn\n')
        for r in rows: f.write('\t'.join(map(str, r)) + '\n')
    print(collections.Counter(r[2] for r in rows))

if __name__ == "__main__":
    main()
