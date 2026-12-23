#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Mechanical census checks for LEMMA-settim-aid.md (pt-getie; widened after review 89). Recomputed from the pinned
libnet80211.a with objdump and compared with the reviewed site lists in settim_sites.json. Exit 1 on any difference.

    python3 -B settim_check.py [--controls] [--list] [--write-expected] [path/to/libnet80211.a]
        (default archive: $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a)

C1  AID-halfword writers: every store (sb/sh/sw) whose bytes overlap offsets 38..39 of a non-sp base register,
    directly (`sw x,36(b)`, `sh x,38(b)`, `sb x,39(b)`, ...) or through a register set by `addi r,b,K` earlier in the
    function (K + displacement), equals the reviewed list (the two AID writers, the zero stores, and the non-node
    bases classified in review 89).
C2  ieee80211_set_tim is called (R_RISCV_CALL) from exactly 6 sites in 6 functions (count and a hash of the sorted
    caller names, so no name is printed); no other relocation names it.
C3  node-flag writers that may set bit 4: every non-sp store (sb/sh/sw) to offset 12 (directly or through addi
    tracking as in C1), classified by the stored register's last definition in the function (li/ori/or with a
    constant, andi/and, load, other). Sites whose value may have bit 4 set (a constant with bit 4, or any value not a
    bit-4-free constant or a mask) must equal the reviewed list; the only one on a node is ieee80211_node_pwrsave's.
C4  wifi_softap_max_support_num's clamp shape: its result is at most 15.

--controls appends review 89's mutation objects (ctl/m_*.S) to a copy of the archive; each must be detected.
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


def census(ar):
    d = tempfile.mkdtemp()
    subprocess.check_call(['ar', 'x', os.path.abspath(ar)], cwd=d)
    c1, c3, callers, refs, maxsup = set(), set(), [], [], []
    for o in sorted(os.listdir(d)):
        txt = subprocess.run([tool('objdump'), '-dr', '--no-show-raw-insn', os.path.join(d, o)], capture_output=True, text=True).stdout
        fn, fstart, hist, addk = None, 0, [], {}
        for l in txt.split('\n'):
            m = re.match(r'^([0-9a-f]+) <([^>]+)>:$', l)
            if m and not m[2].startswith('.L'): fn, fstart, hist, addk = m[2], int(m[1], 16), [], {}; continue
            m = re.match(r'^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)', l)
            if m:
                if m[3] == 'ieee80211_set_tim': (callers if m[2] == 'R_RISCV_CALL' else refs).append((o, fn))
                continue
            m = re.match(r'^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$', l)
            if not m or fn is None: continue
            a, mn, ops = int(m[1], 16) - fstart, m[2], [x.strip() for x in m[3].split('#')[0].split(',')]
            key = '%s:%s+0x%x' % (o, fn, a)
            if mn in STORES and len(ops) == 2:
                mm = re.fullmatch(r'(-?\d+)\((\w+)\)', ops[1])
                if mm and mm[2] != 'sp':
                    off = int(mm[1]) + addk.get(mm[2], 0)
                    if off < 40 and off + STORES[mn] > 38: c1.add(key)
                    if off <= 12 < off + STORES[mn] or (mn == 'sw' and off == 12):
                        if ops[0] != 'zero' and maybit4(hist, ops[0]): c3.add(key)
            if mn == 'addi' and len(ops) == 3 and re.fullmatch(r'-?\d+', ops[2]) and ops[1] != 'sp': addk[ops[0]] = addk.get(ops[1], 0) + int(ops[2])
            elif ops and re.fullmatch(r'[a-z][a-z0-9]*', ops[0] or '') and mn not in STORES and not mn.startswith('b') and mn not in ('j', 'jr', 'ret'):
                addk.pop(ops[0], None)
                if mn in ('jal', 'jalr', 'call'):
                    for r in list(addk):
                        if not r.startswith('s'): addk.pop(r, None)
            hist.append((mn, ops)); hist = hist[-64:]
            if fn == 'wifi_softap_max_support_num': maxsup.append((mn, ops))
    shutil.rmtree(d)
    return c1, c3, callers, refs, maxsup


def constval(hist, r, depth=0):
    """the constant r holds at the end of hist, from li / lui+addi, or None"""
    for mn, ops in reversed(hist):
        if not ops or ops[0] != r or mn in STORES or mn.startswith('b'): continue
        if mn == 'li' and len(ops) == 2: return int(ops[1], 0)
        if mn == 'lui' and len(ops) == 2 and re.fullmatch(r'0x[0-9a-f]+|\d+', ops[1]): return int(ops[1], 0) << 12
        if mn == 'addi' and len(ops) == 3 and ops[1] == r and depth < 2:
            i = hist.index((mn, ops)) if (mn, ops) in hist else None
            b = constval(hist[:i] if i is not None else [], r, depth + 1)
            return None if b is None else b + int(ops[2], 0)
        return None
    return None


def maybit4(hist, r):
    """may the value in r (at a store) have bit 4 (0x10) set? False only for bit-4-free constants and masks"""
    for i in range(len(hist) - 1, -1, -1):
        mn, ops = hist[i]
        if not ops or ops[0] != r or mn in STORES or mn.startswith('b'): continue
        if mn == 'li': return bool(int(ops[1], 0) & 16)
        if mn in ('andi',) and len(ops) == 3 and not (int(ops[2], 0) & 16): return False
        if mn == 'ori' and len(ops) == 3:
            return bool(int(ops[2], 0) & 16) or maybit4(hist[:i], ops[1])
        if mn == 'or' and len(ops) == 3:
            k = constval(hist[:i], ops[2]); k2 = constval(hist[:i], ops[1])
            if k is not None and not (k & 16): return maybit4(hist[:i], ops[1])
            if k2 is not None and not (k2 & 16): return maybit4(hist[:i], ops[2])
            return True
        if mn in ('lw', 'lh', 'lhu', 'lb', 'lbu') and len(ops) == 2 and re.fullmatch(r'12\((\w+)\)', ops[1]): return False   # a copy of the flag word itself
        return True
    return True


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
        for m in ('missed', 'caught', 'addr'):
            d = tempfile.mkdtemp(); lib = os.path.join(d, 'lib.a'); obj = os.path.join(d, 'r89_%s.o' % m)
            shutil.copy(ar, lib)
            subprocess.check_call([tool('as'), '-march=rv32imc', '-mno-relax', '-o', obj, os.path.join(HERE, 'ctl', 'm_%s.S' % m)])
            subprocess.check_call(['ar', 'q', lib, obj])
            f_ = compare(census(lib), exp, quiet=True); shutil.rmtree(d)
            print(('ok   ' if f_ else 'FAIL ') + 'control r89_%s: %s' % (m, 'detected' if f_ else 'not detected')); fail |= not f_
    sys.exit(fail)


if __name__ == '__main__':
    main()
