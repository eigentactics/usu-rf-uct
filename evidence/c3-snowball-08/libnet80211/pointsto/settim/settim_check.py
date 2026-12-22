#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Mechanical census checks for LEMMA-settim-aid.md (pt-getie; widened after review 89). Recomputed from the pinned
libnet80211.a with objdump and compared with the reviewed site lists in settim_sites.json. Exit 1 on any difference.

    python3 -B settim_check.py [--controls] [--list] [--write-expected] [path/to/libnet80211.a]
        (default archive: $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a)

C1  AID-halfword writers: every store (sb/sh/sw) whose bytes may overlap offsets 38..39 of a non-sp base register,
    directly (`sw x,36(b)`, `sh x,38(b)`, `sb x,39(b)`, ...) or through an addi-derived base: the reaching `addi`'s
    constant when it reaches with no join point or call in between, otherwise every addi constant that defines the
    base register in the function, and 0. The set is pinned.
C2  ieee80211_set_tim is called (R_RISCV_CALL) from exactly 6 sites in 6 functions (count and a hash of the sorted
    caller names, so no name is printed); no other relocation names it.
C3  node-flag writers that may set bit 4: every non-sp store (sb/sh/sw) to offset 12 (directly or through an addi
    base as in C1). A value is bit-4-free only through a single reaching definition (no join point and no call between
    it and the store) that is a bit-4-free constant, a mask without bit 4, ori/or with bit-4-free constants over such a
    value, or a reload of the flag word through the same base register (review 92: join- and call-aware). Every other
    site may set bit 4; the set is pinned. ieee80211_node_pwrsave's two stores must be in it.
C4  wifi_softap_max_support_num's clamp shape: its result is at most 15.

--controls appends each mutation object in ctl/ (review 89's m_caught/m_addr, review 92's single patterns s1-s5 and
o1/o2/o3/o5) to its own copy of the archive; each must be detected.
--list prints the current C1 and C3 site lists (untracked output, for a reviewer).
--write-expected rewrites settim_sites.json (counts and set hashes) from the archive (review the --list output first).
"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
EXP_CALLERS_N, EXP_CALLERS_SHA = 6, 'e02cdfae71139340'
STORES = {'sb': 1, 'sh': 2, 'sw': 4}


def tool(name):
    for d in sorted(glob.glob(os.path.expanduser('~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin'))):
        p = os.path.join(d, 'riscv32-esp-elf-' + name)
        if os.path.exists(p): return p
    return 'riscv32-esp-elf-' + name


def parse(txt, o):
    """per function: [(address, mnemonic, operands)], plus set_tim relocations"""
    funcs, refs, fn = {}, [], None
    for l in txt.split('\n'):
        m = re.match(r'^([0-9a-f]+) <([^>]+)>:$', l)
        if m and not m[2].startswith('.L'): fn = m[2]; funcs[fn] = (int(m[1], 16), []); continue
        m = re.match(r'^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)', l)
        if m:
            if m[3] == 'ieee80211_set_tim': refs.append((m[2], o, fn))
            continue
        m = re.match(r'^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$', l)
        if m and fn is not None:
            funcs[fn][1].append((int(m[1], 16), m[2], [x.strip() for x in m[3].split('#')[0].split(',')]))
    return funcs, refs


def is_call(mn, ops): return mn == 'jal' and not (ops and ops[0] == 'zero') or mn == 'jalr' and not (ops and ops[0] in ('zero', ''))


def targets(ins):
    """branch and jump targets inside the function (join points)"""
    t = set()
    for a, mn, ops in ins:
        if (mn.startswith('b') or mn in ('j', 'c.j')) and ops:
            m = re.match(r'([0-9a-f]+)\b', ops[-1])
            if m: t.add(int(m[1], 16))
    return t


def writes(mn, ops, r): return bool(ops) and ops[0] == r and mn not in STORES and not mn.startswith('b') and mn not in ('j', 'jr', 'ret')


def clean_between(ins, i, j, tg):
    """no join point and no call strictly after instruction i up to and including instruction j"""
    return not any(ins[k][0] in tg or is_call(ins[k][1], ins[k][2]) for k in range(i + 1, j + 1))


def lastdef(ins, j, r):
    for i in range(j - 1, -1, -1):
        if writes(ins[i][1], ins[i][2], r) or (is_call(ins[i][1], ins[i][2]) and r.startswith(('a', 't'))): return i
    return None


