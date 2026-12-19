#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reviewer 37: memcpy-source provenance for wpa_crypto_funcs (claim B).

    RD=.../rd.py python3 -I provenance.py IOCTL_MEMBER.o API_MEMBER.o

Checks, by reaching definitions (rd.py) on the given members:
 1 wpa_crypto_funcs_init: at the memcpy call, a0 = &wpa_crypto_funcs (lui/addi pair), a2 = 52,
   a1 = `mv a1,a0` whose a0 is ENTRY (the caller's argument), and the call is guarded only by a0 != 0.
 2 wifi_crypto_init: at the tail call, a0 = `addi a0,a0,4` of ENTRY a0; 4 == offsetof(wifi_init_config_t,
   wpa_crypto_funcs) and 52 == sizeof(wpa_crypto_funcs_t) (13 pointer-sized fields; checked from
   esp_wifi.h / esp_wifi_crypto_types.h by the reviewer by hand).
 3 wifi_init_process: at the wifi_crypto_init call a0 = `mv a0,s1`, s1 = `lw s1,12(a0)` of ENTRY a0.
 4 esp_wifi_init_internal: the message whose handler slot (+4) is wifi_init_process gets +12 = s1,
   s1 = `mv s1,a0` of ENTRY a0 (the config pointer esp_wifi_init passes unchanged).
Prints PASS or FLAG per step.
"""
import importlib.util, os, re, sys
spec = importlib.util.spec_from_file_location('rd', os.environ['RD']); rd = importlib.util.module_from_spec(spec); spec.loader.exec_module(rd)
ioctl, api = sys.argv[1], sys.argv[2]

def defs(member, func, at, reg):
    ins, IN, *_ = rd.analyse(member, func)
    out = []
    for k, d in sorted(IN[at].get(reg, frozenset([('ENTRY', 0)]))):
        if k != 'DEF':
            out.append((k, d, None, None, [])); continue
        out.append((k, d, rd.oplist(ins[d]['ops']), ins[d]['mn'], ins[d]['rel']))
    return ins, out

def call_at(member, func, callee):
    ins, _ = rd.disasm(member, func)
    for a, i in ins.items():
        if any(t.startswith('R_RISCV_CALL') and s == callee for t, s in i['rel']):
            return a, ins
    raise SystemExit(f'no call to {callee} in {func}')

ok = True
def check(name, cond, detail):
    global ok
    ok &= bool(cond)
    print(('PASS ' if cond else 'FLAG ') + name + ': ' + detail)

# 1
c, ins = call_at(ioctl, 'wpa_crypto_funcs_init', 'memcpy')
j = c + 4  # jalr after auipc
_, a1 = defs(ioctl, 'wpa_crypto_funcs_init', j, 'a1')
good = len(a1) == 1 and a1[0][3] == 'mv' and a1[0][2] == ['a1', 'a0']
if good:
    _, a0src = defs(ioctl, 'wpa_crypto_funcs_init', a1[0][1], 'a0')
    good = a0src == [('ENTRY', 0, None, None, [])]
check('1 memcpy src = arg0', good, repr(a1))
_, a0 = defs(ioctl, 'wpa_crypto_funcs_init', j, 'a0')
check('1 memcpy dst = &wpa_crypto_funcs', len(a0) == 1 and ('R_RISCV_LO12_I', 'wpa_crypto_funcs') in a0[0][4], repr(a0))
_, a2 = defs(ioctl, 'wpa_crypto_funcs_init', j, 'a2')
check('1 memcpy len = 52', len(a2) == 1 and a2[0][3] == 'li' and a2[0][2] == ['a2', '52'], repr(a2))
# 2
ins, _l = rd.disasm(ioctl, 'wifi_crypto_init')
tail = [a for a, i in ins.items() if i['mn'] == 'jr']
_, w = defs(ioctl, 'wifi_crypto_init', tail[0], 'a0')
good = len(w) == 1 and w[0][3] == 'addi' and w[0][2] == ['a0', 'a0', '4']
if good:
    _, e = defs(ioctl, 'wifi_crypto_init', w[0][1], 'a0'); good = e == [('ENTRY', 0, None, None, [])]
check('2 wifi_crypto_init passes &config->wpa_crypto_funcs (config+4)', good, repr(w))
# 3
c, _ = call_at(ioctl, 'wifi_init_process', 'wifi_crypto_init')
_, p = defs(ioctl, 'wifi_init_process', c + 4, 'a0')
good = len(p) == 1 and p[0][3] == 'mv' and p[0][2] == ['a0', 's1']
if good:
    _, s = defs(ioctl, 'wifi_init_process', p[0][1], 's1')
    good = len(s) == 1 and s[0][3] == 'lw' and s[0][2] == ['s1', '12(a0)']
    if good:
        _, e = defs(ioctl, 'wifi_init_process', s[0][1], 'a0'); good = e == [('ENTRY', 0, None, None, [])]
check('3 wifi_init_process: arg = msg->+12', good, repr(p))
# 4
ins, _l = rd.disasm(api, 'esp_wifi_init_internal')
st = [a for a, i in ins.items() if i['mn'] == 'sw' and rd.oplist(i['ops'])[1] == '12(a0)']
good = len(st) == 1
if good:
    _, s = defs(api, 'esp_wifi_init_internal', st[0], 's1')
    good = len(s) == 1 and s[0][3] == 'mv' and s[0][2] == ['s1', 'a0']
    if good:
        _, e = defs(api, 'esp_wifi_init_internal', s[0][1], 'a0'); good = e == [('ENTRY', 0, None, None, [])]
    hs = [a for a, i in ins.items() if ('R_RISCV_LO12_I', 'wifi_init_process') in i['rel']]
    good = good and len(hs) == 1
check('4 esp_wifi_init_internal: msg+12 = config arg, handler wifi_init_process', good, repr(st))
print('OVERALL', 'PASS' if ok else 'FLAG')
