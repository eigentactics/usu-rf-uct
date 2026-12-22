#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Mechanical checks for LEMMA-settim-aid.md (pt-getie): the census facts the lemma rests on, recomputed from the pinned
libnet80211.a with objdump. Fails (exit 1) if any census differs from the expected one.

    python3 -B settim_check.py [--controls] [path/to/libnet80211.a]   (default: $IDF_PATH/components/esp_wifi/lib/esp32c3/)

--controls also reruns the comparisons against three wrong expectations (one +38 site dropped, a wrong caller hash,
an empty bit-4 setter set); each must fail.

Checks:
  C1  every `sh`/`sw` of a register to offset 38 of a base register (the node AID field and its look-alikes) is one of
      the 7 expected sites;
  C2  ieee80211_set_tim is called (R_RISCV_CALL) from exactly 6 sites in 6 functions (compared by count and by a hash of
      the sorted caller names, so no name is printed), and nothing else references it (no address taken);
  C3  `ori rX,rY,16` followed, before any other write to rX, by `sw rX,12(...)` (setting node flag bit 4) occurs only in
      ieee80211_node_pwrsave;
  C4  wifi_softap_max_support_num returns only 0, 17 - n (when 17 - n <= 14) or 15: every `li a0,K` in it has K <= 17,
      and its only other a0 definition is a `sub` from 17 guarded by `bge 14` (checked by shape), so its result is <= 15.
"""
import glob, hashlib, os, re, subprocess, sys, tempfile

EXP_38 = {('ieee80211_ftm.o', 'ftm_set_t1t4_cb', 0xde), ('ieee80211_hostap.o', 'hostap_recv_mgmt', 0xb9a),
          ('ieee80211_hostap.o', 'hostap_input', 0x6fa), ('ieee80211_sta.o', 'sta_recv_assoc', 0x2cc),
          ('wl_cnx.o', 'cnx_connect_to_bss', 0x12e), ('wl_cnx.o', 'cnx_node_leave', 0x1f4), ('wl_cnx.o', 'cnx_node_join', 0x2fa)}
EXP_CALLERS_N = 6
EXP_CALLERS_SHA = 'e02cdfae71139340'   # sha256 (first 16 hex) of the sorted caller names, one per line
EXP_BIT4 = {'ieee80211_node_pwrsave'}


def tool(name):
    for d in sorted(glob.glob(os.path.expanduser('~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin'))):
        p = os.path.join(d, 'riscv32-esp-elf-' + name)
        if os.path.exists(p): return p
    return 'riscv32-esp-elf-' + name


def main():
    args = [x for x in sys.argv[1:] if x != '--controls']; controls = '--controls' in sys.argv[1:]
    ar = args[0] if args else os.path.join(os.environ.get('IDF_PATH', os.path.expanduser('~/esp/esp-idf')),
                                                             'components/esp_wifi/lib/esp32c3/libnet80211.a')
    d = tempfile.mkdtemp()
    subprocess.check_call(['ar', 'x', os.path.abspath(ar)], cwd=d)
    st38, callers, refs, bit4, maxsup = set(), [], [], set(), []
    for o in sorted(os.listdir(d)):
        txt = subprocess.run([tool('objdump'), '-dr', '--no-show-raw-insn', os.path.join(d, o)], capture_output=True, text=True).stdout
        fn, fstart, pend = None, 0, {}
        for l in txt.split('\n'):
            m = re.match(r'^([0-9a-f]+) <([^>.][^>]*)>:$', l)
            if m and not m[2].startswith('.L'): fn, fstart, pend = m[2], int(m[1], 16), {}; continue
            m = re.match(r'^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)', l)
            if m:
                if m[3] == 'ieee80211_set_tim':
                    (callers if m[2] == 'R_RISCV_CALL' else refs).append((o, fn, int(m[1], 16) - fstart))
                continue
            m = re.match(r'^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$', l)
            if not m or fn is None: continue
            a, mn, ops = int(m[1], 16), m[2], [x.strip() for x in m[3].split('#')[0].split(',')]
            if mn in ('sh', 'sw') and len(ops) == 2 and re.fullmatch(r'38\(\w+\)', ops[1]):
                st38.add((o, fn, a - fstart))
            if mn == 'ori' and len(ops) == 3 and ops[2] == '16': pend[ops[0]] = a
            elif mn == 'sw' and len(ops) == 2 and ops[0] in pend and re.fullmatch(r'12\(\w+\)', ops[1]): bit4.add(fn)
            elif ops and ops[0] in pend and mn not in ('sw', 'sh', 'sb') and not mn.startswith('b'): pend.pop(ops[0], None)
            if fn == 'wifi_softap_max_support_num': maxsup.append((mn, ops))
    def compare(exp38, sha, expbit4, quiet=False):
        fail = [0]
        def rep(ok, msg):
            if not quiet: print(('ok   ' if ok else 'FAIL ') + msg)
            fail[0] |= not ok
        rep(st38 == exp38, 'C1 stores to +38: %d sites%s' % (len(st38), '' if st38 == exp38 else ' (unexpected: %s; missing: %s)' % (
            sorted(st38 - exp38), sorted(exp38 - st38))))
        names = sorted({c[1] for c in callers})
        h = hashlib.sha256('\n'.join(names).encode()).hexdigest()[:16]
        rep(len(callers) == EXP_CALLERS_N and len(names) == EXP_CALLERS_N and h == sha,
            'C2 set_tim call sites: %d in %d functions, caller-set hash %s (expected %s)' % (len(callers), len(names), h, sha))
        rep(not refs, 'C2 no other reference to ieee80211_set_tim (%d)' % len(refs))
        rep(bit4 == expbit4, 'C3 node flag bit-4 setters: %s' % sorted(bit4))
        lis = [int(op[1]) for mn, op in maxsup if mn == 'li' and op[0] == 'a0']
        subs = [op for mn, op in maxsup if mn == 'sub' and op[0] == 'a0']
        pairs = [(mn, op) for mn, op in maxsup]
        shape = ('li', ['a0', '17']) in pairs and ('li', ['a5', '14']) in pairs and ('li', ['a0', '15']) in pairs \
            and any(mn == 'bge' and op[:2] == ['a5', 'a0'] for mn, op in maxsup)
        rep(bool(maxsup) and all(k <= 17 for k in lis) and len(subs) == 1 and shape,
            'C4 wifi_softap_max_support_num: li a0 in %s, one sub, clamp shape %s' % (sorted(set(lis)), shape))
        return fail[0]
    fail = compare(EXP_38, EXP_CALLERS_SHA, EXP_BIT4)
    if controls:
        for name, args_ in (('drop-one-38-site', (set(sorted(EXP_38)[1:]), EXP_CALLERS_SHA, EXP_BIT4)),
                            ('wrong-caller-hash', (EXP_38, '0' * 16, EXP_BIT4)),
                            ('empty-bit4-set', (EXP_38, EXP_CALLERS_SHA, set()))):
            f_ = compare(*args_, quiet=True)
            print(('ok   ' if f_ else 'FAIL ') + 'control %s: %s' % (name, 'detected' if f_ else 'not detected')); fail |= not f_
    sys.exit(fail)


if __name__ == '__main__':
    main()