def constval(ins, j, r, tg, depth=0):
    i = lastdef(ins, j, r)
    if i is None or not clean_between(ins, i, j, tg) or depth > 3: return None
    a, mn, ops = ins[i]
    if mn == 'li' and len(ops) == 2: return int(ops[1], 0)
    if mn == 'lui' and len(ops) == 2 and re.fullmatch(r'0x[0-9a-f]+|\d+', ops[1]): return int(ops[1], 0) << 12
    if mn == 'addi' and len(ops) == 3 and re.fullmatch(r'-?\d+', ops[2]):
        b = constval(ins, i, ops[1], tg, depth + 1)
        return None if b is None else b + int(ops[2])
    return None


def maybit4(ins, j, r, base, tg, depth=0):
    """may r have bit 4 (0x10) set at instruction j? Only a single reaching definition (no join point, no call in
    between) that is a bit-4-free constant, a mask without bit 4, ori/or with bit-4-free constants over such a value,
    or a reload of the flag word from the same base register counts as bit-4-free"""
    i = lastdef(ins, j, r)
    if i is None or not clean_between(ins, i, j, tg) or depth > 4: return True
    a, mn, ops = ins[i]
    if is_call(mn, ops): return True
    if mn == 'li' and len(ops) == 2: return bool(int(ops[1], 0) & 16)
    if mn == 'andi' and len(ops) == 3: return bool(int(ops[2], 0) & 16) and maybit4(ins, i, ops[1], base, tg, depth + 1)
    if mn == 'ori' and len(ops) == 3: return bool(int(ops[2], 0) & 16) or maybit4(ins, i, ops[1], base, tg, depth + 1)
    if mn == 'or' and len(ops) == 3:
        for x, y in ((ops[1], ops[2]), (ops[2], ops[1])):
            k = constval(ins, i, y, tg)
            if k is not None and not (k & 16): return maybit4(ins, i, x, base, tg, depth + 1)
        return True
    if mn in ('lw', 'lh', 'lhu', 'lb', 'lbu') and len(ops) == 2:
        mm = re.fullmatch(r'12\((\w+)\)', ops[1])
        # a reload of the flag word through the same base register, not redefined before the store
        if mm and mm[1] == base and not any(writes(ins[k][1], ins[k][2], base) for k in range(i + 1, j)): return False
    return True


def census(ar):
    d = tempfile.mkdtemp()
    subprocess.check_call(['ar', 'x', os.path.abspath(ar)], cwd=d)
    c1, c3, callers, refs, maxsup = set(), set(), [], [], []
    for o in sorted(os.listdir(d)):
        txt = subprocess.run([tool('objdump'), '-dr', '--no-show-raw-insn', os.path.join(d, o)], capture_output=True, text=True).stdout
        funcs, rl = parse(txt, o)
        for t, o_, fn in rl: (callers if t == 'R_RISCV_CALL' else refs).append((o_, fn))
        for fn, (fstart, ins) in funcs.items():
            tg = targets(ins)
            addis = {}
            for a, mn, ops in ins:
                if mn == 'addi' and len(ops) == 3 and re.fullmatch(r'-?\d+', ops[2]) and ops[1] != 'sp': addis.setdefault(ops[0], set()).add(int(ops[2]))
            for j, (a, mn, ops) in enumerate(ins):
                if fn == 'wifi_softap_max_support_num': maxsup.append((mn, ops))
                if mn not in STORES or len(ops) != 2: continue
                mm = re.fullmatch(r'(-?\d+)\((\w+)\)', ops[1])
                if not mm or mm[2] == 'sp': continue
                disp, b = int(mm[1]), mm[2]
                # possible offsets from the base: the reaching addi's constant when it reaches cleanly; otherwise every
                # addi constant that defines b in the function, and 0 (b itself may be the base)
                i = lastdef(ins, j, b)
                if i is not None and ins[i][1] == 'addi' and len(ins[i][2]) == 3 and re.fullmatch(r'-?\d+', ins[i][2][2]) \
                        and ins[i][2][1] != 'sp' and clean_between(ins, i, j, tg):
                    offs = {int(ins[i][2][2])}
                elif i is not None and clean_between(ins, i, j, tg):
                    offs = {0}
                else:
                    offs = {0} | addis.get(b, set())
                key = '%s:%s+0x%x' % (o, fn, a - fstart)
                w = STORES[mn]
                if any(k + disp < 40 and k + disp + w > 38 for k in offs): c1.add(key)
                if any(k + disp <= 12 < k + disp + w for k in offs) and ops[0] != 'zero' and maybit4(ins, j, ops[0], b, tg): c3.add(key)
    shutil.rmtree(d)
    return c1, c3, callers, refs, maxsup


