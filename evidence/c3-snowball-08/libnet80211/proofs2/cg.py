#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Direct-call graph over objdump -dr listings + readelf -rW data relocations of the pinned C3 archives.

    python3 -B cg.py LSTDIR anc F1 F2 ...     direct-call ancestors of F*, roots, and who takes each root's address
    python3 -B cg.py LSTDIR desc F1 F2 ...    direct-call descendants of F* (closure)
    python3 -B cg.py LSTDIR refs F            every relocation naming F (code and data)
    python3 -B cg.py LSTDIR classify F1 ...   roots of F* grouped by how they are invoked (IPC handler,
                                              ieee80211 timer, net80211_funcs slot, other address-takers)
    python3 -B cg.py LSTDIR ctx F1 ...        per F: ancestor count and every root with its classes

LSTDIR holds, per pinned archive, `objdump -dr --no-show-raw-insn` (NAME.s) and `readelf -rW` (NAME.rel), NAME
ending in the archive file name. Edges are R_RISCV_CALL/CALL_PLT/JAL relocations (tail calls included); an
address is 'taken' by HI20/LO12_I/PCREL_HI20 in code or R_RISCV_32 in a data section. Function-pointer calls
are not edges: a function whose address is taken is reported as a root with its address-takers.
"""
import collections, glob, os, re, sys

FUNC = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$')
RELOC = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\S+)\t([A-Za-z_.$][\w.$]*)([+-]0x[0-9a-f]+)?')
MEMBER = re.compile(r'^(\S+\.o):\s+file format')
SECT = re.compile(r"^Relocation section '\.rela(\S+)' at offset")
CALLR = {'R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL'}
ADDRR = {'R_RISCV_HI20', 'R_RISCV_LO12_I', 'R_RISCV_PCREL_HI20', 'R_RISCV_32'}


def load(d):
    funcs = collections.defaultdict(set)        # name -> {(archive, member)}
    calls = collections.defaultdict(set)        # caller -> {callee}
    callsites = collections.defaultdict(list)   # callee -> [(caller, off, archive)]
    taken = collections.defaultdict(set)        # fn -> {(where, kind)}
    refs = collections.defaultdict(list)
    for p in sorted(glob.glob(os.path.join(d, '*.s'))):
        arch = os.path.basename(p)[:-2].split('_')[-1]
        cur = mem = None
        for ln in open(p, errors='replace'):
            m = MEMBER.match(ln)
            if m:
                mem = m.group(1); cur = None; continue
            m = FUNC.match(ln.rstrip('\n'))
            if m:
                if not m.group(2).startswith('.L'):
                    cur = m.group(2); funcs[cur].add((arch, mem))
                continue
            m = RELOC.match(ln)
            if m and cur:
                off, typ, sym = m.group(1), m.group(2), m.group(3)
                refs[sym].append((arch, mem, cur, off, typ))
                if typ in CALLR:
                    calls[cur].add(sym); callsites[sym].append((cur, off, arch))
                elif typ in ADDRR:
                    taken[sym].add((cur, 'code'))
    for p in sorted(glob.glob(os.path.join(d, '*.rel'))):
        arch = os.path.basename(p)[:-4].split('_')[-1]
        sec = mem = None
        for ln in open(p, errors='replace'):
            if ln.startswith('File: '):
                mem = ln.split('(')[-1].rstrip(')\n'); continue
            m = SECT.match(ln)
            if m:
                sec = m.group(1); continue
            if sec is None or sec.startswith('.text') or sec.startswith('.iram') or 'iram' in sec:
                continue
            f = ln.split()
            if len(f) >= 5 and f[2] == 'R_RISCV_32':
                sym = f[4]
                taken[sym].add(('%s:%s:%s' % (arch, mem, sec), 'data'))
                refs[sym].append((arch, mem, sec, f[0], 'R_RISCV_32'))
    return funcs, calls, callsites, taken, refs


def main():
    d, mode, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    funcs, calls, callsites, taken, refs = load(d)
    if mode == 'refs':
        for n in names:
            for r in refs.get(n, []):
                print(n, *r)
        return
    if mode == 'desc':
        seen, st = set(), list(names)
        while st:
            f = st.pop()
            if f in seen:
                continue
            seen.add(f); st.extend(calls.get(f, ()))
        for f in sorted(seen):
            print(f, 'EXTERNAL' if f not in funcs else '')
        return
    seen, st = set(), list(names)
    while st:
        f = st.pop()
        if f in seen:
            continue
        seen.add(f)
        st.extend(c for c, _, _ in callsites.get(f, ()))
    print('ancestors', len(seen))
    for f in sorted(seen):
        callers = sorted({c for c, _, _ in callsites.get(f, ())})
        t = sorted(taken.get(f, ()))
        if not callers or t:
            print('ROOT' if not callers else 'ALSO-TAKEN', f, 'taken:', '; '.join('%s(%s)' % x for x in t) or '-',
                  '| callers:', ','.join(callers) or '-')


def classify(d, names):
    funcs, calls, callsites, taken, refs = load(d)
    ipc_posters = {f for f, cs in calls.items() if cs & {'ieee80211_ioctl', 'esp_wifi_ipc_internal'}}
    seen, st = set(), list(names)
    while st:
        f = st.pop()
        if f in seen:
            continue
        seen.add(f)
        st.extend(c for c, _, _ in callsites.get(f, ()))
    out = collections.defaultdict(list)
    for f in sorted(seen):
        callers = {c for c, _, _ in callsites.get(f, ())}
        t = taken.get(f, set())
        if callers and not t:
            continue
        if not t:
            out['NO-REFERRER'].append(f); continue
        kinds = set()
        for where, kind in t:
            if kind == 'code' and where in ipc_posters:
                kinds.add('IPC')
            elif kind == 'data' and 'g_timer_info' in where:
                kinds.add('IEEE-TIMER')
            elif kind == 'code' and where in ('net80211_funcs_init', 'net80211_softap_funcs_init'):
                kinds.add('NET80211-SLOT')
            else:
                kinds.add('OTHER:%s(%s)' % (where, kind))
        out[' '.join(sorted(kinds))].append(f + ('' if not callers else ' [also called]'))
    for k in sorted(out):
        print(k, len(out[k]))
        for f in out[k]:
            print('   ', f)




def ctxsummary(d, names):
    funcs, calls, callsites, taken, refs = load(d)
    ipc_posters = {f for f, cs in calls.items() if cs & {'ieee80211_ioctl', 'esp_wifi_ipc_internal'}}
    for n in names:
        seen, st = set(), [n]
        while st:
            f = st.pop()
            if f in seen:
                continue
            seen.add(f)
            st.extend(c for c, _, _ in callsites.get(f, ()))
        roots = []
        for f in sorted(seen):
            callers = {c for c, _, _ in callsites.get(f, ())}
            t = taken.get(f, set())
            if callers and not t:
                continue
            if not t:
                roots.append(f + '[noref]')
                continue
            ks = set()
            for where, kind in t:
                if kind == 'code' and where in ipc_posters:
                    ks.add('IPC')
                elif kind == 'data' and 'g_timer_info' in where:
                    ks.add('IEEETMR')
                elif kind == 'code' and where in ('net80211_funcs_init', 'net80211_softap_funcs_init'):
                    ks.add('N80SLOT')
                else:
                    ks.add('by:' + where.split(':')[-1])
            roots.append(f + '[' + ','.join(sorted(ks)) + ']')
        print(n, '|', len(seen), '|', ' '.join(roots))


if __name__ == '__main__':
    if sys.argv[2] == 'classify':
        classify(sys.argv[1], sys.argv[3:])
    elif sys.argv[2] == 'ctx':
        ctxsummary(sys.argv[1], sys.argv[3:])
    else:
        main()
