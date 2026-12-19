# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 30; shipped unchanged otherwise.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive import *
text = open(R + 'tdw.dis').read()
H = lambda es: [tuple(hex(x) if isinstance(x, int) else x for x in e) for e in es]
SYMS = {'g_pwd_max_len': 0x3fc10000, 'pAPListHead': 0x3fc10010, 'g_osi_funcs_p': 0x3fc10020,
        'SC_TAG': 0x3fc10030, 'SnifGlob': 0x3fc10040}
A4, G, HEAD = 0x3fc10100, 0x3fc20000, 0x3fc30000
def node_addr(i): return 0x3fc40000 + 0x100 * i
def setup(ins, rel, stubs, b120, b119, pwdmax, b111, nodes, crcpick):
    m = Machine(ins, rel, SYMS, stubs)
    for a in range(G, G + 512): m.mem[a] = 0
    for k, v in SYMS.items(): m.sto(v, 4, 0)
    for a in range(SYMS['SnifGlob'], SYMS['SnifGlob'] + 32): m.mem[a] = 0  # logging off
    m.sto(SYMS['g_pwd_max_len'], 2, pwdmax); m.sto(SYMS['pAPListHead'], 4, HEAD)
    m.sto(A4, 4, G)
    m.mem[G + 120] = b120; m.mem[G + 119] = b119; m.mem[G + 111] = b111
    # list: HEAD sentinel, then nodes (calloc'd 92 bytes: ssid 51..82, byte 83 stays 0)
    prev = HEAD
    for a in range(HEAD, HEAD + 92): m.mem[a] = 0
    for i, (bssid, ssid) in enumerate(nodes):
        n = node_addr(i)
        for a in range(n, n + 92): m.mem[a] = 0
        for j, b in enumerate(bssid): m.mem[n + j] = b
        for j, b in enumerate(ssid[:32]): m.mem[n + 51 + j] = b
        m.sto(prev + 88, 4, n); prev = n
    if crcpick is not None:
        bssid, ssid = crcpick
        m.mem[G + 42] = crc8(ssid); m.mem[G + 43] = crc8(bssid)
    m.st('s0', G); m.st('s1', A4); m.st('s5', A4); m.st('s2', SYMS['SnifGlob'])
    m.st('s4', SYMS['pAPListHead']); m.st('s7', 0)
    first = int.from_bytes(bytes(m.mem[HEAD + 88 + i] for i in range(4)), 'little')
    m.st('s3', first)
    return m
def bounds(ins, rel):
    """all (b120,b119,pwdmax) -> s6 at 0x344 (after 0x340 zext.b)"""
    s6s = {}
    for pwd in (0, 32, 64, 255, 0xffff):
        for b120 in range(256):
            for b119 in range(256):
                m = setup(ins, rel, {}, b120, b119, pwd, 0, [], None)
                end = m.run(0x28e, {0x2c4, 0x344})
                if end == 0x344: s6s.setdefault(m.g('s6'), (b120, b119, pwd))
    return s6s
def check(text, label, strlen=strlen_stub, only_s6=None):
    ins, rel, lab = parse(text, 'TOUCH_Deal_with')
    print(label)
    print('  entries into [0x33a,0x3f8):', H(entries(ins, 0x33a, 0x3f8)))
    print('  entries into [0x4bc,0x5f8):', H(entries(ins, 0x4bc, 0x5f8)))
    s6s = bounds(ins, rel)
    print('  s6 values reaching 0x33a:', sorted(s6s))
    stubs = {'strlen': strlen, 'memcpy': memcpy_stub, 'memset': memset_stub, 'esp_crc8': crc_stub,
             'esp_wifi_set_channel': nop}
    hits = {0x3a0: [0, 0], 0x4d6: [0, 0]}
    for s6, (b120, b119, pwd) in sorted(s6s.items()):
        tgt = (bytes([1, 2, 3, 4, 5, 6]), bytes([0x41 + (i % 26) for i in range(s6)]))
        other = (bytes([9, 9, 9, 9, 9, 9]), bytes([0x61] * s6))
        lists = [
            [(bytes([7] * 6), b''), tgt],                          # empty-ssid node first
            [tgt, (bytes([7] * 6), b''), (bytes([8] * 6), bytes([0x5a] * 32))],
            [(bytes([1, 2, 3, 4, 5, 6]), b''), tgt],               # empty ssid, same bssid
            [other, tgt, (bytes([7] * 6), b'')],
            [(bytes([7] * 6), b''), (bytes([7] * 6), b'')],
        ]
        for nodes in lists:
            for b111 in (0, 1, 2):
                m = setup(ins, rel, stubs, b120, b119, pwd, b111, nodes, tgt)
                m.run(0x28e, {0x2c4, 0x3f8}, watch={0x3a0, 0x4d6})
                for pc, t in m.trace:
                    hits[pc][0] += 1; hits[pc][1] += t
    for pc, (n, t) in hits.items():
        print('  %#x reached %d, taken %d  => taken reachable: %s' % (pc, n, t, t > 0))
def strlen_then_clobber(m):
    a = m.g('a0'); strlen_stub(m)
    m.mem[a] = 0   # models a store to node->ssid[0] between strlen and the reload
if __name__ == "__main__":
    check(text, 'REAL')
    check(mutate(text, 0x2c0, 'j\t33a <.L320>'), 'CONTROL-a 0x2c0 lower bound dropped (s6 may be 0)')
    check(text, 'CONTROL-b ssid[0] cleared between strlen and lbu', strlen=strlen_then_clobber)