def sethash(keys):
    # the site lists are compared by count and hash only, so this tracked file names no site (sites of held bodies
    # are among them); --list prints the current lists for a reviewer
    return hashlib.sha256('\n'.join(sorted(keys)).encode()).hexdigest()[:16]


def compare(cen, exp, quiet=False):
    c1, c3, callers, refs, maxsup = cen
    fail = [0]
    def rep(ok, msg):
        if not quiet: print(('ok   ' if ok else 'FAIL ') + msg)
        fail[0] |= not ok
    h1, h3 = sethash(c1), sethash(c3)
    rep((len(c1), h1) == (exp['c1_n'], exp['c1_sha']), 'C1 writers overlapping +38..39: %d sites, set hash %s (expected %d, %s)' % (len(c1), h1, exp['c1_n'], exp['c1_sha']))
    names = sorted({c[1] for c in callers}); h = hashlib.sha256('\n'.join(names).encode()).hexdigest()[:16]
    rep(len(callers) == EXP_CALLERS_N and len(names) == EXP_CALLERS_N and h == EXP_CALLERS_SHA,
        'C2 set_tim call sites: %d in %d functions, caller-set hash %s (expected %s)' % (len(callers), len(names), h, EXP_CALLERS_SHA))
    rep(not refs, 'C2 no other reference to ieee80211_set_tim (%d)' % len(refs))
    rep((len(c3), h3) == (exp['c3_n'], exp['c3_sha']), 'C3 stores at +12 that may set bit 4: %d sites, set hash %s (expected %d, %s)' % (len(c3), h3, exp['c3_n'], exp['c3_sha']))
    rep(sum(1 for k in c3 if ':ieee80211_node_pwrsave+' in k) == 2, 'C3 ieee80211_node_pwrsave\'s two bit-4 stores are in the set')
    lis = [int(op[1]) for mn, op in maxsup if mn == 'li' and op[0] == 'a0']
    pairs = [(mn, op) for mn, op in maxsup]
    shape = ('li', ['a0', '17']) in pairs and ('li', ['a5', '14']) in pairs and ('li', ['a0', '15']) in pairs \
        and any(mn == 'bge' and op[:2] == ['a5', 'a0'] for mn, op in maxsup)
    rep(bool(maxsup) and all(k <= 17 for k in lis) and sum(1 for mn, op in maxsup if mn == 'sub' and op[0] == 'a0') == 1 and shape,
        'C4 wifi_softap_max_support_num: li a0 in %s, clamp shape %s' % (sorted(set(lis)), shape))
    return fail[0]


def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    ar = args[0] if args else os.path.join(os.environ.get('IDF_PATH', os.path.expanduser('~/esp/esp-idf')),
                                           'components/esp_wifi/lib/esp32c3/libnet80211.a')
    cen = census(ar)
    sp = os.path.join(HERE, 'settim_sites.json')
    if '--write-expected' in sys.argv:
        json.dump({'schema': 'settim-sites/2', 'c1_n': len(cen[0]), 'c1_sha': sethash(cen[0]), 'c3_n': len(cen[1]), 'c3_sha': sethash(cen[1])},
                  open(sp, 'w'), indent=1)
        open(sp, 'a').write('\n'); print('wrote', sp); return
    if '--list' in sys.argv:
        for k in sorted(cen[0]): print('C1', k)
        for k in sorted(cen[1]): print('C3', k)
        return
    exp = json.load(open(sp))
    fail = compare(cen, exp)
    if '--controls' in sys.argv:
        # one mutation object at a time (review 92: a combined object passes if any one check fails)
        for src in sorted(glob.glob(os.path.join(HERE, 'ctl', '*.S'))):
            m = os.path.basename(src)[:-2]
            d = tempfile.mkdtemp(); lib = os.path.join(d, 'lib.a'); obj = os.path.join(d, 'ctl_%s.o' % m)
            shutil.copy(ar, lib)
            subprocess.check_call([tool('as'), '-march=rv32imc', '-mno-relax', '-o', obj, src])
            subprocess.check_call(['ar', 'q', lib, obj])
            f_ = compare(census(lib), exp, quiet=True); shutil.rmtree(d)
            print(('ok   ' if f_ else 'FAIL ') + 'control %s: %s' % (m, 'detected' if f_ else 'not detected')); fail |= not f_
    sys.exit(fail)


if __name__ == '__main__':
    main()
