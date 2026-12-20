#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reviewer-40 independent value-flow tracer (abstract interpretation, not def-use chains).

Usage:
  osiflow.py sites ARCHIVE_OR_DIS SITES_JSON OUT_TSV
  osiflow.py writers DIS [DIS ...]          # scan every store in every section

Input is `riscv32-esp-elf-objdump -dr --no-show-raw-insn` output of an archive or member
(a .dis file), or an archive/object path (then objdump is run).

Abstract values per register: a set of tokens
  'U'            unknown
  ('HI', sym)    result of lui with R_RISCV_HI20 sym
  ('P', sym, k)  address of sym + k (lui HI + addi LO12_I, or anchor), only for sym == SYM
  ('A', k)       (value of g_osi_funcs_p) + k        -- class A when k == 0
  'B'            word loaded from A + 332            -- class B
Calls clobber caller-saved registers (psABI); callee-saved survive.  Every non-.L symbol in a
section is an entry with all registers 'U'.  Indirect jumps (non tail-call jr) branch to every
label of the section (sound superset).
"""
import collections, json, os, re, subprocess, sys

SYM = os.environ.get('OSI_SYM', 'g_osi_funcs_p')
SLOT = int(os.environ.get('OSI_SLOT', '332'))
CALLER = ['ra', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
ALL = ['ra', 'sp', 'gp', 'tp', 't0', 't1', 't2', 's0', 's1', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7',
       's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11', 't3', 't4', 't5', 't6']
CBR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble',
       'bgtu', 'bleu'}
NODEST = CBR | {'sw', 'sh', 'sb', 'j', 'jr', 'ret', 'nop', 'fence', 'fence.i', 'ecall', 'ebreak', 'unimp', 'mret',
                'wfi', 'csrw', 'csrs', 'csrc', 'csrwi', 'csrsi', 'csrci'}
U = frozenset(['U'])

INS = re.compile(r'^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$')
REL = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)')
LAB = re.compile(r'^([0-9a-f]+) <(.+)>:$')
SEC = re.compile(r'^Disassembly of section (\S+):$')
MEM = re.compile(r'^(\S+):\s+file format')


def load_dis(path):
    if path.endswith('.dis'):
        return open(path).read()
    return subprocess.run(['riscv32-esp-elf-objdump', '-dr', '--no-show-raw-insn', path],
                          capture_output=True, text=True, check=True).stdout


ALIAS = {}  # (member, local symbol) -> delta such that local + delta == SYM


def load_alias(path):
    """Anchor/section-symbol aliases of SYM in the member that defines it (readelf -sW)."""
    ALIAS.clear()
    out = subprocess.run(['riscv32-esp-elf-readelf', '-sW', path], capture_output=True, text=True).stdout
    mem = os.path.basename(path); syms = collections.defaultdict(list)
    for line in out.splitlines():
        m = re.match(r'^File: .*\((.+)\)$', line)
        if m:
            mem = m.group(1); continue
        m = re.match(r'\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+(\w+)\s+(\w+)\s+\w+\s+(\w+)\s*(\S*)', line)
        if m:
            syms[mem].append((int(m.group(1), 16), m.group(3), m.group(4), m.group(5), m.group(6)))
    secnames = {}
    out = subprocess.run(['riscv32-esp-elf-readelf', '-SW', path], capture_output=True, text=True).stdout
    mem = os.path.basename(path)
    for line in out.splitlines():
        m = re.match(r'^File: .*\((.+)\)$', line)
        if m:
            mem = m.group(1); continue
        m = re.match(r'\s*\[\s*(\d+)\]\s+(\S+)', line)
        if m:
            secnames[(mem, m.group(1))] = m.group(2)
    for mem, lst in syms.items():
        for (v, typ, bind, ndx, name) in lst:
            if name == SYM and ndx not in ('UND', 'ABS', 'COM'):
                for (v2, t2, b2, n2, name2) in lst:
                    if n2 == ndx and b2 == 'LOCAL':
                        nm2 = name2 or secnames.get((mem, ndx), '')
                        if nm2 and nm2 != SYM:
                            ALIAS[(mem, nm2)] = v - v2
    if ALIAS:
        print('aliases of %s: %s' % (SYM, sorted(ALIAS.items())), file=sys.stderr)


def norm(member, s):
    m = re.fullmatch(r'(.+?)([+-]0x[0-9a-f]+)?', s)
    name, add = m.group(1), int(m.group(2), 16) if m.group(2) else 0
    if name == SYM or (member, name) in ALIAS:
        d = add - ALIAS.get((member, name), 0)
        return SYM if d == 0 else '%s%+d' % (SYM, d)
    return s


def parse(text):
    """yield (member, section, ins OrderedDict, labels{name:addr})"""
    member = None; sec = None; ins = None; labels = None; last = None
    def flush():
        if sec is not None and ins:
            return (member, sec, ins, labels)
    out = []
    for line in text.splitlines():
        m = MEM.match(line)
        if m:
            r = flush()
            if r: out.append(r)
            member = m.group(1); sec = None; ins = None; continue
        m = SEC.match(line)
        if m:
            r = flush()
            if r: out.append(r)
            sec = m.group(1); ins = collections.OrderedDict(); labels = {}; last = None; continue
        if sec is None:
            continue
        m = LAB.match(line)
        if m:
            labels[m.group(2)] = int(m.group(1), 16); continue
        m = REL.match(line)
        if m and last is not None:
            ins[last]['rel'].append((m.group(2), norm(member, m.group(3)))); continue
        m = INS.match(line)
        if m:
            a = int(m.group(1), 16)
            ops = re.sub(r'\s*<[^>]*>', '', m.group(3).split('#')[0]).strip()
            ins[a] = dict(addr=a, mn=m.group(2), ops=[o.strip() for o in ops.split(',')] if ops else [],
                          rel=[], text=(m.group(2) + ' ' + ops).strip())
            last = a
    r = flush()
    if r: out.append(r)
    return out


def memop(op):
    m = re.fullmatch(r'(-?\d+)\((\w+)\)', op)
    return int(m.group(1)), m.group(2)


JT = {}  # (member, label) referenced by R_RISCV_32 (jump tables), filled by load_jt


def load_jt(path):
    """R_RISCV_32 relocations against .L labels, per member, from objdump -r of the archive/object."""
    src = path[:-4] if path.endswith('.dis') else path
    if not os.path.exists(src):
        src = os.environ.get('OSI_ARCHIVE', src)
    out = subprocess.run(['riscv32-esp-elf-objdump', '-r', src], capture_output=True, text=True, check=True).stdout
    mem = None
    for line in out.splitlines():
        m = MEM.match(line)
        if m:
            mem = m.group(1); continue
        p = line.split()
        if len(p) == 3 and p[1] == 'R_RISCV_32' and p[2].startswith('.L'):
            JT.setdefault(mem, set()).add(p[2].split('+')[0])


def analyse(ins, labels, member=None):
    addrs = list(ins)
    nxt = {a: (addrs[k + 1] if k + 1 < len(addrs) else None) for k, a in enumerate(addrs)}
    jt = JT.get(member, set())
    labset = sorted(set(v for n, v in labels.items() if v in ins and n in jt))
    entries = sorted(set(v for n, v in labels.items() if not n.startswith('.L') and v in ins) | {addrs[0]})
    succ = {}; kind = {}
    for k, a in enumerate(addrs):
        i = ins[a]; mn, ops = i['mn'], i['ops']
        prev = ins[addrs[k - 1]] if k else None
        if mn == 'ret':
            s = []; kind[a] = 'exit'
        elif mn == 'jr':
            if prev and prev['mn'] == 'auipc' and any(r[0].startswith('R_RISCV_CALL') for r in prev['rel']):
                s = []; kind[a] = 'tail'
            else:
                s = labset; kind[a] = 'indirect'
        elif mn == 'jalr' and len(ops) >= 1 and ops[0] == 'zero':
            s = labset; kind[a] = 'indirect'
        elif mn == 'j':
            s = [int(ops[0], 16)]; kind[a] = 'jump'
        elif mn == 'jal' and (len(ops) == 2 and ops[0] == 'zero'):
            s = [int(ops[-1], 16)]; kind[a] = 'jump'
        elif mn in CBR:
            s = [int(ops[-1], 16)] + ([nxt[a]] if nxt[a] is not None else []); kind[a] = 'cbr'
        else:
            s = [nxt[a]] if nxt[a] is not None else []; kind[a] = 'fall'
        succ[a] = [t for t in s if t in ins]
        if len(succ[a]) != len(s):
            raise Exception('bad successor at %x: %s' % (a, i['text']))
    preds = collections.defaultdict(list)
    for a in addrs:
        for t in succ[a]:
            preds[t].append(a)
    ENTRY = {r: U for r in ALL}; ENTRY['zero'] = frozenset([('C', 0)])
    IN = {}; OUT = {}
    work = collections.deque(addrs); inq = set(addrs)
    while work:
        a = work.popleft(); inq.discard(a)
        st = {}
        srcs = [OUT[p] for p in preds[a] if p in OUT]
        if a in entries:
            srcs.append(ENTRY)
        if not srcs:
            continue
        for s in srcs:
            for r, v in s.items():
                st[r] = st.get(r, frozenset()) | v
        IN[a] = st
        o = transfer(ins[a], st)
        if OUT.get(a) != o:
            OUT[a] = o
            for t in succ[a]:
                if t not in inq:
                    work.append(t); inq.add(t)
    return IN, succ, kind


def val(st, r):
    if r == 'zero':
        return frozenset([('C', 0)])
    return st.get(r, U)


def lo12(i, typ):
    return [s for (t, s) in i['rel'] if t == typ]


def transfer(i, st):
    mn, ops = i['mn'], i['ops']
    o = dict(st)
    if mn in ('jal', 'jalr', 'call') and not (mn == 'jalr' and ops and ops[0] == 'zero'):
        rd = 'ra' if len(ops) <= 1 else ops[0]
        if rd == 'ra' or mn == 'call':
            for r in CALLER:
                o[r] = U
            return o
        o[rd] = U
        return o
    if mn in NODEST or not ops or not re.fullmatch(r'[a-z][a-z0-9]*', ops[0]):
        return o
    rd = ops[0]
    if rd == 'zero':
        return o
    o[rd] = compute(i, st)
    return o


def compute(i, st):
    mn, ops = i['mn'], i['ops']
    if mn == 'lui':
        hi = lo12(i, 'R_RISCV_HI20')
        if hi:
            h = hi[0]
            return frozenset([('HI', SYM if h.startswith(SYM) else h)])
        return frozenset([('C', int(ops[1], 16) << 12)])
    if mn == 'li':
        return frozenset([('C', int(ops[1], 0))])
    if mn == 'mv':
        lo = lo12(i, 'R_RISCV_LO12_I')
        if lo:  # mv rd,rs printed for addi rd,rs,%lo(sym)
            return addr_of(val(st, ops[1]), lo[0])
        return val(st, ops[1])
    if mn == 'addi':
        lo = lo12(i, 'R_RISCV_LO12_I')
        if lo:
            return addr_of(val(st, ops[1]), lo[0])
        imm = int(ops[2], 0); res = set()
        for t in val(st, ops[1]):
            if isinstance(t, tuple) and t[0] == 'A':
                res.add(('A', t[1] + imm))
            elif isinstance(t, tuple) and t[0] == 'P':
                res.add(('P', t[1], t[2] + imm))
            elif t == 'B' and imm == 0:
                res.add('B')
            else:
                res.add('U')
        return frozenset(res)
    if mn == 'lw':
        off, base = memop(ops[1]); bv = val(st, base); res = set()
        lo = lo12(i, 'R_RISCV_LO12_I')
        for t in bv:
            if lo:
                # with a LO12 relocation the encoded immediate is replaced by the linker: ignore it
                if symoff(lo[0]) == 0 and isinstance(t, tuple) and t[0] == 'HI' and t[1] == SYM:
                    res.add(('A', 0))
                else:
                    res.add('U')
            elif isinstance(t, tuple) and t[0] == 'P' and t[1] == SYM and t[2] + off == 0:
                res.add(('A', 0))
            elif isinstance(t, tuple) and t[0] == 'A' and t[1] + off == SLOT:
                res.add('B')
            else:
                res.add('U')
        return frozenset(res)
    return U


def addr_of(bv, sym):
    res = set()
    k = 0 if sym == SYM else (int(sym[len(SYM):]) if sym.startswith(SYM) and sym[len(SYM)] in '+-' else None)
    for t in bv:
        if isinstance(t, tuple) and t[0] == 'HI' and t[1] == SYM and k is not None:
            res.add(('P', SYM, k))
        else:
            res.add('U')
    return frozenset(res)


def symoff(x):
    if x == SYM:
        return 0
    if x.startswith(SYM) and len(x) > len(SYM) and x[len(SYM)] in '+-':
        return int(x[len(SYM):])
    return None


def null_test(i):
    mn, ops = i['mn'], i['ops']
    if mn in ('beqz', 'bnez'):
        return ops[0], mn
    if mn in ('beq', 'bne') and 'zero' in ops[:2]:
        return (ops[0] if ops[1] == 'zero' else ops[1]), ('beqz' if mn == 'beq' else 'bnez')
    return None, None


def cls(v):
    if v == frozenset([('A', 0)]):
        return 'A'
    if v == frozenset(['B']):
        return 'B'
    return 'OTHER'


def fmt(v):
    return '|'.join(sorted(t if isinstance(t, str) else ':'.join(map(str, t)) for t in v))


def cmd_sites(src, sites_json, out):
    load_jt(src); load_alias(src)
    secs = parse(load_dis(src))
    by = {}
    for (mem, sec, ins, labels) in secs:
        for n, a in labels.items():
            if not n.startswith('.L') and a == 0 and sec.endswith('.' + n):
                by[n] = (mem, sec, ins, labels)
    sites = json.load(open(sites_json))
    rows = []; cache = {}
    for s in sites:
        mem, sec, ins, labels = by[s['body']]
        if sec not in cache:
            cache[sec] = analyse(ins, labels, mem)
        IN, succ, kind = cache[sec]
        a = int(s['site'], 16); i = ins.get(a)
        if i is None:
            rows.append((s['body'], s['site'], 'NOINS', '', '', '', mem)); continue
        reg, mn = null_test(i)
        if reg is None:
            rows.append((s['body'], s['site'], 'NOTNULLTEST', '', '', i['text'], mem)); continue
        if a not in IN:
            rows.append((s['body'], s['site'], 'UNREACHED', '', reg, i['text'], mem)); continue
        v = val(IN[a], reg)
        rows.append((s['body'], s['site'], cls(v), fmt(v), reg, i['text'], mem))
    with open(out, 'w') as f:
        f.write('body\tsite\tclass\tvalues\treg\tinsn\tmember\n')
        for r in rows:
            f.write('\t'.join(map(str, r)) + '\n')
    print(collections.Counter(r[2] for r in rows))


def cmd_writers(paths):
    """Every store whose address may be g_osi_funcs_p or A+SLOT, every store of an A/P value, and every
    store with literal offset SLOT whatever the base (for hand review)."""
    for p in paths:
        JT.clear(); load_jt(p); load_alias(p)
        for (mem, sec, ins, labels) in parse(load_dis(p)):
            try:
                IN, succ, kind = analyse(ins, labels, mem)
            except Exception as e:
                print('ERROR', p, mem, sec, e); continue
            for a, i in ins.items():
                if i['mn'] not in ('sw', 'sh', 'sb'):
                    continue
                off, base = memop(i['ops'][1]); st = IN.get(a)
                tags = []
                if st is None:
                    tags.append('UNREACHED')
                    st = {}
                bv = val(st, base); sv = val(st, i['ops'][0])
                los = lo12(i, 'R_RISCV_LO12_S')
                if any(symoff(x) is not None and 0 <= symoff(x) < 4 for x in los):
                    tags.append('STORE-SYM-BYNAME')
                for t in bv:
                    if isinstance(t, tuple) and t[0] == 'P' and t[1] == SYM and 0 <= t[2] + off < 4:
                        tags.append('STORE-SYM-VIA-ADDR')
                    if isinstance(t, tuple) and t[0] == 'A' and SLOT - 3 <= t[1] + off < SLOT + 4:
                        tags.append('STORE-SLOT(A%+d%+d)' % (t[1], off))
                for t in sv:
                    if isinstance(t, tuple) and t[0] in ('A', 'P'):
                        tags.append('ESCAPE-%s' % ':'.join(map(str, t)))
                if SLOT - 3 <= off < SLOT + 4 and not any(x.startswith('STORE-SLOT') for x in tags):
                    tags.append('LITERAL-OFF-%d base=%s' % (off, fmt(bv)))
                if tags:
                    print('%s\t%s\t%s\t%x\t%s\t%s' % (os.path.basename(p), mem, sec, a, i['text'], ';'.join(tags)))
            # address values escaping into calls are not stores; list A/P in a0..a7 at calls
            for a, i in ins.items():
                if i['mn'] in ('jal', 'jalr', 'call') and a in IN:
                    for r in ('a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7'):
                        for t in val(IN[a], r):
                            if isinstance(t, tuple) and t[0] in ('P', 'A'):
                                print('%s\t%s\t%s\t%x\t%s\tARG-%s=%s' % (os.path.basename(p), mem, sec, a, i['text'], r, ':'.join(map(str, t))))


if __name__ == '__main__':
    if sys.argv[1] == 'sites':
        cmd_sites(*sys.argv[2:5])
    elif sys.argv[1] == 'writers':
        cmd_writers(sys.argv[2:])
